// Package theme holds the colours shared by every screen and form.
//
// The palette matches the live explorer: ink and surface, two text tones, amber
// for what is active or selected, and steel for the quiet second series.
package theme

import "charm.land/lipgloss/v2"

const (
	TextHex  = "#e9eaee"
	AmberHex = "#e0a253"
	SteelHex = "#7d94ab"
)

var (
	Ink    = lipgloss.Color("#0e1013")
	Raised = lipgloss.Color("#1e232b")
	Line   = lipgloss.Color("#323945")
	Text   = lipgloss.Color(TextHex)
	Quiet  = lipgloss.Color("#a3a9b8")
	Faint  = lipgloss.Color("#747c8c")
	Amber  = lipgloss.Color(AmberHex)
	Steel  = lipgloss.Color(SteelHex)
	Red    = lipgloss.Color("#d9776c")
)
