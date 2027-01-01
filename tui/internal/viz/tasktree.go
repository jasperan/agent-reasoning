package viz

import (
	"fmt"
	"strings"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

type taskEntry struct {
	id          string
	description string
	status      string
	result      string
}

// TaskTreeViz renders Decomposed and Least-to-Most tasks as a checklist with results.
//
// Task updates re-send the full task, so tasks are upserted by id.
type TaskTreeViz struct {
	tasks         []taskEntry
	index         map[string]int // task id -> index in tasks
	answer        string
	draft         string // the answer while it is being written
	width, height int
}

func NewTaskTreeViz(width, height int) Visualizer {
	return &TaskTreeViz{width: width, height: height}
}

func (v *TaskTreeViz) Reset() {
	*v = TaskTreeViz{width: v.width, height: v.height}
}

func (v *TaskTreeViz) SetSize(width, height int) {
	v.width, v.height = width, height
}

func (v *TaskTreeViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "task":
		// SubTask ids are integers on the wire; getID also accepts strings.
		id := getID(event.Data, "id")
		status := getString(event.Data, "status")
		result := getString(event.Data, "result")
		if i, ok := v.index[id]; ok {
			if status != "" {
				v.tasks[i].status = status
			}
			if result != "" {
				v.tasks[i].result = result
			}
			return
		}
		if v.index == nil {
			v.index = make(map[string]int)
		}
		v.index[id] = len(v.tasks)
		v.tasks = append(v.tasks, taskEntry{
			id: id, description: getString(event.Data, "description"), status: status, result: result,
		})

	case "text":
		if text := getString(event.Data, "content"); len(v.tasks) > 0 && v.done() == len(v.tasks) && !isBanner(text) {
			v.draft += text
		}

	case "final":
		v.answer = getString(event.Data, "content")
		for i, t := range v.tasks {
			if t.status == "running" {
				v.tasks[i].status = "completed"
			}
		}
	}
}

func (v *TaskTreeViz) done() int {
	n := 0
	for _, t := range v.tasks {
		if t.status == "completed" {
			n++
		}
	}
	return n
}

func (v *TaskTreeViz) View() string {
	if len(v.tasks) == 0 {
		return waiting("tasks")
	}
	done := v.done()
	count := ui.QuietStyle.Render(fmt.Sprintf("  %d of %d sub-tasks done", done, len(v.tasks)))
	lines := []string{
		ui.Meter(float64(done)/float64(len(v.tasks)), min(30, max(5, v.width-30)), ui.AccentStyle) + count,
		"",
	}
	inner := max(1, v.width-4)
	for _, t := range v.tasks {
		mark, style := "○", ui.FaintStyle
		switch t.status {
		case "running":
			mark, style = "●", ui.AccentStyle
		case "completed":
			mark, style = "✓", ui.SteelStyle
		case "failed":
			mark, style = "✗", ui.ErrorStyle
		}
		title := ui.Markdown(headline(t.description), inner, ui.TextStyle)
		if t.status == "pending" || t.status == "" {
			title = ui.Markdown(headline(t.description), inner, ui.QuietStyle)
		}
		for i, line := range title {
			if i == 0 {
				lines = append(lines, style.Render(mark)+" "+line)
			} else {
				lines = append(lines, "  "+line)
			}
		}
		if t.result == "" {
			continue
		}
		var result []string
		if t.status == "running" {
			result = ui.Tail(ui.MarkdownBlock(t.result, inner, ui.QuietStyle), 3)
		} else {
			result = ui.MarkdownBlock(conclusion(t.result), inner, ui.QuietStyle)
			result = result[:min(len(result), 2)]
		}
		for _, line := range result {
			lines = append(lines, "  "+ui.LineStyle.Render("│ ")+line)
		}
	}
	if v.answer != "" {
		lines = append(lines, "", answerSection(v.answer, v.width))
	} else if v.draft != "" {
		lines = append(lines, "", draftSection(v.draft, v.width, max(4, v.height-len(lines)-3)))
	}
	return strings.Join(lines, "\n")
}
