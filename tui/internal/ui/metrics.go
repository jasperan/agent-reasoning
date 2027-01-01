package ui

import (
	"fmt"
	"strings"
	"time"
)

type MetricsBar struct {
	ttft     time.Duration
	tokens   int
	tps      float64
	duration time.Duration
	model    string
	width    int
	active   bool
}

func NewMetricsBar() *MetricsBar {
	return &MetricsBar{}
}

func (m *MetricsBar) SetTTFT(d time.Duration)     { m.ttft = d; m.active = true }
func (m *MetricsBar) SetTokens(n int)             { m.tokens = n; m.active = true }
func (m *MetricsBar) SetTPS(tps float64)          { m.tps = tps }
func (m *MetricsBar) SetDuration(d time.Duration) { m.duration = d; m.active = true }
func (m *MetricsBar) SetModel(model string)       { m.model = model }
func (m *MetricsBar) SetWidth(w int)              { m.width = w }
func (m *MetricsBar) Reset() {
	m.active = false
	m.tokens = 0
	m.tps = 0
	m.ttft = 0
	m.duration = 0
}

func TPSTier(tps float64) string {
	if tps > 30 {
		return "green"
	}
	if tps > 10 {
		return "yellow"
	}
	return "red"
}

// Stats joins value/label pairs such as "42.3" "tok/s" into one quiet line.
func Stats(pairs ...string) string {
	parts := make([]string, 0, len(pairs)/2)
	for i := 0; i+1 < len(pairs); i += 2 {
		if pairs[i] == "" {
			continue
		}
		part := QuietStyle.Render(pairs[i])
		if pairs[i+1] != "" {
			part += FaintStyle.Render(" " + pairs[i+1])
		}
		parts = append(parts, part)
	}
	return strings.Join(parts, FaintStyle.Render("  ·  "))
}

func (m *MetricsBar) View() string {
	if !m.active {
		return ""
	}
	first := ""
	if m.ttft > 0 {
		first = fmt.Sprintf("%.1fs", m.ttft.Seconds())
		if m.ttft < time.Second {
			first = fmt.Sprintf("%dms", m.ttft.Milliseconds())
		}
	}
	shown := ""
	if m.tokens > 0 {
		shown = fmt.Sprint(m.tokens)
	}
	rate := ""
	if m.tps > 0 {
		rate = fmt.Sprintf("%.1f", m.tps)
	}
	bar := Stats(
		fmt.Sprintf("%.1fs", m.duration.Seconds()), "total",
		first, "to first text",
		shown, "tokens shown",
		rate, "tok/s",
		m.model, "",
	)
	if m.width > 0 {
		return Clip(bar, m.width)
	}
	return bar
}
