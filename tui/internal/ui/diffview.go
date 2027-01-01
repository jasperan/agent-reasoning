package ui

import (
	"fmt"
	"strings"
)

// Iteration holds one refinement pass.
type Iteration struct {
	Content  string
	Critique string
	Score    float64
}

// DiffView shows each pass of a draft with its score against the threshold.
type DiffView struct {
	iterations    []Iteration
	threshold     float64
	width, height int
}

func NewDiffView(width, height int) *DiffView {
	return &DiffView{width: width, height: height, threshold: 0.9}
}

// SetThreshold updates the score threshold.
func (d *DiffView) SetThreshold(t float64) { d.threshold = t }

// SetSize updates the dimensions, keeping the iterations.
func (d *DiffView) SetSize(width, height int) { d.width, d.height = width, height }

// AddIteration appends a new content+score pair.
func (d *DiffView) AddIteration(content string, score float64) {
	d.iterations = append(d.iterations, Iteration{Content: content, Score: score})
}

// SetIteration replaces the iteration at 1-based index n, growing the list if
// needed. It is used for streaming updates of an existing iteration.
func (d *DiffView) SetIteration(n int, content string, score float64) {
	d.Set(n, Iteration{Content: content, Score: score})
}

// Set replaces the iteration at 1-based index n, or appends when n is below 1.
func (d *DiffView) Set(n int, it Iteration) {
	if n < 1 {
		d.iterations = append(d.iterations, it)
		return
	}
	for len(d.iterations) < n {
		d.iterations = append(d.iterations, Iteration{})
	}
	d.iterations[n-1] = it
}

// View gives the newest pass the most room and keeps a short trace of the earlier ones.
func (d *DiffView) View() string {
	n := len(d.iterations)
	if n == 0 {
		return ""
	}
	var lines []string
	for i, it := range d.iterations {
		if i > 0 {
			lines = append(lines, Rule(d.width))
		}
		style := SteelStyle
		title := QuietStyle
		if i == n-1 {
			style, title = AccentStyle, StrongStyle
		}
		label := fmt.Sprintf("Iter %d:", i+1)
		score := ""
		if it.Score > 0 {
			score = fmt.Sprintf(" %.2f", it.Score)
		}
		head := title.Render(label)
		if it.Score > 0 {
			gauge := gaugeWithThreshold(it.Score, d.threshold, min(30, max(5, d.width-len(label)-8)))
			head += " " + gauge(style) + QuietStyle.Render(score)
		}
		lines = append(lines, head)

		room := 2
		if i == n-1 {
			room = max(4, d.height-3*(n-1)-5)
		}
		body := MarkdownBlock(it.Content, d.width, TextStyle)
		if i < n-1 {
			body = MarkdownBlock(it.Content, d.width, FaintStyle)
			if len(body) > room {
				body = append(body[:room-1], Clip(body[room-1], max(1, d.width-2))+FaintStyle.Render(" …"))
			}
		} else {
			body = Tail(body, room)
		}
		lines = append(lines, body...)
		if it.Critique != "" {
			critique := MarkdownBlock("**Critique** "+Feedback(it.Critique), d.width, SteelStyle)
			lines = append(lines, critique[:min(len(critique), 3)]...)
		}
	}
	return strings.Join(lines, "\n")
}
