package ui

import (
	"agent-reasoning-tui/internal/theme"

	"charm.land/lipgloss/v2"
)

// SidebarWidth is the default text width of the strategy list; its border and
// padding add two columns. The ui.sidebar_width setting overrides the total.
const SidebarWidth = 20

// Semantic colours. Amber marks what is active; steel marks what is finished.
var (
	ColorPrimary   = theme.Amber
	ColorSecondary = theme.Steel
	ColorSuccess   = theme.Steel
	ColorWarning   = theme.Amber
	ColorError     = theme.Red
	ColorMuted     = theme.Faint
	ColorWhite     = theme.Text
	ColorBlack     = theme.Ink
)

var (
	TextStyle   = lipgloss.NewStyle().Foreground(theme.Text)
	StrongStyle = lipgloss.NewStyle().Foreground(theme.Text).Bold(true)
	QuietStyle  = lipgloss.NewStyle().Foreground(theme.Quiet)
	FaintStyle  = lipgloss.NewStyle().Foreground(theme.Faint)
	LineStyle   = lipgloss.NewStyle().Foreground(theme.Line)
	AccentStyle = lipgloss.NewStyle().Foreground(theme.Amber).Bold(true)
	SteelStyle  = lipgloss.NewStyle().Foreground(theme.Steel)
	ErrorStyle  = lipgloss.NewStyle().Foreground(theme.Red)
	HelpStyle   = FaintStyle

	SelectedStyle = lipgloss.NewStyle().Foreground(theme.Amber).Background(theme.Raised).Bold(true)
	ModalStyle    = lipgloss.NewStyle().
			Border(lipgloss.RoundedBorder()).
			BorderForeground(theme.Line).
			Padding(1, 2)
)
