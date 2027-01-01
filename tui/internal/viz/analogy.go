package viz

import (
	"strings"

	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
)

// AnalogyViz renders analogical reasoning as the phases it goes through.
type AnalogyViz struct {
	structure     string // abstract_structure (phase 1: identify)
	source        string // source_domain (phase 2: generate)
	mapping       string // mapping (phase 3: transfer)
	solution      string // solution_transfer (phase 3: transfer)
	done          bool
	width, height int
}

func NewAnalogyViz(width, height int) Visualizer {
	return &AnalogyViz{width: width, height: height}
}

func (v *AnalogyViz) Reset() {
	*v = AnalogyViz{width: v.width, height: v.height}
}

func (v *AnalogyViz) SetSize(width, height int) {
	v.width, v.height = width, height
}

func (v *AnalogyViz) Update(event client.StructuredEvent) {
	keep := func(field *string, key string) {
		if s := getString(event.Data, key); s != "" {
			*field = s
		}
	}
	switch event.EventType {
	case "analogy":
		keep(&v.structure, "abstract_structure")
		keep(&v.source, "source_domain")
		keep(&v.mapping, "mapping")
		keep(&v.solution, "solution_transfer")
	case "final":
		keep(&v.solution, "content")
		v.done = true
	}
}

func (v *AnalogyViz) View() string {
	if v.structure == "" && v.source == "" && v.mapping == "" && v.solution == "" {
		return waiting("analogies")
	}
	phases := []struct{ label, content string }{
		{"Problem Structure", v.structure},
		{"Analogies", v.source},
		{"Mapping", v.mapping},
		{"Solution Transfer", v.solution},
	}
	latest := 0
	for i, p := range phases {
		if p.content != "" {
			latest = i
		}
	}
	var parts []string
	for i, p := range phases {
		if p.content == "" {
			if i > latest {
				parts = append(parts, ui.FaintStyle.Render(p.label))
			}
			continue
		}
		style := ui.QuietStyle
		if i == latest && v.done {
			style = ui.TextStyle
		}
		body := ui.MarkdownBlock(p.content, max(1, v.width-2), style)
		if i < latest {
			body = body[:min(len(body), 3)]
		}
		parts = append(parts, section(p.label, "", "", body, v.width, i == latest))
	}
	return strings.Join(parts, "\n\n")
}
