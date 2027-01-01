package ui

import (
	"fmt"
	"strings"
)

// Agent represents a reasoning strategy
type Agent struct {
	ID          string
	Name        string
	Description string
}

// DefaultAgents is the list used until the gateway has sent its own.
func DefaultAgents() []Agent {
	agents := make([]Agent, len(strategySummaries))
	for i, s := range strategySummaries {
		agents[i] = Agent{ID: s.id, Name: defaultNames[s.id], Description: s.summary}
	}
	return agents
}

var defaultNames = map[string]string{
	"standard": "Standard", "cot": "Chain of Thought", "tot": "Tree of Thoughts", "react": "ReAct",
	"recursive": "Recursive LM", "reflection": "Self-Reflection", "consistency": "Self-Consistency",
	"decomposed": "Decomposed Prompting", "least_to_most": "Least-to-Most", "refinement": "Refinement Loop",
	"complex_refinement": "Complex Pipeline", "debate": "Debate", "mcts": "Monte Carlo Tree Search",
	"analogical": "Analogical Reasoning", "socratic": "Socratic Questioning", "meta": "Meta Reasoning", "auto": "Auto",
}

// ShortName fits a strategy's name into narrow columns (16 characters at most).
func ShortName(id, name string) string {
	switch id {
	case "decomposed":
		return "Decomposed"
	case "mcts":
		return "MCTS"
	case "analogical":
		return "Analogical"
	case "socratic":
		return "Socratic"
	}
	return name
}

// SidebarItem represents an item in the sidebar
type SidebarItem struct {
	Label       string
	Value       string
	IsAgent     bool
	IsSeparator bool
}

// Sidebar represents the left panel with agent selection
type Sidebar struct {
	items    []SidebarItem
	selected int
	current  string
	width    int
	height   int
	focused  bool
}

// AgentItem is a minimal struct used to populate the sidebar dynamically,
// avoiding circular imports with the app package.
type AgentItem struct {
	ID   string
	Name string
}

// buildSidebarItems constructs the full item list from an agent slice.
func buildSidebarItems(agents []AgentItem) []SidebarItem {
	items := []SidebarItem{}
	for _, a := range agents {
		items = append(items, SidebarItem{Label: ShortName(a.ID, a.Name), Value: a.ID, IsAgent: true})
	}
	return append(items,
		SidebarItem{IsSeparator: true},
		SidebarItem{Label: "Arena Mode", Value: "arena"},
		SidebarItem{Label: "Head-to-Head", Value: "duel"},
		SidebarItem{Label: "Debugger", Value: "debug"},
		SidebarItem{Label: "Benchmarks", Value: "benchmark"},
		SidebarItem{Label: "Sessions", Value: "sessions"},
		SidebarItem{Label: "Agent Guide", Value: "agent_info"},
		SidebarItem{Label: "Select Model", Value: "model"},
	)
}

// NewSidebar creates a sidebar with the built-in strategy list.
func NewSidebar() *Sidebar {
	agents := []AgentItem{}
	for _, a := range DefaultAgents() {
		agents = append(agents, AgentItem{ID: a.ID, Name: a.Name})
	}
	return NewSidebarFromAgents(agents)
}

// NewSidebarFromAgents creates a sidebar from a dynamic agent list fetched from the server.
func NewSidebarFromAgents(agents []AgentItem) *Sidebar {
	return &Sidebar{items: buildSidebarItems(agents), width: SidebarWidth + 2, height: 20, focused: true}
}

// SetAgents replaces the strategy list, keeping the cursor on the same item.
func (s *Sidebar) SetAgents(agents []AgentItem) {
	value := s.Selected()
	s.items = buildSidebarItems(agents)
	s.selected = 0
	s.Select(value)
}

// Select moves the cursor to the item with the given value, if there is one.
func (s *Sidebar) Select(value string) {
	for i, item := range s.items {
		if item.Value == value && !item.IsSeparator {
			s.selected = i
			return
		}
	}
}

// SetCurrent marks the strategy that answers the next question.
func (s *Sidebar) SetCurrent(id string) { s.current = id }

// SetWidth updates the total width, including the border.
func (s *Sidebar) SetWidth(width int) { s.width = width }

// SetHeight updates the sidebar height
func (s *Sidebar) SetHeight(height int) { s.height = height }

// SetFocused updates the focus state
func (s *Sidebar) SetFocused(focused bool) { s.focused = focused }

// IsFocused returns whether the sidebar is focused
func (s *Sidebar) IsFocused() bool { return s.focused }

// MoveUp moves selection up
func (s *Sidebar) MoveUp() { s.move(-1) }

// MoveDown moves selection down
func (s *Sidebar) MoveDown() { s.move(1) }

func (s *Sidebar) move(step int) {
	for {
		s.selected = (s.selected + step + len(s.items)) % len(s.items)
		if !s.items[s.selected].IsSeparator {
			return
		}
	}
}

// Selected returns the currently selected item value
func (s *Sidebar) Selected() string { return s.SelectedItem().Value }

// SelectedItem returns the currently selected item
func (s *Sidebar) SelectedItem() SidebarItem {
	if s.selected >= 0 && s.selected < len(s.items) {
		return s.items[s.selected]
	}
	return SidebarItem{}
}

// View renders the strategies above the screens. On a short terminal the strategy list
// scrolls with the cursor, so the screens below it stay reachable and visible.
func (s *Sidebar) View() string {
	inner := s.width - 2
	if inner < 4 || s.height < 1 {
		return ""
	}
	split := len(s.items)
	for i, item := range s.items {
		if item.IsSeparator {
			split = i
			break
		}
	}
	strategies, screens := s.items[:split], s.items[min(split+1, len(s.items)):]

	room := min(len(strategies), max(3, s.height-len(screens)-3))
	first := 0
	if s.selected < split {
		first = min(max(0, s.selected-room/2), len(strategies)-room)
	}
	count := fmt.Sprint(len(strategies) - 1) // the direct answer is in the list but is no strategy
	if hidden := len(strategies) - room; hidden > 0 {
		count = fmt.Sprintf("+%d more", hidden)
	}
	lines := []string{Spread(FaintStyle.Render(" Strategies"), FaintStyle.Render(count), inner)}
	for i := first; i < first+room; i++ {
		lines = append(lines, s.row(i, inner))
	}
	lines = append(lines, "", FaintStyle.Render(" Screens"))
	for i := range screens {
		lines = append(lines, s.row(split+1+i, inner))
	}

	edge := LineStyle.Render("│")
	rows := strings.Split(Fit(strings.Join(lines, "\n"), inner, s.height), "\n")
	for i := range rows {
		rows[i] += " " + edge
	}
	return strings.Join(rows, "\n")
}

func (s *Sidebar) row(i, width int) string {
	item := s.items[i]
	marker := " "
	if item.IsAgent && item.Value == s.current {
		marker = "●"
	}
	text := Fit(" "+marker+" "+Clip(item.Label, width-3), width, 1)
	switch {
	case i == s.selected && s.focused:
		return SelectedStyle.Render(text)
	case marker != " ":
		return AccentStyle.Render(text)
	}
	return QuietStyle.Render(text)
}
