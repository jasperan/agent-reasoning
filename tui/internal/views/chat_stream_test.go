package views

import (
	"fmt"
	"strings"
	"testing"
	"time"

	"agent-reasoning-tui/internal/app"
	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/config"
	"agent-reasoning-tui/internal/session"
	"agent-reasoning-tui/internal/ui"
	"agent-reasoning-tui/internal/viz"

	"charm.land/lipgloss/v2"
)

// streamTestView builds a ChatView wired for streaming tests (no network).
func streamTestView(agentID string, histBytes int) *ChatView {
	cfg := config.DefaultConfig()
	cfg.Defaults.Visualization = agentID != "standard"
	cfg.Sessions.AutoSave = false
	ctx := &app.Context{
		Config: cfg, CurrentModel: "gemma3:latest", CurrentAgent: agentID,
		ProjectDir: "/tmp", AgentParams: map[string]map[string]float64{},
		SessionStore: session.NewStore("/tmp"),
	}
	v := NewChatView(ctx)
	v.SetSize(140, 45)
	if histBytes > 0 {
		v.chat.AddUserMessage("question")
		v.chat.StartStreaming()
		v.chat.AppendStreaming(strings.Repeat("history line\n", histBytes/13+1))
		v.chat.FinishStreaming()
	}
	if agentID != "standard" {
		v.visualizer = viz.GetVisualizer(agentID, v.width, v.height)
		v.vizMode = true
	}
	v.chat.StartStreaming()
	v.streamStart = time.Now()
	v.metrics.SetModel("gemma3:latest+" + agentID)
	return v
}

// structuredStream drives ChatView.Update with one event per message, the way
// bubbletea delivers structured events, and returns the view.
func driveStructured(t *testing.T, v *ChatView, evs []client.StructuredEvent) {
	t.Helper()
	for _, e := range evs {
		nv, _ := v.Update(streamStructuredMsg{agentID: v.currentAgent, events: []client.StructuredEvent{e}})
		v = nv.(*ChatView)
	}
}

// cotStream mirrors CoTAgent.stream_structured: each chunk yields a text delta
// plus a chain_step is_update carrying the full accumulated response.
func cotStream(chunks int) []client.StructuredEvent {
	evs := []client.StructuredEvent{
		{EventType: "query", Data: map[string]interface{}{"content": "q"}},
		{EventType: "chain_step", Data: map[string]interface{}{"step": float64(1), "content": ""}},
		{EventType: "text", Data: map[string]interface{}{"content": "Reasoning:\n"}},
	}
	full := ""
	cur := 1
	for i := 0; i < chunks; i++ {
		full += "tok "
		evs = append(evs, client.StructuredEvent{EventType: "text", Data: map[string]interface{}{"content": "tok "}})
		step := i/60 + 1
		if step > cur {
			evs = append(evs, client.StructuredEvent{EventType: "chain_step", IsUpdate: true,
				Data: map[string]interface{}{"step": float64(cur), "content": full}})
			cur = step
			evs = append(evs, client.StructuredEvent{EventType: "chain_step",
				Data: map[string]interface{}{"step": float64(cur), "content": ""}})
		}
		evs = append(evs, client.StructuredEvent{EventType: "chain_step", IsUpdate: true,
			Data: map[string]interface{}{"step": float64(cur), "content": full}})
	}
	evs = append(evs, client.StructuredEvent{EventType: "final", Data: map[string]interface{}{"content": full}})
	return evs
}

// TestStructuredStreamChatHasNoDuplicateContent pins that chain_step updates
// (which re-send the full response every chunk) are rendered by the
// visualizer only, not appended to the chat transcript on top of the text
// deltas.
func TestStructuredStreamChatHasNoDuplicateContent(t *testing.T) {
	const chunks = 120
	v := streamTestView("cot", 0)
	driveStructured(t, v, cotStream(chunks))

	want := "Reasoning:\n" + strings.Repeat("tok ", chunks)
	if got := v.chat.StreamingText(); got != want {
		t.Fatalf("streaming chat text mismatch: got %d bytes, want %d bytes\n got=%q\nwant=%q",
			len(got), len(want), got, want)
	}
	nv, _ := v.Update(streamDoneMsg{agentID: "cot", duration: 1})
	v = nv.(*ChatView)

	msgs := v.chat.Messages()
	if len(msgs) != 1 || msgs[0].Content != want {
		t.Fatalf("finished transcript mismatch: %d messages, content %d bytes (want 1 msg, %d bytes)",
			len(msgs), func() int {
				if len(msgs) > 0 {
					return len(msgs[0].Content)
				}
				return 0
			}(), len(want))
	}
	if n := strings.Count(msgs[0].Content, "tok "); n != chunks {
		t.Errorf("chat text contains %d chunks, want %d", n, chunks)
	}
	// The visualizer still has the final step state.
	if v.visualizer == nil {
		t.Fatal("visualizer missing")
	}
	vizOut := v.visualizer.View()
	if !strings.Contains(vizOut, "Step 1") || !strings.Contains(vizOut, "Answer") {
		t.Errorf("visualizer output missing step/answer:\n%s", vizOut)
	}
}

// TestStructuredStreamErrorStillReachesChat pins that error events still go to
// the chat panel.
func TestStructuredStreamErrorStillReachesChat(t *testing.T) {
	v := streamTestView("cot", 0)
	driveStructured(t, v, []client.StructuredEvent{
		{EventType: "text", Data: map[string]interface{}{"content": "partial"}},
		{EventType: "error", Data: map[string]interface{}{"message": "boom"}},
	})
	if got := v.chat.StreamingText(); got != "partialError: boom" {
		t.Errorf("chat streaming = %q, want %q", got, "partialError: boom")
	}
}

// TestStructuredStreamBatchedEventsEqualSingle checks that merging several
// events into one streamStructuredMsg renders the same final state as one
// message per event.
func TestStructuredStreamBatchedEventsEqualSingle(t *testing.T) {
	evs := cotStream(90)

	vSingle := streamTestView("cot", 0)
	driveStructured(t, vSingle, evs)
	nv, _ := vSingle.Update(streamDoneMsg{agentID: "cot", duration: 1})
	vSingle = nv.(*ChatView)

	vBatch := streamTestView("cot", 0)
	for i := 0; i < len(evs); i += 7 {
		end := i + 7
		if end > len(evs) {
			end = len(evs)
		}
		nv, _ := vBatch.Update(streamStructuredMsg{agentID: "cot", events: evs[i:end]})
		vBatch = nv.(*ChatView)
	}
	nv, _ = vBatch.Update(streamDoneMsg{agentID: "cot", duration: 1})
	vBatch = nv.(*ChatView)

	if vSingle.chat.StreamingText() != vBatch.chat.StreamingText() {
		t.Errorf("chat text differs: single=%d bytes batch=%d bytes",
			len(vSingle.chat.StreamingText()), len(vBatch.chat.StreamingText()))
	}
	if len(vSingle.chat.Messages()) != len(vBatch.chat.Messages()) {
		t.Errorf("message count differs: single=%d batch=%d",
			len(vSingle.chat.Messages()), len(vBatch.chat.Messages()))
	}
	if vSingle.tokenCount != vBatch.tokenCount {
		t.Errorf("token count differs: single=%d batch=%d", vSingle.tokenCount, vBatch.tokenCount)
	}
	if vSingle.visualizer.View() != vBatch.visualizer.View() {
		t.Error("visualizer output differs between single and batched delivery")
	}
	if vSingle.chat.View() != vBatch.chat.View() {
		t.Error("chat view differs between single and batched delivery")
	}
}

// TestPlainStreamBatchesChunks checks that nextStreamChunk merges ready chunks
// and that metrics still count every chunk.
func TestPlainStreamBatchesChunks(t *testing.T) {
	v := streamTestView("standard", 0)
	ch := make(chan client.GenerateResponse, 10)
	for i := 0; i < 5; i++ {
		ch <- client.GenerateResponse{Response: fmt.Sprintf("t%d ", i)}
	}
	ch <- client.GenerateResponse{Done: true}
	close(ch)
	v.streamRespChan = ch
	errCh := make(chan error, 1) // stays open until the reader finishes, like ServerClient
	v.streamErrChan = errCh

	msg := v.nextStreamChunk("standard")()
	cm, ok := msg.(streamChunkMsg)
	if !ok {
		t.Fatalf("expected streamChunkMsg, got %T", msg)
	}
	if cm.content != "t0 t1 t2 t3 t4 " || cm.tokens != 5 {
		t.Fatalf("batched chunk = %q tokens=%d", cm.content, cm.tokens)
	}
	nv, _ := v.Update(cm)
	v = nv.(*ChatView)
	if v.tokenCount != 5 {
		t.Errorf("tokenCount = %d, want 5", v.tokenCount)
	}
	if v.chat.StreamingText() != "t0 t1 t2 t3 t4 " {
		t.Errorf("chat text = %q", v.chat.StreamingText())
	}
}

// stripAnsiForTest removes ANSI SGR sequences for plain-text assertions.
func stripAnsiForTest(s string) string {
	var b strings.Builder
	inEsc := false
	for _, r := range s {
		if r == '\x1b' {
			inEsc = true
			continue
		}
		if inEsc {
			if (r >= 'a' && r <= 'z') || (r >= 'A' && r <= 'Z') {
				inEsc = false
			}
			continue
		}
		b.WriteRune(r)
	}
	return b.String()
}

// TestVizViewKeepsChromeVisible pins that a long visualizer trace is clipped
// to the chat area so the header and input stay on screen and the newest step
// is the one shown.
func TestVizViewKeepsChromeVisible(t *testing.T) {
	v := streamTestView("cot", 0)
	driveStructured(t, v, cotStream(600))
	view := v.View()

	if !strings.Contains(view, "Agent Reasoning TUI") {
		t.Error("header missing from view")
	}
	plain := stripAnsiForTest(view)
	if !strings.Contains(plain, "Enter your query") {
		t.Error("input missing from view")
	}
	if lines := strings.Count(view, "\n") + 1; lines > v.height+2 {
		t.Errorf("view has %d lines for height %d", lines, v.height)
	}
	// The clip keeps the newest lines of the trace and caps its width.
	raw := v.visualizer.View()
	clipped := v.clipToChatArea(raw)
	if got, max := strings.Count(clipped, "\n")+1, v.height-7; got > max {
		t.Errorf("clipped trace has %d lines, want <= %d", got, max)
	}
	for _, l := range strings.Split(clipped, "\n") {
		if w := lipgloss.Width(l); w > v.width-(ui.SidebarWidth+2) {
			t.Errorf("clipped line width %d exceeds chat width", w)
			break
		}
	}
	if len(clipped) >= len(raw) {
		t.Errorf("trace was not clipped: %d bytes vs %d", len(clipped), len(raw))
	}
}
