package viz

import (
	"fmt"
	"strings"

	"agent-reasoning-tui/internal/client"

	"charm.land/lipgloss/v2"
)

var (
	stepHeaderStyle = lipgloss.NewStyle().
			Foreground(lipgloss.Color("#00FFFF")).
			Bold(true)
	stepBoxStyle = lipgloss.NewStyle().
			Border(lipgloss.RoundedBorder()).
			BorderForeground(lipgloss.Color("#00FFFF")).
			Padding(0, 1)
	finalBoxStyle = lipgloss.NewStyle().
			Border(lipgloss.DoubleBorder()).
			BorderForeground(lipgloss.Color("#00FF00")).
			Padding(0, 1)
	stepSepStyle = lipgloss.NewStyle().Foreground(lipgloss.Color("#444444"))
)

type stepEntry struct {
	step     int
	label    string
	content  string
	isFinal  bool
	rendered string // cached box for content at the current width
}

// StepsViz renders CoT chain_step events as numbered panels.
//
// chain_step updates re-send the full step content on every chunk, so events
// are upserted by step number and each step's box is rendered only when its
// content changes.
type StepsViz struct {
	steps         []stepEntry
	index         map[int]int // step number -> index in steps
	finalIdx      int         // index of the final answer entry, -1 if none
	view          string
	viewValid     bool
	width, height int
}

func NewStepsViz(width, height int) Visualizer {
	return &StepsViz{finalIdx: -1, width: width, height: height}
}

func (v *StepsViz) Reset() {
	v.steps = nil
	v.index = nil
	v.finalIdx = -1
	v.view = ""
	v.viewValid = false
}

func (v *StepsViz) SetSize(width, height int) {
	v.width = width
	v.height = height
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
		label := fmt.Sprintf("Step %d", stepNum)
		if stepNum == 0 {
			label = "Step"
		}
		if v.index == nil {
			v.index = make(map[int]int)
		}
		v.index[stepNum] = len(v.steps)
		v.steps = append(v.steps, stepEntry{step: stepNum, label: label, content: content})
		v.viewValid = false

	case "final":
		content := getString(event.Data, "content")
		if content == "" {
			content = getString(event.Data, "answer")
		}
		if v.finalIdx >= 0 && v.finalIdx < len(v.steps) {
			if v.steps[v.finalIdx].content != content {
				v.steps[v.finalIdx].content = content
				v.steps[v.finalIdx].rendered = ""
				v.viewValid = false
			}
			return
		}
		v.finalIdx = len(v.steps)
		v.steps = append(v.steps, stepEntry{label: "Answer", content: content, isFinal: true})
		v.viewValid = false
	}
}

func (v *StepsViz) View() string {
	if len(v.steps) == 0 {
		return stepSepStyle.Render("Waiting for steps...")
	}
	if v.viewValid {
		return v.view
	}

	innerWidth := v.width - 4 // account for border + padding
	if innerWidth < 10 {
		innerWidth = 10
	}

	sep := strings.Repeat("─", innerWidth)
	parts := make([]string, len(v.steps))
	for i := range v.steps {
		s := &v.steps[i]
		if s.rendered == "" {
			var header string
			if s.isFinal {
				header = lipgloss.NewStyle().Foreground(lipgloss.Color("#00FF00")).Bold(true).Render(s.label)
			} else {
				header = stepHeaderStyle.Render(s.label)
			}

			body := strings.Join([]string{header, sep, wrapText(s.content, innerWidth)}, "\n")

			if s.isFinal {
				s.rendered = finalBoxStyle.Width(innerWidth).Render(body)
			} else {
				s.rendered = stepBoxStyle.Width(innerWidth).Render(body)
			}
		}
		parts[i] = s.rendered
	}

	v.view = strings.Join(parts, "\n")
	v.viewValid = true
	return v.view
}

// wrapText wraps s at width characters (simple word-wrap).
func wrapText(s string, width int) string {
	if width <= 0 || len(s) <= width {
		return s
	}
	var lines []string
	for len(s) > width {
		cut := width
		// Try to break at a space
		for cut > 0 && s[cut-1] != ' ' {
			cut--
		}
		if cut == 0 {
			cut = width
		}
		lines = append(lines, s[:cut])
		s = strings.TrimLeft(s[cut:], " ")
	}
	if s != "" {
		lines = append(lines, s)
	}
	return strings.Join(lines, "\n")
}
