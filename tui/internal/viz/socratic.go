package viz

import (
	"fmt"
	"strings"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

type socraticEntry struct {
	question string
	answer   string
	isFinal  bool
}

// SocraticViz renders the questions the model asks itself and its answers.
//
// Updates re-send the full exchange, so entries are upserted by question number.
type SocraticViz struct {
	entries       []socraticEntry
	index         map[int]int // question number -> index in entries
	hasFinal      bool
	width, height int
}

func NewSocraticViz(width, height int) Visualizer {
	return &SocraticViz{width: width, height: height}
}

func (v *SocraticViz) Reset() {
	*v = SocraticViz{width: v.width, height: v.height}
}

func (v *SocraticViz) SetSize(width, height int) {
	v.width, v.height = width, height
}

func (v *SocraticViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "socratic":
		qnum := getInt(event.Data, "question_num")
		entry := socraticEntry{
			question: getString(event.Data, "question"),
			answer:   getString(event.Data, "answer"),
			isFinal:  getBool(event.Data, "is_final_synthesis"),
		}
		if entry.isFinal {
			v.hasFinal = true
		}
		if i, ok := v.index[qnum]; ok {
			v.entries[i] = entry
			return
		}
		if v.index == nil {
			v.index = make(map[int]int)
		}
		v.index[qnum] = len(v.entries)
		v.entries = append(v.entries, entry)

	case "final":
		content := getString(event.Data, "content")
		if content == "" {
			return
		}
		if v.hasFinal {
			for i := range v.entries {
				if v.entries[i].isFinal {
					v.entries[i].answer = content
					return
				}
			}
		}
		v.entries = append(v.entries, socraticEntry{question: "Final Synthesis", answer: content, isFinal: true})
		v.hasFinal = true
	}
}

func (v *SocraticViz) View() string {
	if len(v.entries) == 0 {
		return waiting("questions")
	}
	var parts []string
	for i, e := range v.entries {
		last := i == len(v.entries)-1
		if e.isFinal {
			body := ui.MarkdownBlock(e.answer, max(1, v.width-2), ui.TextStyle)
			parts = append(parts, section("Synthesis", "", "", body, v.width, true))
			continue
		}
		label := fmt.Sprintf("Question %d", i+1)
		question := ui.MarkdownBlock(e.question, max(1, v.width-2), ui.StrongStyle)
		answer := ui.MarkdownBlock(e.answer, max(1, v.width-2), ui.QuietStyle)
		if !last {
			answer = answer[:min(len(answer), 2)]
		}
		parts = append(parts, section(label, "", "", append(question, answer...), v.width, last))
	}
	return strings.Join(parts, "\n\n")
}
