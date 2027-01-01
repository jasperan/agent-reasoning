package ui

import (
	"strings"

	"charm.land/bubbles/v2/help"
	"charm.land/bubbles/v2/key"
	"charm.land/lipgloss/v2"
)

// selectorKeys describes the keys that are active while the model selector is open.
// ChatView handles them (MoveUp/MoveDown/Selected), but they are declared here so the
// hint the user reads is generated from the same list that documents the keys, rather
// than being a second hand-maintained copy of them.
var selectorKeys = struct {
	Navigate key.Binding
	Select   key.Binding
	Cancel   key.Binding
}{
	Navigate: key.NewBinding(key.WithKeys("up", "down", "k", "j"), key.WithHelp("↑/↓", "navigate")),
	Select:   key.NewBinding(key.WithKeys("enter"), key.WithHelp("Enter", "select")),
	Cancel:   key.NewBinding(key.WithKeys("esc"), key.WithHelp("Esc", "cancel")),
}

func selectorHelpBindings() []key.Binding {
	return []key.Binding{selectorKeys.Navigate, selectorKeys.Select, selectorKeys.Cancel}
}

// selectorHint renders the binding hints for the selector.
//
// Both halves of the HZ-7 workaround are applied: bubbles/help only truncates when
// its width is non-zero, so the width is always set, and the result is additionally
// bounded with MaxWidth because help's own truncation is non-monotonic - it appends
// an item that does not fit when the ellipsis would not fit either.
func selectorHint(width int) string {
	if width < 1 {
		width = 1
	}
	h := help.New()
	h.ShortSeparator = "  "
	h.Styles.ShortKey = HelpStyle
	h.Styles.ShortDesc = HelpStyle
	h.Styles.ShortSeparator = HelpStyle
	h.SetWidth(width)
	return lipgloss.NewStyle().MaxWidth(width).Render(h.ShortHelpView(selectorHelpBindings()))
}

// ModelSelector represents the model selection popup
type ModelSelector struct {
	models   []string
	selected int
	active   bool
	width    int
	height   int
	loading  bool
	error    string
}

// NewModelSelector creates a new model selector
func NewModelSelector() *ModelSelector {
	return &ModelSelector{
		models:   []string{},
		selected: 0,
		active:   false,
		width:    40,
		height:   15,
		loading:  false,
		error:    "",
	}
}

// SetModels updates the available models
func (m *ModelSelector) SetModels(models []string) {
	m.models = models
	m.selected = 0
	m.loading = false
	m.error = ""
}

// SetLoading sets the loading state
func (m *ModelSelector) SetLoading(loading bool) {
	m.loading = loading
}

// SetError sets an error message
func (m *ModelSelector) SetError(err string) {
	m.error = err
	m.loading = false
}

// Show activates the model selector
func (m *ModelSelector) Show() {
	m.active = true
}

// Hide deactivates the model selector
func (m *ModelSelector) Hide() {
	m.active = false
}

// IsActive returns whether the selector is active
func (m *ModelSelector) IsActive() bool {
	return m.active
}

// MoveUp moves selection up
func (m *ModelSelector) MoveUp() {
	if len(m.models) == 0 {
		return
	}
	m.selected--
	if m.selected < 0 {
		m.selected = len(m.models) - 1
	}
}

// MoveDown moves selection down
func (m *ModelSelector) MoveDown() {
	if len(m.models) == 0 {
		return
	}
	m.selected++
	if m.selected >= len(m.models) {
		m.selected = 0
	}
}

// Selected returns the currently selected model
func (m *ModelSelector) Selected() string {
	if m.selected >= 0 && m.selected < len(m.models) {
		return m.models[m.selected]
	}
	return ""
}

// SetSize updates the selector dimensions
func (m *ModelSelector) SetSize(width, height int) {
	m.width = width
	m.height = height
}

// View renders the model selector. A long list scrolls with the cursor.
func (m *ModelSelector) View() string {
	if !m.active {
		return ""
	}
	inner := max(10, m.width-6)
	rows := []string{StrongStyle.Render("Select Model"), ""}
	switch {
	case m.loading:
		rows = append(rows, QuietStyle.Render("Loading models..."))
	case m.error != "":
		rows = append(rows, MarkdownBlock(m.error, inner, ErrorStyle)...)
	case len(m.models) == 0:
		rows = append(rows, MarkdownBlock("No models installed. Run: ollama pull qwen3.5:4b", inner, TextStyle)...)
	default:
		room := min(len(m.models), max(3, m.height-8))
		first := min(max(0, m.selected-room/2), len(m.models)-room)
		for i := first; i < first+room; i++ {
			line := Fit("  "+Clip(m.models[i], inner-2), inner, 1)
			if i == m.selected {
				rows = append(rows, SelectedStyle.Render(line))
			} else {
				rows = append(rows, QuietStyle.Render(line))
			}
		}
	}
	rows = append(rows, "", selectorHint(inner))
	return ModalStyle.Render(Fit(strings.Join(rows, "\n"), inner, len(rows)))
}
