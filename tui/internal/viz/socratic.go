package viz

import (
	"strings"

	"agent-reasoning-tui/internal/client"

	"charm.land/lipgloss/v2"
)

var (
	socraticQStyle = lipgloss.NewStyle().Bold(true).Foreground(lipgloss.Color("#00FFFF"))
	socraticAStyle = lipgloss.NewStyle().Foreground(lipgloss.Color("#CCCCCC"))
	socraticFStyle = lipgloss.NewStyle().Bold(true).Foreground(lipgloss.Color("#00FF00"))
)

type socraticEntry struct {
	question string
	answer   string
	isFinal  bool
}

// SocraticViz renders Socratic dialogue Q&A events.
//
// Socratic updates re-send the full exchange on every chunk, so entries are
// upserted by question number instead of appended.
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
	v.entries = nil
	v.index = nil
	v.hasFinal = false
}

func (v *SocraticViz) SetSize(width, height int) {
	v.width = width
	v.height = height
}

func (v *SocraticViz) Update(event client.StructuredEvent) {
	switch event.EventType {
	case "socratic":
		qnum := getInt(event.Data, "question_num")
		question := getString(event.Data, "question")
		answer := getString(event.Data, "answer")
		isFinalSynth := getBool(event.Data, "is_final_synthesis")

		if i, ok := v.index[qnum]; ok {
			v.entries[i].question = question
			v.entries[i].answer = answer
			v.entries[i].isFinal = isFinalSynth
			return
		}
		if v.index == nil {
			v.index = make(map[int]int)
		}
		v.index[qnum] = len(v.entries)
		v.entries = append(v.entries, socraticEntry{
			question: question,
			answer:   answer,
			isFinal:  isFinalSynth,
		})

	case "final":
		content := getString(event.Data, "content")
		if content != "" {
			if v.hasFinal {
				for i := range v.entries {
					if v.entries[i].question == "Final Synthesis" {
						v.entries[i].answer = content
						return
					}
				}
			}
			v.entries = append(v.entries, socraticEntry{
				question: "Final Synthesis",
				answer:   content,
				isFinal:  true,
			})
			v.hasFinal = true
		}
	}
}

func (v *SocraticViz) View() string {
	if len(v.entries) == 0 {
		return socraticAStyle.Render("Waiting for dialogue...")
	}

	var lines []string
	indent := "  "

	for _, e := range v.entries {
		if e.isFinal {
			lines = append(lines, socraticFStyle.Render("◆ "+e.question))
		} else {
			lines = append(lines, socraticQStyle.Render("? "+e.question))
		}
		if e.answer != "" {
			// Indent answer lines
			answerLines := strings.Split(wrapText(e.answer, v.width-4), "\n")
			for _, al := range answerLines {
				lines = append(lines, socraticAStyle.Render(indent+al))
			}
		}
		lines = append(lines, "")
	}

	return strings.Join(lines, "\n")
}
