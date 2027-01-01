package ui

import (
	"strings"

	"charm.land/lipgloss/v2"
)

// gaugeWithThreshold is a Meter with a mark where the target sits.
func gaugeWithThreshold(score, threshold float64, width int) func(lipgloss.Style) string {
	return func(style lipgloss.Style) string {
		mark := min(width-1, max(0, int(threshold*float64(width))))
		filled := int(min(1, max(0, score))*float64(width) + 0.5)
		cells := func(from, to int) string {
			solid := max(0, min(filled, to)-from)
			return style.Render(strings.Repeat("█", solid)) + LineStyle.Render(strings.Repeat("░", to-from-solid))
		}
		return cells(0, mark) + TextStyle.Render("│") + cells(mark+1, width)
	}
}

// Meter draws a filled bar for a fraction between 0 and 1.
func Meter(fraction float64, width int, style lipgloss.Style) string {
	filled := int(min(1, max(0, fraction))*float64(width) + 0.5)
	return style.Render(strings.Repeat("█", filled)) + LineStyle.Render(strings.Repeat("░", width-filled))
}
