package viz

import (
	"fmt"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/theme"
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
// react_step updates re-send the whole step, so steps are kept by step number and the
// lanes are rebuilt from that state rather than appending a row per event.
type SwimlaneViz struct {
	lane          *ui.Swimlane
	steps         []reactStepState
	index         map[int]int // step number -> index in steps
	finalAnswer   string
	width, height int
}

func swimlaneLanes() []ui.LaneConfig {
	return []ui.LaneConfig{
		{Name: "Thought", Color: theme.TextHex},
		{Name: "Action", Color: theme.AmberHex},
		{Name: "Observation", Color: theme.SteelHex},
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
	*v = *NewSwimlaneViz(v.width, v.height).(*SwimlaneViz)
}

func (v *SwimlaneViz) SetSize(width, height int) {
	v.width, v.height = width, height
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
}

func (v *SwimlaneViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "react_step":
		step := getInt(event.Data, "step")
		thought := getString(event.Data, "thought")
		action := getString(event.Data, "action")
		if input := getString(event.Data, "action_input"); input != "" {
			action += "(" + input + ")"
		}
		state := reactStepState{
			step: step, thought: thought, action: action,
			observation: getString(event.Data, "observation"),
		}
		if i, ok := v.index[step]; ok {
			v.steps[i] = state
		} else {
			if v.index == nil {
				v.index = make(map[int]int)
			}
			v.index[step] = len(v.steps)
			v.steps = append(v.steps, state)
		}
		v.rebuildRows()

	case "final":
		v.finalAnswer = getString(event.Data, "content")
		if v.finalAnswer == "" {
			v.finalAnswer = getString(event.Data, "answer")
		}
	}
}

func (v *SwimlaneViz) View() string {
	if v.finalAnswer != "" {
		return v.lane.View() + "\n\n" + answerSection(v.finalAnswer, v.width)
	}
	return v.lane.View()
}
