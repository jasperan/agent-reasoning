package viz

import (
	"fmt"
	"strings"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

type pipelineStage struct {
	name     string
	content  string
	critique string
	score    float64
}

// PipelineViz renders Complex Refinement pipeline events with a progress bar.
type PipelineViz struct {
	stages        []pipelineStage
	index         map[string]int // stage name -> index in stages
	totalStages   int
	currentStage  int
	answer        string
	width, height int
}

func NewPipelineViz(width, height int) Visualizer {
	return &PipelineViz{width: width, height: height}
}

func (v *PipelineViz) Reset() {
	*v = PipelineViz{width: v.width, height: v.height}
}

func (v *PipelineViz) SetSize(width, height int) {
	v.width, v.height = width, height
}

func (v *PipelineViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "pipeline":
		// The server emits stage_index/stage_name/draft/critique/score; older
		// fixtures use stage_number/total_stages/content. Stages are keyed by name.
		name := getString(event.Data, "stage_name")
		// stage_index is 0-based on the wire; stage_number (fixtures) is 1-based.
		v.currentStage = getInt(event.Data, "stage_index")
		if _, ok := event.Data["stage_index"]; !ok {
			v.currentStage = max(0, getInt(event.Data, "stage_number")-1)
		}
		if total := getInt(event.Data, "total_stages"); total > 0 {
			v.totalStages = total
		}
		content := getString(event.Data, "draft")
		if content == "" {
			content = getString(event.Data, "content")
		}
		stage := pipelineStage{
			name: name, content: content,
			critique: getString(event.Data, "critique"), score: getFloat(event.Data, "score"),
		}
		if v.index == nil {
			v.index = make(map[string]int)
		}
		if i, ok := v.index[name]; ok {
			v.stages[i] = stage
		} else {
			v.index[name] = len(v.stages)
			v.stages = append(v.stages, stage)
		}

	case "final":
		v.answer = getString(event.Data, "content")
	}
}

func (v *PipelineViz) View() string {
	if len(v.stages) == 0 {
		return waiting("pipeline stages")
	}
	total := max(v.totalStages, 5) // the pipeline always runs five stages
	names := make([]string, max(total, v.currentStage+1))
	names[v.currentStage] = v.stages[len(v.stages)-1].name
	progress := ui.NewProgressBar(names, v.width)
	progress.SetCurrent(v.currentStage)

	parts := []string{progress.View()}
	for i, stage := range v.stages {
		last := i == len(v.stages)-1
		score := ""
		if stage.score > 0 {
			score = fmt.Sprintf("score %.2f", stage.score)
		}
		var body []string
		if last && v.answer == "" {
			body = ui.Tail(ui.MarkdownBlock(stage.content, max(1, v.width-2), ui.QuietStyle), max(4, v.height-3*i-10))
		}
		if stage.critique != "" {
			critique := ui.MarkdownBlock("**Critique** "+ui.Feedback(stage.critique), max(1, v.width-2), ui.SteelStyle)
			body = append(body, critique[:min(len(critique), 2)]...)
		}
		parts = append(parts, section(stage.name, "", score, body, v.width, last && v.answer == ""))
	}
	if v.answer != "" {
		body := ui.MarkdownBlock(v.answer, max(1, v.width-2), ui.TextStyle)
		parts = append(parts, section("Final", "", "", body, v.width, true))
	}
	return strings.Join(parts, "\n\n")
}
