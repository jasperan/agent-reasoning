package viz

import (
	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

// DiffViz renders Reflection/Refinement iteration events.
type DiffViz struct {
	view          *ui.DiffView
	answer        string
	width, height int
}

func NewDiffViz(width, height int) Visualizer {
	return &DiffViz{view: ui.NewDiffView(width, height), width: width, height: height}
}

func (v *DiffViz) Reset() {
	*v = DiffViz{view: ui.NewDiffView(v.width, v.height), width: v.width, height: v.height}
}

func (v *DiffViz) SetSize(width, height int) {
	v.width, v.height = width, height
	v.view.SetSize(width, height)
}

func (v *DiffViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "iteration", "refinement":
		content := getString(event.Data, "content")
		if content == "" {
			// Reflection/refinement events carry draft/critique/improvement.
			content = getString(event.Data, "draft")
			if improvement := getString(event.Data, "improvement"); improvement != "" {
				content = improvement
			}
		}
		// Updates re-send the whole iteration; replace it in place.
		v.view.Set(getInt(event.Data, "iteration"), ui.Iteration{
			Content: content, Critique: getString(event.Data, "critique"), Score: getFloat(event.Data, "score"),
		})

	case "final":
		v.answer = getString(event.Data, "content")
	}
}

func (v *DiffViz) View() string {
	passes := v.view.View()
	if passes == "" && v.answer == "" {
		return waiting("drafts")
	}
	if v.answer == "" {
		return passes
	}
	return passes + "\n\n" + answerSection(v.answer, v.width)
}
