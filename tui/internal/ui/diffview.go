package ui

import (
	"fmt"
	"strings"

	"charm.land/lipgloss/v2"
)

// Iteration holds one refinement pass.
type Iteration struct {
	Content string
	Score   float64
}

var (
	gaugeFilledAbove = lipgloss.NewStyle().Foreground(lipgloss.Color("#00FF00"))
	gaugeFilledBelow = lipgloss.NewStyle().Foreground(lipgloss.Color("#FFFF00"))
	gaugeEmpty       = lipgloss.NewStyle().Foreground(lipgloss.Color("#666666"))
	diffHeaderStyle  = lipgloss.NewStyle().Bold(true).Foreground(lipgloss.Color("#00FFFF"))
)

// DiffView renders iterations with score gauges.
//
// Each iteration's block (header + gauge + truncated content) is rendered once
// and cached, because streaming updates re-send the iteration on every token
// and bubbletea calls View after each one.
type DiffView struct {
	iterations    []Iteration
	rendered      []string // cached block per iteration
	threshold     float64
	width, height int
}

func NewDiffView(width, height int) *DiffView {
	return &DiffView{width: width, height: height, threshold: 0.9}
}

// SetThreshold updates the score threshold.
func (d *DiffView) SetThreshold(t float64) {
	d.threshold = t
	d.rendered = nil
}

// AddIteration appends a new content+score pair.
func (d *DiffView) AddIteration(content string, score float64) {
	d.iterations = append(d.iterations, Iteration{Content: content, Score: score})
	d.rendered = append(d.rendered, "")
}

// SetIteration replaces the iteration at 1-based index n, growing the list if
// needed. It is used for streaming updates of an existing iteration.
func (d *DiffView) SetIteration(n int, content string, score float64) {
	if n < 1 {
		d.AddIteration(content, score)
		return
	}
	for len(d.iterations) < n {
		d.iterations = append(d.iterations, Iteration{})
		d.rendered = append(d.rendered, "")
	}
	d.iterations[n-1] = Iteration{Content: content, Score: score}
	d.rendered[n-1] = ""
}

func (d *DiffView) renderIteration(i int) string {
	for len(d.rendered) < len(d.iterations) {
		d.rendered = append(d.rendered, "")
	}
	if d.rendered[i] != "" {
		return d.rendered[i]
	}
	it := d.iterations[i]
	// Gauge width: leave room for label "Iter N: [gauge] 0.00"
	gaugeWidth := d.width - 20
	if gaugeWidth < 5 {
		gaugeWidth = 5
	}
	header := diffHeaderStyle.Render(fmt.Sprintf("Iter %d:", i+1))
	gauge := renderGauge(it.Score, d.threshold, gaugeWidth)
	scoreTxt := fmt.Sprintf(" %.2f", it.Score)
	topLine := header + " " + gauge + scoreTxt
	contentLine := truncateStr(it.Content, d.width)
	d.rendered[i] = topLine + "\n" + contentLine
	return d.rendered[i]
}

// View renders stacked iterations with score gauge bars.
func (d *DiffView) View() string {
	if len(d.iterations) == 0 {
		return ""
	}

	var blocks []string
	linesBudget := d.height
	for i := range d.iterations {
		if linesBudget <= 0 {
			break
		}
		blocks = append(blocks, d.renderIteration(i))
		linesBudget -= 2
		if i < len(d.iterations)-1 {
			blocks = append(blocks, strings.Repeat("─", d.width))
			linesBudget--
		}
	}
	return strings.Join(blocks, "\n")
}

// renderGauge builds a ████░░░░ bar with threshold marker.
func renderGauge(score, threshold float64, width int) string {
	if score < 0 {
		score = 0
	}
	if score > 1 {
		score = 1
	}
	filled := int(score * float64(width))
	threshPos := int(threshold * float64(width))

	var sb strings.Builder
	atOrAbove := score >= threshold
	for i := 0; i < width; i++ {
		if i == threshPos && threshPos < width {
			sb.WriteRune('│')
			continue
		}
		if i < filled {
			ch := "█"
			if atOrAbove {
				sb.WriteString(gaugeFilledAbove.Render(ch))
			} else {
				sb.WriteString(gaugeFilledBelow.Render(ch))
			}
		} else {
			sb.WriteString(gaugeEmpty.Render("░"))
		}
	}
	return sb.String()
}
