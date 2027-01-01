package ui

import "agent-reasoning-tui/internal/theme"

import "charm.land/lipgloss/v2"

// Header is the top line of the chat screen.
type Header struct {
	title     string
	model     string
	strategy  string
	connected bool
	width     int
}

// NewHeader creates a new header component
func NewHeader() *Header {
	return &Header{title: "Agent Reasoning TUI", model: "qwen3.5:4b", width: 80}
}

// SetModel updates the current model
func (h *Header) SetModel(model string) { h.model = model }

// SetStrategy updates the strategy shown as the model name's suffix.
func (h *Header) SetStrategy(strategy string) { h.strategy = strategy }

// SetConnected updates the connection status
func (h *Header) SetConnected(connected bool) { h.connected = connected }

// SetWidth updates the header width
func (h *Header) SetWidth(width int) { h.width = width }

// ModelName renders "model+strategy", the name any Ollama client would send.
func ModelName(model, strategy string) string {
	name := TextStyle.Render(model)
	if strategy != "" {
		name += AccentStyle.Render("+" + strategy)
	}
	return name
}

// View renders the title line and the rule under it.
func (h *Header) View() string {
	if h.width < 3 {
		return ""
	}
	status := SteelStyle.Render("● connected")
	if !h.connected {
		status = lipgloss.NewStyle().Foreground(theme.Red).Render("○ offline")
	}
	right := ModelName(h.model, h.strategy) + FaintStyle.Render("  ") + status
	inner := h.width - 2
	return " " + Fit(Spread(StrongStyle.Render(h.title), right, inner), inner, 1) + " \n" + Rule(h.width)
}
