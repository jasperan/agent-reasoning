package viz

import (
	"fmt"
	"strings"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

// answerStep numbers the entry that holds the final answer.
const answerStep = -1

type stepEntry struct {
	step     int
	content  string
	rendered string // cached section for content at the current width
}

// StepsViz renders CoT chain_step events as a numbered timeline that ends in the answer.
//
// chain_step updates re-send the full step content, so events are upserted by step
// number and a step is rendered again only when its content changes.
type StepsViz struct {
	steps         []stepEntry
	index         map[int]int // step number -> index in steps
	done          bool
	view          string
	viewValid     bool
	width, height int
}

func NewStepsViz(width, height int) Visualizer {
	return &StepsViz{width: width, height: height}
}

func (v *StepsViz) Reset() {
	*v = StepsViz{width: v.width, height: v.height}
}

func (v *StepsViz) SetSize(width, height int) {
	v.width, v.height = width, height
	for i := range v.steps {
		v.steps[i].rendered = ""
	}
	v.viewValid = false
}

func (v *StepsViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "chain_step":
		stepNum := getInt(event.Data, "step")
		content := getString(event.Data, "content")
		if i, ok := v.index[stepNum]; ok {
			if v.steps[i].content != content {
				v.steps[i].content = content
				v.steps[i].rendered = ""
				v.viewValid = false
			}
			return
		}
		if v.index == nil {
			v.index = make(map[int]int)
		}
		if n := len(v.steps); n > 0 {
			v.steps[n-1].rendered = "" // it is no longer the active one
		}
		v.index[stepNum] = len(v.steps)
		v.steps = append(v.steps, stepEntry{step: stepNum, content: content})
		v.viewValid = false

	case "final":
		answer := getString(event.Data, "content")
		if answer == "" {
			answer = getString(event.Data, "answer")
		}
		v.done = true
		if n := len(v.steps); n > 0 {
			v.steps[n-1].rendered = ""
		}
		v.steps = append(v.steps, stepEntry{step: answerStep, content: answer})
		v.viewValid = false
	}
}

func (v *StepsViz) View() string {
	if len(v.steps) == 0 {
		return waiting("steps")
	}
	if v.viewValid {
		return v.view
	}
	var parts []string
	for i := range v.steps {
		s := &v.steps[i]
		if s.rendered == "" && s.step == answerStep {
			s.rendered = answerSection(s.content, v.width)
		} else if s.rendered == "" {
			title, body := splitTitle(s.content)
			if v.done && i == len(v.steps)-2 {
				if steps := strings.TrimSuffix(body, strings.TrimSpace(v.steps[i+1].content)); steps != "" {
					body = steps
				}
				if at := answerMarker.FindStringIndex(body); at != nil {
					body = strings.TrimRight(body[:at[0]], " \n#*-_")
				}
			}
			s.rendered = section(fmt.Sprintf("Step %d", s.step), title, "",
				ui.MarkdownBlock(body, max(1, v.width-2), ui.QuietStyle),
				v.width, !v.done && i == len(v.steps)-1)
		}
		parts = append(parts, s.rendered)
	}
	v.view = strings.Join(parts, "\n\n")
	v.viewValid = true
	return v.view
}
