package viz

import (
	"fmt"
	"strings"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

type debateRound struct {
	round      int
	pro        string
	con        string
	proScore   float64
	conScore   float64
	commentary string
}

// DebateViz renders debate_round events as two columns, one per side.
type DebateViz struct {
	rounds        []debateRound
	index         map[int]int // round number -> index in rounds
	synthesis     string
	width, height int
}

func NewDebateViz(width, height int) Visualizer {
	return &DebateViz{width: width, height: height}
}

func (v *DebateViz) Reset() {
	*v = DebateViz{width: v.width, height: v.height}
}

func (v *DebateViz) SetSize(width, height int) {
	v.width, v.height = width, height
}

func firstString(data map[string]interface{}, keys ...string) string {
	for _, k := range keys {
		if s := getString(data, k); s != "" {
			return s
		}
	}
	return ""
}

func (v *DebateViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "debate_round":
		// The server emits round_num/pro_argument/con_argument/judge_score_*;
		// older fixtures use round/advocate_content/critic_content/advocate_score.
		round := debateRound{
			round:      max(getInt(event.Data, "round_num"), getInt(event.Data, "round")),
			pro:        firstString(event.Data, "pro_argument", "advocate_content", "advocate"),
			con:        firstString(event.Data, "con_argument", "critic_content", "critic"),
			proScore:   max(getFloat(event.Data, "judge_score_pro"), getFloat(event.Data, "advocate_score")),
			conScore:   max(getFloat(event.Data, "judge_score_con"), getFloat(event.Data, "critic_score")),
			commentary: getString(event.Data, "judge_commentary"),
		}
		if i, ok := v.index[round.round]; ok {
			v.rounds[i] = round
			return
		}
		if v.index == nil {
			v.index = make(map[int]int)
		}
		v.index[round.round] = len(v.rounds)
		v.rounds = append(v.rounds, round)

	case "final":
		v.synthesis = firstString(event.Data, "content", "synthesis")
	}
}

func (v *DebateViz) View() string {
	if len(v.rounds) == 0 {
		return waiting("debate rounds")
	}
	col := max(1, (v.width-3)/2)
	var lines []string
	for i, r := range v.rounds {
		last := i == len(v.rounds)-1 && v.synthesis == ""
		side := func(name, text string, score float64, won bool) []string {
			style := ui.SteelStyle
			if won || score == 0 && last {
				style = ui.AccentStyle
			}
			mark := ""
			if score > 0 {
				mark = fmt.Sprintf("%.2f", score)
			}
			body := ui.MarkdownBlock(text, col, ui.QuietStyle)
			if last {
				body = ui.Tail(body, max(4, v.height-6*i-6))
			} else {
				body = body[:min(len(body), 2)]
			}
			return append([]string{ui.Spread(style.Render(name), ui.TextStyle.Render(mark), col)}, body...)
		}
		lines = append(lines, ui.FaintStyle.Render(fmt.Sprintf("Round %d", r.round)))
		lines = append(lines, columns(
			side("Advocate", r.pro, r.proScore, r.proScore > r.conScore),
			side("Critic", r.con, r.conScore, r.conScore > r.proScore), v.width)...)
		if r.commentary != "" {
			lines = append(lines, ui.SteelStyle.Render("Judge ")+ui.Clip(ui.QuietStyle.Render(headline(r.commentary)), v.width-6))
		}
		lines = append(lines, "")
	}
	if v.synthesis != "" {
		lines = append(lines, section("Synthesis", "", "",
			ui.MarkdownBlock(conclusion(v.synthesis), max(1, v.width-2), ui.TextStyle), v.width, true))
	}
	return strings.TrimRight(strings.Join(lines, "\n"), "\n")
}
