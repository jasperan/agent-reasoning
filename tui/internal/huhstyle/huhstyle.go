// Package huhstyle gives charmbracelet/huh forms the colours of the other screens.
package huhstyle

import (
	"os"

	"agent-reasoning-tui/internal/theme"

	"charm.land/huh/v2"
	"charm.land/lipgloss/v2"
	"golang.org/x/term"
)

// Accessible reports whether the user requested screen-reader mode.
//
// Wire it into every form: huh then swaps the TUI for plain prompts, which is
// the only sane rendering when a screen reader is driving the terminal.
func Accessible() bool { return os.Getenv("ACCESSIBLE") != "" }

// Interactive reports whether stdin is a terminal, i.e. whether a form can
// actually be driven by a human.
//
// Callers must route around a prompt when this is false rather than into it:
// a huh form attached to a pipe or a cron job can never be answered.
//
// This must use term.IsTerminal, NOT an os.ModeCharDevice probe: /dev/null IS a
// character device, so a char-device check reports "interactive" for exactly the
// case it is supposed to reject, and a form would then hang forever on /dev/null.
func Interactive() bool { return term.IsTerminal(int(os.Stdin.Fd())) }

// NOTE ON ACCESSIBILITY, measured against huh v2.0.3:
//
// `WithAccessible` is only consulted inside Form.RunWithContext (form.go:676).
// Form.Init/Update/View never read the flag, so an *embedded* form (driven as a
// Bubble Tea component) renders identically with and without it -- screen-reader
// support is real only for a form run standalone via Form.Run().
//
// Pass WithAccessible(huhstyle.Accessible()) anyway (it is the correct intent and
// costs nothing), but never claim accessible support for an embedded form. If a
// flow genuinely must be accessible, run that form standalone on the
// Accessible() path instead of embedding it.

// Styles builds the form styles: an amber rail on the focused field and a quiet one on
// the others.
func Styles() *huh.Styles {
	t := huh.ThemeBase(true)
	fg := lipgloss.NewStyle().Foreground

	t.Focused.Base = lipgloss.NewStyle().
		PaddingLeft(1).
		Border(lipgloss.NormalBorder(), false, false, false, true).
		BorderForeground(theme.Amber)
	t.Focused.Card = t.Focused.Base

	t.Focused.Title = fg(theme.Text).Bold(true)
	t.Focused.NoteTitle = t.Focused.Title
	t.Focused.Description = fg(theme.Faint)
	t.Focused.Directory = fg(theme.Steel)
	t.Focused.File = fg(theme.Text)
	t.Focused.ErrorIndicator = t.Focused.ErrorIndicator.Foreground(theme.Red)
	t.Focused.ErrorMessage = t.Focused.ErrorMessage.Foreground(theme.Red)

	t.Focused.SelectSelector = t.Focused.SelectSelector.Foreground(theme.Amber).Bold(true)
	t.Focused.Option = fg(theme.Quiet)
	t.Focused.SelectedOption = fg(theme.Amber).Bold(true)
	t.Focused.NextIndicator = t.Focused.NextIndicator.Foreground(theme.Amber)
	t.Focused.PrevIndicator = t.Focused.PrevIndicator.Foreground(theme.Amber)
	t.Focused.MultiSelectSelector = t.Focused.MultiSelectSelector.Foreground(theme.Amber)
	t.Focused.SelectedPrefix = t.Focused.SelectedPrefix.Foreground(theme.Amber)
	t.Focused.UnselectedPrefix = t.Focused.UnselectedPrefix.Foreground(theme.Faint)
	t.Focused.UnselectedOption = fg(theme.Quiet)

	t.Focused.FocusedButton = t.Focused.FocusedButton.
		Foreground(theme.Ink).
		Background(theme.Amber).
		Bold(true)
	t.Focused.BlurredButton = t.Focused.BlurredButton.
		Foreground(theme.Text).
		Background(theme.Raised)

	t.Focused.TextInput.Cursor = fg(theme.Amber)
	t.Focused.TextInput.CursorText = lipgloss.NewStyle().Foreground(theme.Ink).Background(theme.Amber)
	t.Focused.TextInput.Placeholder = fg(theme.Faint)
	t.Focused.TextInput.Prompt = fg(theme.Amber)
	t.Focused.TextInput.Text = fg(theme.Text)

	t.Blurred = t.Focused
	t.Blurred.Base = t.Blurred.Base.BorderForeground(theme.Line)
	t.Blurred.Card = t.Blurred.Base
	t.Blurred.Title = fg(theme.Quiet)
	t.Blurred.SelectSelector = t.Blurred.SelectSelector.Foreground(theme.Steel)
	t.Blurred.SelectedOption = fg(theme.Text)
	t.Blurred.FocusedButton = t.Blurred.BlurredButton
	t.Blurred.MultiSelectSelector = lipgloss.NewStyle().SetString("  ")
	t.Blurred.NextIndicator = lipgloss.NewStyle()
	t.Blurred.PrevIndicator = lipgloss.NewStyle()

	t.Help.Ellipsis = fg(theme.Faint)
	t.Help.ShortKey = fg(theme.Quiet)
	t.Help.ShortDesc = fg(theme.Faint)
	t.Help.ShortSeparator = fg(theme.Line)
	t.Help.FullKey = fg(theme.Quiet)
	t.Help.FullDesc = fg(theme.Faint)
	t.Help.FullSeparator = fg(theme.Line)

	t.Group.Title = t.Focused.Title
	t.Group.Description = t.Focused.Description
	return t
}

// Theme adapts Styles to huh's Theme interface so it can be passed to
// Form.WithTheme. The isDark argument is ignored: this project ships a single
// dark palette by design.
func Theme(bool) *huh.Styles { return Styles() }
