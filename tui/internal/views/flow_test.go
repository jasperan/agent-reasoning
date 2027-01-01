package views

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"agent-reasoning-tui/internal/app"
	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/session"
	"agent-reasoning-tui/internal/ui"

	tea "charm.land/bubbletea/v2"
	"github.com/charmbracelet/x/ansi"
)

func event(kind string, update bool, content string) client.StructuredEvent {
	return client.StructuredEvent{EventType: kind, IsUpdate: update, Data: map[string]interface{}{"content": content}}
}

// Parameters set with "p" used to be dropped whenever the visual view was on.
func TestParametersReachTheGatewayInBothViews(t *testing.T) {
	for path, visual := range map[string]bool{"/api/generate_structured": true, "/api/generate": false} {
		sent := make(chan map[string]any, 1)
		gateway := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			var body map[string]any
			json.NewDecoder(r.Body).Decode(&body)
			body["path"] = r.URL.Path
			sent <- body
		}))
		v := streamTestView("tot", 0)
		v.ctx.ServerClient = client.NewServerClientAt(gateway.URL)
		v.ctx.Config.Defaults.Visualization = visual
		v.ctx.AgentParams["tot"] = map[string]float64{"width": 4}
		v.startStream("tot", "q")
		select {
		case body := <-sent:
			if body["path"] != path {
				t.Errorf("visual=%v asked %v, want %s", visual, body["path"], path)
			}
			if params, _ := body["parameters"].(map[string]any); params["width"] != 4.0 {
				t.Errorf("visual=%v sent parameters %v, want width 4", visual, body["parameters"])
			}
		case <-time.After(5 * time.Second):
			t.Fatal("no request reached the gateway")
		}
		gateway.Close()
	}
}

// The agent guide picks a strategy, the session browser also a question to ask again.
func TestChatPicksUpTheChoiceOfAnotherScreen(t *testing.T) {
	v := streamTestView("cot", 0)
	v.ctx.CurrentAgent, v.ctx.PendingQuery = "debate", "Tabs or spaces?"
	v.Init()
	if v.currentAgent != "debate" {
		t.Errorf("strategy = %q, want debate", v.currentAgent)
	}
	if got := v.input.Value(); got != "Tabs or spaces?" {
		t.Errorf("question = %q, want the one to ask again", got)
	}
}

func TestDebuggerPausesOncePerReasoningStep(t *testing.T) {
	v := NewDebugView(streamTestView("cot", 0).ctx)
	v.SetSize(120, 35)
	v.sessionID, v.phase = "s", DebugRunning
	feed := func(e client.StructuredEvent) { v.receive(debugEventMsg{sessionID: "s", event: &e}) }

	feed(event("query", false, "q"))
	feed(event("chain_step", false, ""))
	for range 20 {
		feed(event("text", false, "tok "))
		feed(event("chain_step", true, "Step 1"))
	}
	if v.phase != DebugRunning || len(v.steps) != 1 {
		t.Fatalf("tokens of one step: phase %v, %d steps, want it to keep running in step 1", v.phase, len(v.steps))
	}
	feed(event("chain_step", false, ""))
	if v.phase != DebugStepping || len(v.steps) != 1 {
		t.Fatalf("second step opens: phase %v, %d steps, want a pause after step 1", v.phase, len(v.steps))
	}
	v.handleStepKey(tea.KeyPressMsg{Code: 'n', Text: "n"})
	if v.phase != DebugRunning || len(v.steps) != 2 {
		t.Errorf("after n: phase %v, %d steps, want step 2 running", v.phase, len(v.steps))
	}
}

func TestTheQuestionStaysAboveTheSteps(t *testing.T) {
	v := streamTestView("cot", 0)
	v.SetSize(100, 30)
	driveStructured(t, v, cotStream(900))
	for question, want := range map[string][]string{
		"What is 347 × 86?":                     {"› What is 347 × 86?"},
		strings.Repeat("A long question. ", 30): {"› A long question.", "…"},
	} {
		v.lastQuery = question
		v.visualizer.SetSize(v.traceSize())
		view := ansi.Strip(v.View())
		for _, text := range append(want, "Chain of Thought", "│ tok") {
			if !strings.Contains(view, text) {
				t.Errorf("%q is missing from\n%s", text, view)
			}
		}
		if rows := strings.Count(view, "\n") + 1; rows > 30 {
			t.Errorf("the view has %d rows, want 30 at most", rows)
		}
	}
}

func TestTheParametersKeyIsOfferedWhenThereAreAny(t *testing.T) {
	v := streamTestView("cot", 0)
	v.ctx.Agents = []app.AgentInfo{{ID: "cot", Name: "Chain of Thought"},
		{ID: "tot", Name: "Tree of Thoughts", Parameters: map[string]app.ParameterSchema{"width": {Type: "int"}}}}
	v.SetSize(140, 30)
	v.chat.FinishStreaming()
	v.setFocus(FocusSidebar)
	for id, want := range map[string]bool{"cot": false, "tot": true} {
		v.setAgent(id)
		if got := strings.Contains(ansi.Strip(v.footer()), "parameters"); got != want {
			t.Errorf("%s: parameters offered = %v, want %v", id, got, want)
		}
	}
}

func TestArenaSavesAReport(t *testing.T) {
	ctx := streamTestView("cot", 0).ctx
	ctx.SessionStore = session.NewStore(t.TempDir())
	v := NewArenaView(ctx)
	v.SetSize(120, 35)
	v.query, v.phase = "How much is the ball?", ArenaSummary
	cell := &ArenaCell{AgentID: "cot", AgentName: "Chain of Thought", Status: CellDone, Duration: 2 * time.Second}
	cell.add([]client.StructuredEvent{event("text", false, "Thinking"), event("final", false, "Final Answer: $0.05")})
	v.cells = []*ArenaCell{cell}
	v.finish("cot")

	_, cmd := v.Update(tea.KeyPressMsg{Code: 's', Text: "s"})
	if cmd == nil {
		t.Fatal("s did nothing")
	}
	if msg := cmd().(arenaSavedMsg); msg.err != nil {
		t.Fatal(msg.err)
	}
	saved, err := ctx.SessionStore.List()
	if err != nil || len(saved) != 1 {
		t.Fatalf("saved sessions = %d (%v), want 1", len(saved), err)
	}
	if got := saved[0].Response; !strings.Contains(got, "| 1 | Chain of Thought | 2.0s | 1 | $0.05 |") {
		t.Errorf("report = %q", got)
	}
}

func TestClockRunsWhileTheModelIsSilent(t *testing.T) {
	v := streamTestView("tot", 0)
	v.streamStart = time.Now().Add(-42 * time.Second)
	if _, cmd := v.Update(streamTickMsg{stream: v.stream}); cmd == nil {
		t.Error("the clock stopped during a run")
	}
	if got := ansi.Strip(v.footer()); !strings.Contains(got, "42.0s total") || strings.Contains(got, "tokens") {
		t.Errorf("footer = %q, want only the time", got)
	}
	v.chat.FinishStreaming()
	if _, cmd := v.Update(streamTickMsg{stream: v.stream}); cmd != nil {
		t.Error("the clock still runs after the answer")
	}
}

func TestArenaGridRulesEveryRow(t *testing.T) {
	for cells, size := range map[int][2]int{17: {102, 29}, 9: {102, 20}, 5: {78, 7}} {
		v := NewArenaView(streamTestView("cot", 0).ctx)
		v.SetSize(size[0], size[1])
		v.cells = nil
		for range cells {
			v.cells = append(v.cells, &ArenaCell{AgentID: "cot", Status: CellDone, Answer: strings.Repeat("word ", 200)})
		}
		grid := ansi.Strip(v.renderGrid(size[1]))
		if got := strings.Count(grid, "\n") + 1; got != size[1] {
			t.Errorf("%d cells: %d lines, want %d", cells, got, size[1])
		}
		rows := (cells + 2) / 3
		if got := strings.Count(grid, "─┼─") / 2; size[1] > 10 && got != rows-1 {
			t.Errorf("%d cells: %d rules, want %d:\n%s", cells, got, rows-1, grid)
		}
		if strings.Contains(grid, "……") {
			t.Errorf("%d cells: an answer is cut twice:\n%s", cells, grid)
		}
	}
}

func TestChatShowsCodeAsWritten(t *testing.T) {
	v := streamTestView("standard", 0)
	for _, chunk := range []string{"Run:\n``", "`python\n# the", " ball\nb = 2 * 3 * 4\n```\n# Done\n"} {
		v.chat.AppendStreaming(chunk)
	}
	for _, finished := range []bool{false, true} {
		if finished {
			v.chat.FinishStreaming()
		}
		shown := ansi.Strip(v.chat.View())
		if !strings.Contains(shown, "# the ball") || !strings.Contains(shown, "2 * 3 * 4") || strings.Contains(shown, "# Done") {
			t.Errorf("finished=%v:\n%s", finished, shown)
		}
	}
}

func TestCodeKeepsItsCommentsWhileItScrolls(t *testing.T) {
	reply := "Run this:\n```python\n# the ball\nb = 2 * 3 * 4\n" + strings.Repeat("x = 1\n", 30) + "# done"
	for _, rows := range []int{4, 60} {
		lines := newest(reply, 40, rows, ui.TextStyle)
		shown := ansi.Strip(strings.Join(lines, "\n"))
		if !strings.Contains(shown, "# done") {
			t.Errorf("%d rows: the comment lost its mark:\n%s", rows, shown)
		}
	}
	if shown := ansi.Strip(strings.Join(newest(reply, 40, 60, ui.TextStyle), "\n")); !strings.Contains(shown, "b = 2 * 3 * 4") {
		t.Errorf("code was changed:\n%s", shown)
	}
}
