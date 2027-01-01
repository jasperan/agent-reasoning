package ui

import (
	"fmt"
	"strings"

	"charm.land/lipgloss/v2"
)

// strategySummaries says what each strategy does, in the order the gateway lists them.
var strategySummaries = []struct{ id, summary string }{
	{"standard", "answer directly"},
	{"cot", "work step by step"},
	{"tot", "branch, score, prune"},
	{"react", "think, use a tool, repeat"},
	{"recursive", "write code, then run it"},
	{"reflection", "draft, critique, improve"},
	{"consistency", "sample five times, then vote"},
	{"decomposed", "split into sub-tasks"},
	{"least_to_most", "easy questions first"},
	{"refinement", "rewrite until it scores well"},
	{"complex_refinement", "five editing passes"},
	{"debate", "argue both sides, then judge"},
	{"mcts", "simulate many paths"},
	{"analogical", "borrow from a similar problem"},
	{"socratic", "ask itself questions"},
	{"meta", "pick a strategy for you"},
	{"auto", "vote only when unsure"},
}

// Summary says in a few words what a strategy does.
func Summary(id string) string {
	for _, s := range strategySummaries {
		if s.id == id {
			return s.summary
		}
	}
	return ""
}

// RenderSplash draws the opening screen: one model, and the names that change how it thinks.
func RenderSplash(width, height int, model, strategy string) string {
	if width < 40 || height < 8 {
		return Fit(StrongStyle.Render("Agent Reasoning"), max(0, width), max(0, height))
	}

	intro := MarkdownBlock("Add a reasoning strategy to any Ollama model by changing its name.", width, StrongStyle)
	rows := min(len(strategySummaries), height-len(intro)-3)
	selected := 0
	for i, s := range strategySummaries {
		if s.id == strategy {
			selected = i
		}
	}
	first := min(max(0, selected-rows/2), len(strategySummaries)-rows)

	lines := append(intro, "")
	lead := strings.Repeat(" ", lipgloss.Width(model)+1)
	beside := width >= 70 // otherwise the model's name goes above its branches
	if !beside {
		lines = append(lines, StrongStyle.Render(model))
		lead = " "
	}
	for i := range rows {
		entry := strategySummaries[first+i]
		if hidden := len(strategySummaries) - first - rows; i == rows-1 && hidden > 0 {
			lines = append(lines, lead+LineStyle.Render(" └─ ")+FaintStyle.Render(fmt.Sprintf("%d more in the list", hidden+1)))
			break
		}
		stem, joint := lead, " ├─ "
		switch {
		case i == 0 && beside:
			stem, joint = model+" ", "─┬─ "
		case i == rows-1:
			joint = " └─ "
		}
		nameStyle, summaryStyle := QuietStyle, FaintStyle
		if entry.id == strategy {
			nameStyle, summaryStyle = AccentStyle, TextStyle
		}
		lines = append(lines, Clip(StrongStyle.Render(stem)+LineStyle.Render(joint)+
			nameStyle.Render(fmt.Sprintf("%-20s", "+"+entry.id))+summaryStyle.Render(entry.summary), width))
	}
	top := (height - len(lines)) / 3
	return Fit(strings.Repeat("\n", top)+strings.Join(lines, "\n"), width, height)
}
