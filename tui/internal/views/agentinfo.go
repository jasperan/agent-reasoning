package views

import (
	"fmt"
	"strings"

	"agent-reasoning-tui/internal/app"
	"agent-reasoning-tui/internal/ui"

	"charm.land/bubbles/v2/key"
	tea "charm.land/bubbletea/v2"
)

// AgentInfoView shows reference cards for each agent, one at a time.
type AgentInfoView struct {
	ctx      *app.Context
	selected int
	width    int
	height   int
	keys     KeyMap
}

func NewAgentInfoView(appCtx *app.Context) *AgentInfoView {
	return &AgentInfoView{
		ctx:  appCtx,
		keys: defaultKeyMap(),
	}
}

func (v *AgentInfoView) ID() app.ViewID { return app.ViewAgentInfo }

// Init opens the card of the strategy that is in use.
func (v *AgentInfoView) Init() tea.Cmd {
	v.selected = 0
	for i, a := range v.ctx.Agents {
		if a.ID == v.ctx.CurrentAgent {
			v.selected = i
		}
	}
	return nil
}

func (v *AgentInfoView) SetSize(width, height int) {
	v.width = width
	v.height = height
}

func (v *AgentInfoView) Update(msg tea.Msg) (app.View, tea.Cmd) {
	press, ok := msg.(tea.KeyPressMsg)
	if !ok {
		return v, nil
	}
	agents := v.ctx.Agents
	switch {
	case key.Matches(press, v.keys.Escape):
		return v, toChat
	case key.Matches(press, v.keys.Up):
		v.selected = max(0, v.selected-1)
	case key.Matches(press, v.keys.Down):
		v.selected = max(0, min(len(agents)-1, v.selected+1))
	case key.Matches(press, v.keys.Enter):
		if v.selected < len(agents) {
			// The chat view picks this up when it opens.
			v.ctx.CurrentAgent = agents[v.selected].ID
		}
		return v, toChat
	}
	return v, nil
}

func (v *AgentInfoView) View() string {
	inner := v.width - 2
	title := ui.StrongStyle.Render("Agent Guide")
	agents := v.ctx.Agents
	if len(agents) == 0 {
		return ui.Frame(v.width, v.height, title, "",
			"\n  "+ui.FaintStyle.Render("The gateway has not answered yet, so there are no cards to show."),
			ui.Hints(inner, "esc", "back to chat"))
	}
	selected := min(v.selected, len(agents)-1)
	height := ui.FrameBodyHeight(v.height)

	first := min(max(0, selected-height/2), max(0, len(agents)-height))
	var list []string
	for i := first; i < min(len(agents), first+height); i++ {
		row := ui.Fit(" "+ui.ShortName(agents[i].ID, agents[i].Name), 20, 1)
		if i == selected {
			list = append(list, ui.SelectedStyle.Render(row))
		} else {
			list = append(list, ui.QuietStyle.Render(row))
		}
	}
	width := min(88, v.width-26)
	return ui.Frame(v.width, v.height, title, ui.FaintStyle.Render(fmt.Sprintf("%d of %d", selected+1, len(agents))),
		split(strings.Join(list, "\n"), v.card(agents[selected], width), 20, v.width, height),
		ui.Hints(inner, "↑/↓", "browse", "enter", "use this strategy", "esc", "back to chat"))
}

func (v *AgentInfoView) card(agent app.AgentInfo, width int) string {
	lines := []string{ui.AccentStyle.Render(agent.Name), ui.ModelName(v.ctx.CurrentModel, agent.ID)}
	add := func(heading, text string) {
		if text == "" {
			return
		}
		lines = append(lines, "", ui.FaintStyle.Render(heading))
		lines = append(lines, ui.MarkdownBlock(text, width, ui.TextStyle)...)
	}
	add("How it works", agent.Description)
	add("Best for", agent.BestFor)
	add("Trade-offs", agent.Tradeoffs)
	if len(agent.Parameters) > 0 {
		lines = append(lines, "", ui.FaintStyle.Render("Parameters"))
		for _, name := range sortedKeys(agent.Parameters) {
			p := agent.Parameters[name]
			lines = append(lines, ui.Clip(ui.TextStyle.Render(fmt.Sprintf("%-18s %-5.4g", name, p.Default))+
				ui.QuietStyle.Render(" "+p.Description), width))
		}
	}
	if agent.Reference != "N/A" {
		add("Paper", agent.Reference)
	}
	return strings.Join(lines, "\n")
}
