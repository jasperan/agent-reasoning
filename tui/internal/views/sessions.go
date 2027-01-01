package views

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"time"

	"agent-reasoning-tui/internal/app"
	"agent-reasoning-tui/internal/session"
	"agent-reasoning-tui/internal/ui"
	"agent-reasoning-tui/internal/viz"

	"charm.land/bubbles/v2/key"
	tea "charm.land/bubbletea/v2"
)

// sessionsLoadedMsg carries sessions from the async load.
type sessionsLoadedMsg struct{ sessions []session.Session }

// sessionsErrorMsg carries a load error.
type sessionsErrorMsg struct{ err error }

// sessionsDeletedMsg signals a successful delete.
type sessionsDeletedMsg struct{ id string }

// sessionsExportedMsg signals a successful markdown export.
type sessionsExportedMsg struct{ path string }

// SessionsView lets users browse, filter, and act on past sessions.
type SessionsView struct {
	ctx      *app.Context
	sessions []session.Session
	filtered []session.Session
	selected int

	filterText  string
	filterType  session.SessionType // "" means all
	filterFocus bool                // true = typing in filter box

	// Detail / confirmation overlay
	detailActive  bool
	detailContent string
	detailScroll  int
	confirmDelete bool
	statusMsg     string
	statusExpiry  time.Time

	width  int
	height int
}

// NewSessionsView creates a SessionsView.
func NewSessionsView(ctx *app.Context) *SessionsView {
	return &SessionsView{ctx: ctx}
}

func (v *SessionsView) ID() app.ViewID { return app.ViewSessions }

func (v *SessionsView) Init() tea.Cmd {
	return v.loadSessions()
}

func (v *SessionsView) SetSize(width, height int) {
	v.width = width
	v.height = height
}

// --- Update ---

func (v *SessionsView) Update(msg tea.Msg) (app.View, tea.Cmd) {
	switch msg := msg.(type) {
	case sessionsLoadedMsg:
		v.sessions = msg.sessions
		v.applyFilter()

	case sessionsErrorMsg:
		v.setStatus("Error loading sessions: " + msg.err.Error())

	case sessionsDeletedMsg:
		// Remove from local slices.
		v.sessions = removeByID(v.sessions, msg.id)
		v.applyFilter()
		if v.selected >= len(v.filtered) {
			v.selected = len(v.filtered) - 1
		}
		if v.selected < 0 {
			v.selected = 0
		}
		v.setStatus("Session deleted.")

	case sessionsExportedMsg:
		v.setStatus("Exported to " + msg.path)

	case tea.KeyPressMsg:
		return v.handleKey(msg)
	}

	return v, nil
}

func (v *SessionsView) handleKey(msg tea.KeyPressMsg) (app.View, tea.Cmd) {
	// Detail overlay: the arrows scroll, any other key closes it.
	if v.detailActive {
		switch msg.String() {
		case "down", "j":
			v.detailScroll++
		case "up", "k":
			v.detailScroll = max(0, v.detailScroll-1)
		case "pgdown", "space":
			v.detailScroll += v.height / 2
		case "pgup":
			v.detailScroll = max(0, v.detailScroll-v.height/2)
		default:
			v.detailActive = false
		}
		return v, nil
	}

	// Delete confirmation overlay.
	if v.confirmDelete {
		switch msg.String() {
		case "y", "Y", "enter":
			if len(v.filtered) > 0 {
				id := v.filtered[v.selected].ID
				store := v.ctx.SessionStore
				return v, func() tea.Msg {
					if err := store.Delete(id); err != nil {
						return sessionsErrorMsg{err: err}
					}
					return sessionsDeletedMsg{id: id}
				}
			}
		}
		v.confirmDelete = false
		return v, nil
	}

	// Filter text box active.
	if v.filterFocus {
		switch msg.String() {
		case "esc", "enter":
			v.filterFocus = false
		case "backspace":
			if len(v.filterText) > 0 {
				v.filterText = v.filterText[:len(v.filterText)-1]
				v.applyFilter()
				v.selected = 0
			}
		default:
			if len(msg.String()) == 1 {
				v.filterText += msg.String()
				v.applyFilter()
				v.selected = 0
			}
		}
		return v, nil
	}

	switch {
	case msg.String() == "esc":
		return v, toChat

	case msg.String() == "j" || msg.String() == "down":
		if v.selected < len(v.filtered)-1 {
			v.selected++
		}

	case msg.String() == "k" || msg.String() == "up":
		if v.selected > 0 {
			v.selected--
		}

	case key.Matches(msg, key.NewBinding(key.WithKeys("/"))):
		v.filterFocus = true

	case msg.String() == "1":
		v.filterType = ""
		v.applyFilter()
		v.selected = 0

	case msg.String() == "2":
		v.filterType = session.TypeChat
		v.applyFilter()
		v.selected = 0

	case msg.String() == "3":
		v.filterType = session.TypeArena
		v.applyFilter()
		v.selected = 0

	case msg.String() == "4":
		v.filterType = session.TypeDuel
		v.applyFilter()
		v.selected = 0

	case msg.String() == "enter":
		if len(v.filtered) > 0 {
			s := v.filtered[v.selected]
			v.detailContent = v.ctx.SessionStore.ExportMarkdown(s)
			v.detailActive = true
			v.detailScroll = 0
		}

	case msg.String() == "r":
		// Re-run: switch to chat with query pre-filled.
		if len(v.filtered) > 0 {
			s := v.filtered[v.selected]
			// The chat view picks both up when it opens.
			if s.Type == session.TypeChat {
				v.ctx.CurrentAgent = s.Strategy
			}
			v.ctx.PendingQuery = s.Query
			return v, toChat
		}

	case msg.String() == "d":
		if len(v.filtered) > 0 {
			v.confirmDelete = true
		}

	case msg.String() == "x":
		if len(v.filtered) > 0 {
			s := v.filtered[v.selected]
			store := v.ctx.SessionStore
			projectDir := v.ctx.ProjectDir
			return v, func() tea.Msg {
				md := store.ExportMarkdown(s)
				dir := filepath.Join(projectDir, "data", "exports")
				os.MkdirAll(dir, 0755)
				path := filepath.Join(dir, s.ID+".md")
				if err := os.WriteFile(path, []byte(md), 0644); err != nil {
					return sessionsErrorMsg{err: err}
				}
				return sessionsExportedMsg{path: path}
			}
		}
	}

	return v, nil
}

// --- View ---

func (v *SessionsView) View() string {
	inner := v.width - 2
	title := ui.StrongStyle.Render("Sessions")
	if v.detailActive {
		rows := ui.FrameBodyHeight(v.height) - 1
		lines := ui.MarkdownBlock(v.detailContent, max(1, v.width-4), ui.TextStyle)
		v.detailScroll = min(v.detailScroll, max(0, len(lines)-rows))
		end := min(len(lines), v.detailScroll+rows)
		return ui.Frame(v.width, v.height, title, ui.FaintStyle.Render(fmt.Sprintf("line %d of %d", end, len(lines))),
			"\n"+indent(strings.Join(lines[v.detailScroll:end], "\n"), 2),
			ui.Hints(inner, "↑/↓", "scroll", "any other key", "close"))
	}

	body := v.renderFilter() + "\n" + ui.Rule(v.width) + "\n"
	height := ui.FrameBodyHeight(v.height) - 2
	if v.width >= 110 && len(v.filtered) > 0 {
		listW := v.width * 3 / 5
		body += split(v.renderList(listW, height), v.renderPreview(v.width-listW-4, height), listW, v.width, height)
	} else {
		body += v.renderList(v.width, height)
	}

	footer := ui.Hints(inner, "enter", "read", "r", "ask again", "x", "export", "d", "delete", "/", "filter", "esc", "back")
	if time.Now().Before(v.statusExpiry) {
		footer = ui.AccentStyle.Render(v.statusMsg)
	}
	screen := ui.Frame(v.width, v.height, title, ui.FaintStyle.Render(fmt.Sprintf("%d of %d", len(v.filtered), len(v.sessions))), body, footer)
	if v.confirmDelete && v.selected < len(v.filtered) {
		question := ui.StrongStyle.Render("Delete this session?") + "\n" +
			ui.QuietStyle.Render(ui.Clip(v.filtered[v.selected].Query, 46)) + "\n\n" +
			ui.Hints(46, "y", "delete", "any other key", "keep it")
		screen = centred(ui.ModalStyle.Render(ui.Fit(question, 46, 4)), screen)
	}
	return screen
}

func (v *SessionsView) renderFilter() string {
	types := []struct {
		label string
		t     session.SessionType
	}{{"All", ""}, {"Chat", session.TypeChat}, {"Arena", session.TypeArena}, {"Duel", session.TypeDuel}}
	var tabs string
	for i, t := range types {
		style := ui.QuietStyle
		if v.filterType == t.t {
			style = ui.AccentStyle
		}
		tabs += ui.FaintStyle.Render(fmt.Sprintf(" %d ", i+1)) + style.Render(t.label) + " "
	}
	filter := ui.FaintStyle.Render("/ to filter by question")
	if v.filterFocus {
		filter = ui.AccentStyle.Render("/ ") + ui.TextStyle.Render(v.filterText) + ui.AccentStyle.Render("▌")
	} else if v.filterText != "" {
		filter = ui.QuietStyle.Render("/ " + v.filterText)
	}
	return ui.Spread(tabs, filter+" ", v.width)
}

func (v *SessionsView) renderList(width, height int) string {
	if len(v.filtered) == 0 {
		message := "No saved questions yet. Every chat you finish is kept here."
		if len(v.sessions) > 0 {
			message = "No session matches this filter."
		}
		return "\n  " + ui.FaintStyle.Render(message)
	}
	start := max(0, v.selected-height+1)
	var lines []string
	for i := start; i < min(len(v.filtered), start+height); i++ {
		s := v.filtered[i]
		line := fmt.Sprintf(" %s  %-16s  %s", s.Timestamp.Format("Jan 02 15:04"),
			ui.Clip(ui.ShortName(s.Strategy, agentName(v.ctx, s.Strategy)), 16), strings.ReplaceAll(s.Query, "\n", " "))
		line = ui.Fit(line, width, 1)
		if i == v.selected {
			lines = append(lines, ui.SelectedStyle.Render(line))
		} else {
			lines = append(lines, ui.QuietStyle.Render(line))
		}
	}
	return strings.Join(lines, "\n")
}

func (v *SessionsView) renderPreview(width, height int) string {
	s := v.filtered[v.selected]
	lines := ui.Markdown(s.Query, width, ui.StrongStyle)
	lines = append(lines, "", ui.Clip(ui.Stats(s.Model, "", fmt.Sprintf("%.1fs", s.Metrics.TotalMS/1000), "total",
		fmt.Sprint(s.Metrics.TokenCount), "tokens"), width), "")
	for i, r := range s.ArenaResults {
		lines = append(lines, ui.Spread(ui.QuietStyle.Render(fmt.Sprintf("%2d %-16s ", i+1, ui.ShortName(r.AgentID, r.AgentName)))+
			ui.TextStyle.Render(ui.Clip(r.Response, width-28)), ui.FaintStyle.Render(fmt.Sprintf("%.1fs", r.Duration)), width))
	}
	if len(s.ArenaResults) == 0 {
		lines = append(lines, ui.FaintStyle.Render("Answer"))
		lines = append(lines, ui.MarkdownBlock(viz.Conclusion(s.Response), width, ui.TextStyle)...)
	}
	lines = append(lines, "", ui.Hints(width, "enter", "read the whole run"))
	return ui.Fit(strings.Join(lines, "\n"), width, height)
}

// --- Helpers ---

func (v *SessionsView) loadSessions() tea.Cmd {
	store := v.ctx.SessionStore
	if store == nil {
		return nil
	}
	return func() tea.Msg {
		sessions, err := store.List()
		if err != nil {
			return sessionsErrorMsg{err: err}
		}
		return sessionsLoadedMsg{sessions: sessions}
	}
}

func (v *SessionsView) applyFilter() {
	v.filtered = nil
	for _, s := range v.sessions {
		if v.filterType != "" && s.Type != v.filterType {
			continue
		}
		if v.filterText != "" && !strings.Contains(strings.ToLower(s.Query), strings.ToLower(v.filterText)) {
			continue
		}
		v.filtered = append(v.filtered, s)
	}
}

func (v *SessionsView) setStatus(msg string) {
	v.statusMsg = msg
	v.statusExpiry = time.Now().Add(3 * time.Second)
}

func removeByID(sessions []session.Session, id string) []session.Session {
	out := sessions[:0]
	for _, s := range sessions {
		if s.ID != id {
			out = append(out, s)
		}
	}
	return out
}
