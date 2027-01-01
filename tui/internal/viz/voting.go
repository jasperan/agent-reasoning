package viz

import (
	"fmt"
	"sort"
	"strings"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

type sampleEntry struct {
	id      int
	content string
	answer  string
	done    bool
}

// VotingViz renders Self-Consistency and Auto samples with their answers and the vote.
//
// Sample updates re-send the full reasoning, so events are upserted by sample id.
type VotingViz struct {
	samples       []sampleEntry
	index         map[int]int // sample id -> index in samples
	finalAnswer   string
	width, height int
}

func NewVotingViz(width, height int) Visualizer {
	return &VotingViz{width: width, height: height}
}

func (v *VotingViz) Reset() {
	*v = VotingViz{width: v.width, height: v.height}
}

func (v *VotingViz) SetSize(width, height int) {
	v.width, v.height = width, height
}

func (v *VotingViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "sample":
		id := getInt(event.Data, "id")
		// The wire carries the sample's reasoning in "reasoning"; older
		// fixtures use "content".
		content := getString(event.Data, "reasoning")
		if content == "" {
			content = getString(event.Data, "content")
		}
		answer := getString(event.Data, "answer")
		done := answer != "" || getString(event.Data, "status") == "completed"
		if i, ok := v.index[id]; ok {
			v.samples[i].content = content
			v.samples[i].answer = answer
			v.samples[i].done = done
			return
		}
		if v.index == nil {
			v.index = make(map[int]int)
		}
		v.index[id] = len(v.samples)
		v.samples = append(v.samples, sampleEntry{id: id, content: content, answer: answer, done: done})

	case "final":
		v.finalAnswer = getString(event.Data, "answer")
		if v.finalAnswer == "" {
			v.finalAnswer = getString(event.Data, "content")
		}
	}
}

func plainAnswer(answer string) string { return strings.Join(ui.Plain(answer), " ") }

func (v *VotingViz) View() string {
	if len(v.samples) == 0 {
		return waiting("samples")
	}
	// Ids start at 1 on the wire and at 0 in older fixtures.
	offset := 1 - v.samples[0].id
	preview := 1
	if free := v.height - 9 - 3*len(v.samples); free > 0 {
		preview = min(6, 1+free/max(1, len(v.samples)))
	}

	var parts []string
	for _, s := range v.samples {
		right := ""
		if s.answer != "" {
			right = "→ " + plainAnswer(s.answer)
		}
		body := ui.MarkdownBlock(s.content, max(1, v.width-2), ui.QuietStyle)
		if s.done || v.finalAnswer != "" {
			body = ui.MarkdownBlock(conclusion(s.content), max(1, v.width-2), ui.QuietStyle)
			body = body[:min(len(body), preview)]
		} else {
			body = ui.Tail(body, preview)
		}
		parts = append(parts, section(fmt.Sprintf("Sample %d", s.id+offset), "", right, body, v.width,
			!s.done && v.finalAnswer == ""))
	}
	if v.finalAnswer != "" {
		parts = append(parts, v.tally())
	}
	return strings.Join(parts, "\n\n")
}

// tally counts the samples' answers, most frequent first.
func (v *VotingViz) tally() string {
	votes := map[string]int{}
	total := 0
	for _, s := range v.samples {
		if s.answer != "" {
			votes[plainAnswer(s.answer)]++
			total++
		}
	}
	answers := make([]string, 0, len(votes))
	label := 0
	for a := range votes {
		answers = append(answers, a)
		label = max(label, min(24, len([]rune(a))))
	}
	sort.Slice(answers, func(i, j int) bool {
		if votes[answers[i]] != votes[answers[j]] {
			return votes[answers[i]] > votes[answers[j]]
		}
		return answers[i] < answers[j]
	})

	winner := conclusion(v.finalAnswer)
	if len(answers) > 0 {
		winner = answers[0]
	}
	lines := []string{ui.AccentStyle.Render("Winner") + "  " + ui.StrongStyle.Render(ui.Clip(headline(winner), v.width-10))}
	for i, a := range answers {
		style := ui.SteelStyle
		if i == 0 {
			style = ui.AccentStyle
		}
		lines = append(lines, ui.TextStyle.Render(ui.Fit(a, label, 1))+"  "+
			ui.Meter(float64(votes[a])/float64(total), min(30, max(5, v.width-label-12)), style)+
			ui.QuietStyle.Render(fmt.Sprintf("  %d of %d", votes[a], total)))
	}
	return strings.Join(lines, "\n")
}
