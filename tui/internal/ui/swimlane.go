package ui

import (
	"slices"
	"strings"

	"charm.land/lipgloss/v2"
)

// LaneConfig defines a swimlane's name and color.
type LaneConfig struct {
	Name  string
	Color string
}

// Swimlane renders parallel vertical tracks. Entries added from left to right share a
// row, so one thought lines up with the action and observation that follow it.
type Swimlane struct {
	lanes         []LaneConfig
	rows          [][]string // one cell per lane
	lastLane      int
	width, height int
}

func NewSwimlane(width, height int, lanes []LaneConfig) *Swimlane {
	return &Swimlane{lanes: lanes, width: width, height: height}
}

// Reset removes all rows.
func (s *Swimlane) Reset() {
	s.rows = nil
}

// AddRow adds content to the specified lane index.
func (s *Swimlane) AddRow(lane int, content string) {
	if lane < 0 || lane >= len(s.lanes) {
		return
	}
	if len(s.rows) == 0 || lane <= s.lastLane {
		s.rows = append(s.rows, make([]string, len(s.lanes)))
	}
	s.rows[len(s.rows)-1][lane] = content
	s.lastLane = lane
}

// View renders the lanes. Earlier rows are shortened so the newest one stays readable.
func (s *Swimlane) View() string {
	if len(s.lanes) == 0 {
		return ""
	}
	laneWidth := max(1, (s.width-3*(len(s.lanes)-1))/len(s.lanes))
	divider := LineStyle.Render(" │ ")

	heads := make([]string, len(s.lanes))
	bars := make([]string, len(s.lanes))
	for i, lane := range s.lanes {
		style := lipgloss.NewStyle().Foreground(lipgloss.Color(lane.Color)).Bold(true)
		heads[i] = style.Render(Fit(lane.Name, laneWidth, 1))
		bars[i] = strings.Repeat("─", laneWidth)
	}
	head := []string{strings.Join(heads, divider), LineStyle.Render(strings.Join(bars, "─┼─"))}

	var lines []string
	blank := strings.Repeat(" ", laneWidth)
	for r, row := range s.rows {
		limit := 2
		if r == len(s.rows)-1 {
			limit = max(3, s.height-3*r-6)
		}
		if r > 0 {
			lines = append(lines, strings.Join(slices.Repeat([]string{blank}, len(s.lanes)), divider))
		}
		cells := make([][]string, len(row))
		tall := 1
		for i, text := range row {
			style := QuietStyle
			if i > 0 {
				style = lipgloss.NewStyle().Foreground(lipgloss.Color(s.lanes[i].Color))
			}
			cells[i] = MarkdownBlock(text, laneWidth, style)
			if len(cells[i]) > limit {
				cells[i] = cells[i][:limit]
				cells[i][limit-1] = Clip(cells[i][limit-1], laneWidth-2) + FaintStyle.Render(" …")
			}
			tall = max(tall, len(cells[i]))
		}
		for l := range tall {
			parts := make([]string, len(cells))
			for i, cell := range cells {
				text := ""
				if l < len(cell) {
					text = cell[l]
				}
				parts[i] = Fit(text, laneWidth, 1)
			}
			lines = append(lines, strings.Join(parts, divider))
		}
	}
	return strings.Join(append(head, Tail(lines, max(0, s.height-2))...), "\n")
}
