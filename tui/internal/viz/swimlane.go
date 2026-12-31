package viz

import (
	"fmt"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

type reactStepState struct {
	step        int
	thought     string
	action      string
	observation string
}

// SwimlaneViz renders ReAct react_step events as a 3-lane swimlane.
//
// react_step updates re-send the whole step on every token, so steps are kept
// by step number and the lanes are rebuilt from that state rather than
// appending a row per event.
type SwimlaneViz struct {
	lane          *ui.Swimlane
	steps         []reactStepState
	index         map[int]int // step number -> index in steps
	finalAnswer   string
	width, height int
}

func swimlaneLanes() []ui.LaneConfig {
	return []ui.LaneConfig{
		{Name: "Thought", Color: "#00FFFF"},
		{Name: "Action", Color: "#FFFF00"},
		{Name: "Observation", Color: "#00FF00"},
	}
}

func NewSwimlaneViz(width, height int) Visualizer {
	return &SwimlaneViz{
		lane:   ui.NewSwimlane(width, height, swimlaneLanes()),
		width:  width,
		height: height,
	}
}

func (v *SwimlaneViz) Reset() {
	v.lane = ui.NewSwimlane(v.width, v.height, swimlaneLanes())
	v.steps = nil
	v.index = nil
	v.finalAnswer = ""
}

func (v *SwimlaneViz) SetSize(width, height int) {
	v.width = width
	v.height = height
	v.lane = ui.NewSwimlane(width, height, swimlaneLanes())
	v.rebuildRows()
}

func (v *SwimlaneViz) rebuildRows() {
	v.lane.Reset()
	for _, s := range v.steps {
		prefix := fmt.Sprintf("[%d] ", s.step)
		if s.thought != "" {
			v.lane.AddRow(0, prefix+s.thought)
		}
		if s.action != "" {
			v.lane.AddRow(1, prefix+s.action)
		}
		if s.observation != "" {
			v.lane.AddRow(2, prefix+s.observation)
		}
	}
	if v.finalAnswer != "" {
		v.lane.AddRow(0, "→ "+v.finalAnswer)
	}
}

func (v *SwimlaneViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "react_step":
		step := getInt(event.Data, "step")
		thought := getString(event.Data, "thought")
		action := getString(event.Data, "action")
		observation := getString(event.Data, "observation")

		if i, ok := v.index[step]; ok {
			v.steps[i].thought = thought
			v.steps[i].action = action
			v.steps[i].observation = observation
		} else {
			if v.index == nil {
				v.index = make(map[int]int)
			}
			v.index[step] = len(v.steps)
			v.steps = append(v.steps, reactStepState{
				step: step, thought: thought, action: action, observation: observation,
			})
		}
		v.rebuildRows()

	case "final":
		answer := getString(event.Data, "content")
		if answer == "" {
			answer = getString(event.Data, "answer")
		}
		if answer != "" {
			v.finalAnswer = answer
			v.rebuildRows()
		}
	}
}

func (v *SwimlaneViz) View() string {
	return v.lane.View()
}
