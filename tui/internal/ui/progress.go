package ui

import "fmt"

// ProgressBar is a labeled progress bar with stages.
type ProgressBar struct {
	stages  []string
	current int
	width   int
}

func NewProgressBar(stages []string, width int) *ProgressBar {
	return &ProgressBar{stages: stages, width: width}
}

// SetCurrent sets the current stage index (0-based).
func (p *ProgressBar) SetCurrent(stage int) {
	p.current = stage
}

// View renders: [████░░░░░░] Stage 2/5: Clarity
func (p *ProgressBar) View() string {
	n := len(p.stages)
	if n == 0 {
		return ""
	}
	idx := min(max(0, p.current), n-1)
	label := fmt.Sprintf(" Stage %d/%d: %s", idx+1, n, p.stages[idx])
	barWidth := min(40, max(4, p.width-len([]rune(label))-2))
	return Clip(FaintStyle.Render("[")+Meter(float64(idx+1)/float64(n), barWidth, AccentStyle)+
		FaintStyle.Render("]")+StrongStyle.Render(label), max(20, p.width))
}
