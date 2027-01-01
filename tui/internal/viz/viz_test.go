package viz

import (
	"strings"
	"testing"

	"agent-reasoning-tui/internal/client"

	"github.com/charmbracelet/x/ansi"
)

// TestRegistryCoversAll ensures every structured agent has a constructor.
func TestRegistryCoversAll(t *testing.T) {
	expected := []string{
		"cot", "tot", "mcts", "react", "consistency",
		"reflection", "refinement", "complex_refinement",
		"debate", "socratic", "analogical", "decomposed", "least_to_most", "auto",
	}
	for _, id := range expected {
		if _, ok := Registry[id]; !ok {
			t.Errorf("Registry missing key: %s", id)
		}
	}
	if len(Registry) != len(expected) {
		t.Errorf("Registry has %d keys, expected %d", len(Registry), len(expected))
	}
}

// TestRegistryReturnsNilForStandard ensures text-only agents return nil.
func TestRegistryReturnsNilForStandard(t *testing.T) {
	v := GetVisualizer("standard", 80, 24)
	if v != nil {
		t.Error("expected nil for standard agent")
	}
	v2 := GetVisualizer("nonexistent", 80, 24)
	if v2 != nil {
		t.Error("expected nil for nonexistent agent")
	}
}

// TestStepsVizBasic verifies chain_step events produce labeled output.
func TestStepsVizBasic(t *testing.T) {
	v := NewStepsViz(80, 24)

	v.Update(client.StructuredEvent{
		EventType: "chain_step",
		Data:      map[string]interface{}{"step": float64(1), "content": "First step reasoning"},
	})
	v.Update(client.StructuredEvent{
		EventType: "chain_step",
		Data:      map[string]interface{}{"step": float64(2), "content": "Second step reasoning"},
	})
	v.Update(client.StructuredEvent{
		EventType: "final",
		Data:      map[string]interface{}{"content": "The final answer is 42"},
	})

	out := v.View()
	if !strings.Contains(out, "Step 1") {
		t.Error("expected 'Step 1' in output")
	}
	if !strings.Contains(out, "Step 2") {
		t.Error("expected 'Step 2' in output")
	}
	if !strings.Contains(out, "Answer") {
		t.Error("expected 'Answer' in output")
	}
	if !strings.Contains(out, "First step reasoning") {
		t.Error("expected step content in output")
	}
}

// TestTreeVizNodeAdding verifies node events render in tree output.
func TestStepsVizShowsTheAnswerOnce(t *testing.T) {
	for _, answer := range []string{"#### 276", "Answer: 276", "**Answer:** 276", "276", "**Final Answer:** 276"} {
		v := NewStepsViz(80, 24)
		v.Update(client.StructuredEvent{EventType: "chain_step", Data: map[string]interface{}{
			"step": float64(1), "content": "Step 1: Subtract\nTake the wheels away.\n\n" + answer}})
		v.Update(client.StructuredEvent{EventType: "final", Data: map[string]interface{}{"content": answer}})
		view := ansi.Strip(v.View())
		if strings.Count(view, "276") != 1 || !strings.Contains(view, "│ 276") || !strings.Contains(view, "Take the wheels away.") {
			t.Errorf("%q is shown as\n%s", answer, view)
		}
	}
}

func TestTreeVizNodeAdding(t *testing.T) {
	v := NewTreeViz(80, 24)

	v.Update(client.StructuredEvent{
		EventType: "node",
		Data:      map[string]interface{}{"id": "root", "content": "Root thought", "score": float64(0.5), "depth": float64(0)},
	})
	v.Update(client.StructuredEvent{
		EventType: "node",
		Data:      map[string]interface{}{"id": "child1", "content": "Child thought A", "score": float64(0.7), "depth": float64(1), "parent_id": "root"},
	})
	v.Update(client.StructuredEvent{
		EventType: "node",
		Data:      map[string]interface{}{"id": "child2", "content": "Child thought B", "score": float64(0.3), "depth": float64(1), "parent_id": "root"},
	})

	out := v.View()
	if out == "" || out == "Waiting for tree nodes..." {
		t.Error("expected non-empty tree output after adding nodes")
	}
	if !strings.Contains(out, "Root thought") {
		t.Error("expected root content in tree output")
	}
}

// TestTreeVizHighlight verifies final event triggers highlight path.
func TestTreeVizHighlight(t *testing.T) {
	v := NewTreeViz(80, 24)

	v.Update(client.StructuredEvent{
		EventType: "node",
		Data:      map[string]interface{}{"id": "n1", "content": "Node one", "score": float64(0.9), "depth": float64(0)},
	})
	v.Update(client.StructuredEvent{
		EventType: "final",
		Data:      map[string]interface{}{},
	})

	// Should not panic and should return non-empty output
	out := v.View()
	if out == "" {
		t.Error("expected non-empty output after final event")
	}
}

// TestSwimlaneVizReAct verifies react_step events populate swimlane lanes.
func TestSwimlaneVizReAct(t *testing.T) {
	v := NewSwimlaneViz(80, 24)

	v.Update(client.StructuredEvent{
		EventType: "react_step",
		Data: map[string]interface{}{
			"step":        float64(1),
			"thought":     "I need to look this up",
			"action":      "web_search[query]",
			"observation": "Found relevant info",
		},
	})

	out := v.View()
	if !strings.Contains(out, "Thought") {
		t.Error("expected 'Thought' lane header in output")
	}
	if !strings.Contains(out, "Action") {
		t.Error("expected 'Action' lane header in output")
	}
	if !strings.Contains(out, "Observation") {
		t.Error("expected 'Observation' lane header in output")
	}
}

// TestDiffVizIterations verifies iteration events render with gauge.
func TestDiffVizIterations(t *testing.T) {
	v := NewDiffViz(80, 24)

	v.Update(client.StructuredEvent{
		EventType: "iteration",
		Data:      map[string]interface{}{"content": "Draft one content", "score": float64(0.6)},
	})
	v.Update(client.StructuredEvent{
		EventType: "iteration",
		Data:      map[string]interface{}{"content": "Improved draft content", "score": float64(0.85)},
	})
	v.Update(client.StructuredEvent{
		EventType: "refinement",
		Data:      map[string]interface{}{"content": "Final refined content", "score": float64(0.95)},
	})

	out := v.View()
	if !strings.Contains(out, "Iter 1") {
		t.Error("expected 'Iter 1' in diff output")
	}
	if !strings.Contains(out, "Iter 2") {
		t.Error("expected 'Iter 2' in diff output")
	}
	if !strings.Contains(out, "Iter 3") {
		t.Error("expected 'Iter 3' in diff output")
	}
}

// TestVotingVizSamples verifies sample events render columns.
func TestVotingVizSamples(t *testing.T) {
	v := NewVotingViz(80, 24)

	v.Update(client.StructuredEvent{
		EventType: "sample",
		Data:      map[string]interface{}{"id": float64(0), "content": "Sample one response", "answer": "42"},
	})
	v.Update(client.StructuredEvent{
		EventType: "sample",
		Data:      map[string]interface{}{"id": float64(1), "content": "Sample two response", "answer": "42"},
	})
	v.Update(client.StructuredEvent{
		EventType: "final",
		Data:      map[string]interface{}{"answer": "42"},
	})

	out := v.View()
	if !strings.Contains(out, "Sample 1") {
		t.Error("expected 'Sample 1' in voting output")
	}
	if !strings.Contains(out, "Winner") {
		t.Error("expected 'Winner' in voting output after final event")
	}
}

// TestPipelineVizStages verifies pipeline events render progress bar.
func TestPipelineVizStages(t *testing.T) {
	v := NewPipelineViz(80, 24)

	v.Update(client.StructuredEvent{
		EventType: "pipeline",
		Data: map[string]interface{}{
			"stage_name":   "Clarity",
			"stage_number": float64(1),
			"total_stages": float64(5),
			"content":      "Clarifying the problem",
			"score":        float64(0.8),
		},
	})

	out := v.View()
	if !strings.Contains(out, "Clarity") {
		t.Error("expected stage name 'Clarity' in pipeline output")
	}
}

// TestTaskTreeVizTasks verifies task events render with status icons.
func TestTaskTreeVizTasks(t *testing.T) {
	v := NewTaskTreeViz(80, 24)

	v.Update(client.StructuredEvent{
		EventType: "task",
		Data:      map[string]interface{}{"id": "t1", "description": "First subtask", "status": "pending"},
	})
	v.Update(client.StructuredEvent{
		EventType: "task",
		Data:      map[string]interface{}{"id": "t2", "description": "Second subtask", "status": "running"},
	})
	v.Update(client.StructuredEvent{
		EventType: "task",
		Data:      map[string]interface{}{"id": "t1", "description": "First subtask", "status": "completed", "result": "done"},
	})

	out := v.View()
	if !strings.Contains(out, "First subtask") {
		t.Error("expected 'First subtask' in task tree output")
	}
	if !strings.Contains(out, "Second subtask") {
		t.Error("expected 'Second subtask' in task tree output")
	}
}

// TestGetVisualizerReturnsCorrectType verifies registry returns the right types.
func TestGetVisualizerReturnsCorrectType(t *testing.T) {
	cases := map[string]bool{
		"cot":                true,
		"tot":                true,
		"react":              true,
		"consistency":        true,
		"reflection":         true,
		"refinement":         true,
		"complex_refinement": true,
		"debate":             true,
		"socratic":           true,
		"analogical":         true,
		"decomposed":         true,
		"least_to_most":      true,
		"standard":           false,
		"unknown":            false,
	}

	for agentID, expectNonNil := range cases {
		v := GetVisualizer(agentID, 80, 24)
		if expectNonNil && v == nil {
			t.Errorf("expected non-nil visualizer for %s", agentID)
		}
		if !expectNonNil && v != nil {
			t.Errorf("expected nil visualizer for %s, got non-nil", agentID)
		}
	}
}

// TestVisualizerReset verifies Reset clears state.
func TestVisualizerReset(t *testing.T) {
	v := NewStepsViz(80, 24)
	v.Update(client.StructuredEvent{
		EventType: "chain_step",
		Data:      map[string]interface{}{"step": float64(1), "content": "Some content"},
	})
	v.Reset()
	out := v.View()
	if strings.Contains(out, "Some content") {
		t.Error("expected content cleared after Reset")
	}
}

// TestSetSize verifies SetSize does not panic.
func TestSetSize(t *testing.T) {
	visualizers := []Visualizer{
		NewStepsViz(80, 24),
		NewTreeViz(80, 24),
		NewSwimlaneViz(80, 24),
		NewVotingViz(80, 24),
		NewDiffViz(80, 24),
		NewPipelineViz(80, 24),
		NewDebateViz(80, 24),
		NewSocraticViz(80, 24),
		NewAnalogyViz(80, 24),
		NewTaskTreeViz(80, 24),
	}
	for _, v := range visualizers {
		v.SetSize(120, 40)
		_ = v.View() // should not panic
	}
}

// --- upsert behaviour: is_update events replace the object, not append ---

func TestStepsVizUpsertsChainStepUpdates(t *testing.T) {
	v := NewStepsViz(80, 24)
	v.Update(client.StructuredEvent{EventType: "chain_step", Data: map[string]interface{}{"step": float64(1), "content": ""}})
	for _, c := range []string{"one ", "one two ", "one two three"} {
		v.Update(client.StructuredEvent{EventType: "chain_step", IsUpdate: true, Data: map[string]interface{}{"step": float64(1), "content": c}})
	}
	v.Update(client.StructuredEvent{EventType: "chain_step", IsUpdate: true, Data: map[string]interface{}{"step": float64(1), "content": "final step one"}})
	v.Update(client.StructuredEvent{EventType: "chain_step", Data: map[string]interface{}{"step": float64(2), "content": "step two"}})
	v.Update(client.StructuredEvent{EventType: "final", Data: map[string]interface{}{"content": "the answer"}})

	sv := v.(*StepsViz)
	if len(sv.steps) != 3 {
		t.Fatalf("steps = %d, want 3 (step 1, step 2, answer)", len(sv.steps))
	}
	out := v.View()
	if strings.Contains(out, "one two") {
		t.Error("stale update content should be replaced")
	}
	if strings.Count(out, "final step one") != 1 {
		t.Errorf("step 1 content should render exactly once:\n%s", out)
	}
	if strings.Count(out, "Step 1") != 1 || strings.Count(out, "Step 2") != 1 {
		t.Errorf("each step should render exactly once:\n%s", out)
	}
	if !strings.Contains(out, "the answer") {
		t.Error("final answer missing")
	}
}

func TestVotingVizUpsertsSamples(t *testing.T) {
	v := NewVotingViz(80, 24)
	v.Update(client.StructuredEvent{EventType: "sample", Data: map[string]interface{}{"id": float64(0), "reasoning": "", "answer": ""}})
	for _, r := range []string{"a ", "a b ", "a b c"} {
		v.Update(client.StructuredEvent{EventType: "sample", IsUpdate: true, Data: map[string]interface{}{"id": float64(0), "reasoning": r, "answer": ""}})
	}
	v.Update(client.StructuredEvent{EventType: "sample", IsUpdate: true, Data: map[string]interface{}{"id": float64(0), "reasoning": "full reasoning one", "answer": "42"}})
	v.Update(client.StructuredEvent{EventType: "sample", Data: map[string]interface{}{"id": float64(1), "reasoning": "", "answer": ""}})
	v.Update(client.StructuredEvent{EventType: "final", Data: map[string]interface{}{"answer": "42"}})

	vv := v.(*VotingViz)
	if len(vv.samples) != 2 {
		t.Fatalf("samples = %d, want 2", len(vv.samples))
	}
	out := v.View()
	if strings.Count(out, "Sample 1") != 1 || strings.Count(out, "Sample 2") != 1 {
		t.Errorf("each sample should render once:\n%s", out)
	}
	if !strings.Contains(out, "full reasoning one") {
		t.Error("latest reasoning missing")
	}
}

func TestSwimlaneVizUpsertsReactSteps(t *testing.T) {
	v := NewSwimlaneViz(80, 24)
	v.Update(client.StructuredEvent{EventType: "react_step", Data: map[string]interface{}{"step": float64(1), "thought": ""}})
	for _, th := range []string{"t1 ", "t1 t2 ", "t1 t2 t3"} {
		v.Update(client.StructuredEvent{EventType: "react_step", IsUpdate: true, Data: map[string]interface{}{"step": float64(1), "thought": th}})
	}
	v.Update(client.StructuredEvent{EventType: "react_step", IsUpdate: true, Data: map[string]interface{}{
		"step": float64(1), "thought": "final thought", "action": "web_search", "observation": "found it",
	}})

	sv := v.(*SwimlaneViz)
	if len(sv.steps) != 1 {
		t.Fatalf("steps = %d, want 1", len(sv.steps))
	}
	out := v.View()
	if strings.Count(out, "[1]") != 3 {
		t.Errorf("step 1 should produce one thought/action/observation row each, got %d rows:\n%s", strings.Count(out, "[1]"), out)
	}
	if strings.Contains(out, "t1 t2") {
		t.Error("stale thought should be replaced")
	}
	if !strings.Contains(out, "final thought") || !strings.Contains(out, "web_search") || !strings.Contains(out, "found it") {
		t.Errorf("latest step state missing:\n%s", out)
	}
}

func TestDiffVizUpsertsIterations(t *testing.T) {
	v := NewDiffViz(80, 30)
	v.Update(client.StructuredEvent{EventType: "iteration", Data: map[string]interface{}{"iteration": float64(1), "draft": ""}})
	for _, d := range []string{"d1 ", "d1 d2 ", "final draft"} {
		v.Update(client.StructuredEvent{EventType: "iteration", IsUpdate: true, Data: map[string]interface{}{"iteration": float64(1), "draft": d}})
	}
	v.Update(client.StructuredEvent{EventType: "iteration", Data: map[string]interface{}{"iteration": float64(2), "draft": "second"}})

	out := v.View()
	if strings.Count(out, "Iter 1:") != 1 || strings.Count(out, "Iter 2:") != 1 {
		t.Errorf("iterations should be replaced, not appended:\n%s", out)
	}
	if strings.Contains(out, "d1 d2") {
		t.Error("stale draft should be replaced")
	}
	if !strings.Contains(out, "final draft") {
		t.Error("latest draft missing")
	}
}

func TestSocraticVizUpsertsExchanges(t *testing.T) {
	v := NewSocraticViz(80, 24)
	v.Update(client.StructuredEvent{EventType: "socratic", Data: map[string]interface{}{"question_num": float64(1), "question": "q1?"}})
	v.Update(client.StructuredEvent{EventType: "socratic", IsUpdate: true, Data: map[string]interface{}{"question_num": float64(1), "question": "q1?", "answer": "a1"}})
	v.Update(client.StructuredEvent{EventType: "socratic", IsUpdate: true, Data: map[string]interface{}{"question_num": float64(1), "question": "q1?", "answer": "a1 final"}})
	v.Update(client.StructuredEvent{EventType: "final", Data: map[string]interface{}{"content": "synthesis"}})

	sv := v.(*SocraticViz)
	if len(sv.entries) != 2 {
		t.Fatalf("entries = %d, want 2 (exchange + synthesis)", len(sv.entries))
	}
	out := v.View()
	if strings.Count(out, "q1?") != 1 {
		t.Errorf("exchange should render once:\n%s", out)
	}
	if strings.Contains(out, "a1\n") && !strings.Contains(out, "a1 final") {
		t.Error("stale answer should be replaced")
	}
}

// TestCumulativeUpdatesReplaceEntries verifies cumulative-state updates replace
// the existing entry instead of appending one per event (the server coalesces
// is_update events, but the final state of each object must render the same).
func TestCumulativeUpdatesReplaceEntries(t *testing.T) {
	steps := NewStepsViz(80, 24).(*StepsViz)
	steps.Update(client.StructuredEvent{EventType: "chain_step", Data: map[string]interface{}{"step": float64(1), "content": ""}})
	steps.Update(client.StructuredEvent{EventType: "chain_step", Data: map[string]interface{}{"step": float64(1), "content": "full step one"}, IsUpdate: true})
	steps.Update(client.StructuredEvent{EventType: "chain_step", Data: map[string]interface{}{"step": float64(2), "content": ""}})
	steps.Update(client.StructuredEvent{EventType: "chain_step", Data: map[string]interface{}{"step": float64(2), "content": "full step two"}, IsUpdate: true})
	if len(steps.steps) != 2 {
		t.Errorf("expected 2 step panels, got %d", len(steps.steps))
	}
	if steps.steps[0].content != "full step one" || steps.steps[1].content != "full step two" {
		t.Errorf("unexpected step contents: %+v", steps.steps)
	}

	voting := NewVotingViz(80, 24).(*VotingViz)
	voting.Update(client.StructuredEvent{EventType: "sample", Data: map[string]interface{}{"id": float64(1), "content": "", "answer": ""}})
	voting.Update(client.StructuredEvent{EventType: "sample", Data: map[string]interface{}{"id": float64(1), "content": "tok", "answer": ""}, IsUpdate: true})
	voting.Update(client.StructuredEvent{EventType: "sample", Data: map[string]interface{}{"id": float64(1), "content": "tok tok", "answer": "42"}, IsUpdate: true})
	if len(voting.samples) != 1 {
		t.Errorf("expected 1 sample column, got %d", len(voting.samples))
	}
	if voting.samples[0].content != "tok tok" || voting.samples[0].answer != "42" {
		t.Errorf("unexpected sample: %+v", voting.samples[0])
	}

	socratic := NewSocraticViz(80, 24).(*SocraticViz)
	socratic.Update(client.StructuredEvent{EventType: "socratic", Data: map[string]interface{}{"question_num": float64(1), "question": "", "answer": ""}})
	socratic.Update(client.StructuredEvent{EventType: "socratic", Data: map[string]interface{}{"question_num": float64(1), "question": "Q1?", "answer": "A1"}, IsUpdate: true})
	if len(socratic.entries) != 1 || socratic.entries[0].question != "Q1?" || socratic.entries[0].answer != "A1" {
		t.Errorf("expected one replaced socratic entry, got %+v", socratic.entries)
	}

	react := NewSwimlaneViz(80, 24).(*SwimlaneViz)
	react.Update(client.StructuredEvent{EventType: "react_step", Data: map[string]interface{}{"step": float64(1), "thought": ""}})
	react.Update(client.StructuredEvent{EventType: "react_step", Data: map[string]interface{}{"step": float64(1), "thought": "first thought"}, IsUpdate: true})
	react.Update(client.StructuredEvent{EventType: "react_step", Data: map[string]interface{}{"step": float64(1), "thought": "first thought, continued"}, IsUpdate: true})
	reactOut := react.View()
	if strings.Count(reactOut, "[1] first") != 1 {
		t.Errorf("expected one updated swimlane row, got %q", reactOut)
	}
	if got := react.lane.View(); strings.Count(got, "[1]") != 1 {
		t.Errorf("expected a single row for step 1, got %q", got)
	}

	diff := NewDiffViz(80, 24).(*DiffViz)
	diff.Update(client.StructuredEvent{EventType: "iteration", Data: map[string]interface{}{"iteration": float64(1), "content": "", "score": float64(0)}})
	diff.Update(client.StructuredEvent{EventType: "iteration", Data: map[string]interface{}{"iteration": float64(1), "content": "draft text", "score": float64(0.5)}, IsUpdate: true})
	diff.Update(client.StructuredEvent{EventType: "iteration", Data: map[string]interface{}{"iteration": float64(2), "content": "second", "score": float64(0.9)}})
	out := diff.View()
	if strings.Count(out, "Iter ") != 2 || !strings.Contains(out, "draft text") || !strings.Contains(out, "second") {
		t.Errorf("expected replaced iteration rows in view, got %q", out)
	}
}
