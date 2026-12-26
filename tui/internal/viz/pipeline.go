package viz

import (
	"fmt"
	"strings"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"

	"charm.land/lipgloss/v2"
)

var (
	pipelineStageStyle   = lipgloss.NewStyle().Bold(true).Foreground(lipgloss.Color("#FFFF00"))
	pipelineContentStyle = lipgloss.NewStyle().Foreground(lipgloss.Color("#CCCCCC"))
	pipelineScoreStyle   = lipgloss.NewStyle().Foreground(lipgloss.Color("#00FF00"))
)

type pipelineStage struct {
	name    string
	content string
	score   float64
}

// PipelineViz renders Complex Refinement pipeline events with a progress bar.
type PipelineViz struct {
	progress      *ui.ProgressBar
	stages        []pipelineStage
	index         map[string]int // stage name -> index in stages
	stageNames    []string
	stageSeen     map[string]bool
	totalStages   int
	currentStage  int
	width, height int
}

func NewPipelineViz(width, height int) Visualizer {
	return &PipelineViz{
		width:  width,
		height: height,
	}
}

func (v *PipelineViz) Reset() {
	v.progress = nil
	v.stages = nil
	v.index = nil
	v.stageNames = nil
	v.stageSeen = nil
	v.totalStages = 0
	v.currentStage = 0
}

func (v *PipelineViz) SetSize(width, height int) {
	v.width = width
	v.height = height
	if v.progress != nil {
		v.progress = ui.NewProgressBar(v.stageNames, width)
		v.progress.SetCurrent(v.currentStage)
	}
}

func (v *PipelineViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "pipeline":
		// The server emits stage_index/stage_name/iteration_in_stage/draft/
		// critique/feedback/score; older fixtures use stage_number/total_stages/
		// content. The upsert key is the stage name.
		stageName := getString(event.Data, "stage_name")
		// stage_index is 0-based on the wire; stage_number (fixtures) is 1-based.
		currentStage := getInt(event.Data, "stage_index")
		if _, ok := event.Data["stage_index"]; !ok {
			currentStage = getInt(event.Data, "stage_number") - 1
		}
		total := getInt(event.Data, "total_stages")
		content := getString(event.Data, "draft")
		if content == "" {
			content = getString(event.Data, "content")
		}
		if c := getString(event.Data, "critique"); c != "" {
			if content != "" {
				content += "\n"
			}
			content += "Critique: " + c
		}
		score := getFloat(event.Data, "score")

		if total > 0 && total != v.totalStages {
			v.totalStages = total
		}

		// Build stage names list on first event or when we get a new stage name
		if stageName != "" {
			if v.stageSeen == nil {
				v.stageSeen = make(map[string]bool)
			}
			if !v.stageSeen[stageName] {
				v.stageSeen[stageName] = true
				v.stageNames = append(v.stageNames, stageName)
			}
		}

		// Rebuild progress bar
		v.currentStage = currentStage
		if v.currentStage < 0 {
			v.currentStage = 0
		}
		v.progress = ui.NewProgressBar(v.stageNames, v.width)
		v.progress.SetCurrent(v.currentStage)

		// Upsert stage content
		if v.index == nil {
			v.index = make(map[string]int)
		}
		if i, ok := v.index[stageName]; ok {
			v.stages[i].content = content
			v.stages[i].score = score
		} else {
			v.index[stageName] = len(v.stages)
			v.stages = append(v.stages, pipelineStage{name: stageName, content: content, score: score})
		}

	case "final":
		content := getString(event.Data, "content")
		if content != "" {
			v.stages = append(v.stages, pipelineStage{name: "Final", content: content, score: 1.0})
			v.stageNames = append(v.stageNames, "Final")
			v.currentStage = len(v.stageNames) - 1
			if v.progress != nil {
				v.progress = ui.NewProgressBar(v.stageNames, v.width)
				v.progress.SetCurrent(v.currentStage)
			}
		}
	}
}

func (v *PipelineViz) View() string {
	if v.progress == nil {
		return "Waiting for pipeline stages..."
	}

	var lines []string
	lines = append(lines, v.progress.View())
	lines = append(lines, strings.Repeat("─", v.width))

	for _, stage := range v.stages {
		header := pipelineStageStyle.Render(stage.name)
		scoreStr := ""
		if stage.score > 0 {
			scoreStr = pipelineScoreStyle.Render(fmt.Sprintf(" [%.2f]", stage.score))
		}
		lines = append(lines, header+scoreStr)
		lines = append(lines, pipelineContentStyle.Render(wrapText(stage.content, v.width-2)))
		lines = append(lines, "")
	}

	return strings.Join(lines, "\n")
}
