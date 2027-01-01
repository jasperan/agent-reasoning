package ui

import (
	"regexp"
	"strings"

	"charm.land/lipgloss/v2"
	"github.com/charmbracelet/x/ansi"
)

// Clip shortens s to width columns, ending in an ellipsis when text was cut.
func Clip(s string, width int) string {
	if width <= 0 {
		return ""
	}
	return ansi.Truncate(s, width, "…")
}

// Fit returns s as exactly height lines of exactly width columns, so blocks can be
// placed side by side without shifting each other. Extra lines are dropped from the end.
func Fit(s string, width, height int) string {
	if width <= 0 || height <= 0 {
		return ""
	}
	lines := strings.Split(s, "\n")
	if len(lines) > height {
		lines = lines[:height]
	}
	out := make([]string, height)
	for i := range out {
		line := ""
		if i < len(lines) {
			line = Clip(lines[i], width)
		}
		out[i] = line + strings.Repeat(" ", max(0, width-lipgloss.Width(line)))
	}
	return strings.Join(out, "\n")
}

// Spread puts left and right at the two ends of a line of width columns. The right
// part is dropped when both do not fit.
func Spread(left, right string, width int) string {
	gap := width - lipgloss.Width(left) - lipgloss.Width(right)
	if right == "" || gap < 1 {
		return Clip(left, width)
	}
	return left + strings.Repeat(" ", gap) + right
}

// Rule draws a hairline of width columns.
func Rule(width int) string {
	return LineStyle.Render(strings.Repeat("─", max(0, width)))
}

// Hints renders key/description pairs, dropping the last ones that do not fit.
func Hints(width int, pairs ...string) string {
	var out string
	for i := 0; i+1 < len(pairs); i += 2 {
		hint := QuietStyle.Render(pairs[i]) + " " + FaintStyle.Render(pairs[i+1])
		if out != "" {
			hint = out + FaintStyle.Render("   ") + hint
		}
		if lipgloss.Width(hint) > width {
			break
		}
		out = hint
	}
	return out
}

// Frame lays out a full screen: a title line, a body of fixed height and a footer.
// Every row is exactly width columns, so nothing can push the footer off the screen.
func Frame(width, height int, title, right, body, footer string) string {
	if width <= 2 || height <= 4 {
		return ""
	}
	inner := width - 2
	return strings.Join([]string{
		" " + Fit(Spread(title, right, inner), inner, 1) + " ",
		Rule(width),
		Fit(body, width, height-4),
		Rule(width),
		" " + Fit(footer, inner, 1) + " ",
	}, "\n")
}

// FrameBodyHeight is the number of body rows Frame leaves for a screen height.
func FrameBodyHeight(height int) int { return max(1, height-4) }

var (
	mathCommands = strings.NewReplacer(
		"\\times", "×", "\\cdot", "·", "\\div", "÷", "\\approx", "≈", "\\neq", "≠",
		"\\rightarrow", "→", "\\Rightarrow", "→", "\\implies", "→", "\\left", "", "\\right", "",
		"\\leq", "≤", "\\le", "≤", "\\geq", "≥", "\\ge", "≥", "\\to", "→", "\\quad", "  ", "\\,", " ", "\\;", " ",
		"\\( ", "", " \\)", "", "\\(", "", "\\)", "", "\\[", "", "\\]", "", "\\%", "%", "\\\\", "",
	)
	mathFraction = regexp.MustCompile(`\\d?frac\{([^{}]*)\}\{([^{}]*)\}`)
	mathWrapper  = regexp.MustCompile(`\\(?:text|textbf|mathbf|mathrm|boxed)\{([^{}]*)\}`)
	// As in Pandoc, a dollar sign opens math only when no space follows it, so "$1.10" stays money.
	inlineMath = regexp.MustCompile(`\$([^\s$](?:[^$\n]*[^\s$])?)\$(\D|$)`)
	heading    = regexp.MustCompile(`^\s*#{1,6}\s+`)
	bullet     = regexp.MustCompile(`^(\s*)[*+-]\s+`)
	numbered   = regexp.MustCompile(`^\s*\d+[.)]\s+`)
	italic     = regexp.MustCompile(`(^|[\s(])\*([^*\s](?:[^*]*[^*\s])?)\*([\s).,:;!?]|$)`)
	divider    = regexp.MustCompile(`^\s*([-*_=])(?:\s*[-*_=]){2,}\s*$`)
)

// PlainMath turns the small amount of LaTeX that models write into readable text.
func PlainMath(s string) string {
	if !strings.ContainsAny(s, "\\$") {
		return s
	}
	// Set "\$" aside: it is a dollar sign, not the start or end of math.
	s = strings.NewReplacer("$$", "", "\\$", "\x00").Replace(s)
	for range 2 { // \boxed{\text{...}} nests once
		s = mathFraction.ReplaceAllString(s, "$1/$2")
		s = mathWrapper.ReplaceAllString(s, "$1")
	}
	s = inlineMath.ReplaceAllString(s, "$1$2")
	return strings.ReplaceAll(mathCommands.Replace(s), "\x00", "$")
}

// Markdown wraps one line of model output to width columns and shows its inline
// emphasis, headings and lists. Styles never span a line break.
func Markdown(line string, width int, base lipgloss.Style) []string {
	if width < 1 {
		width = 1
	}
	line = strings.ReplaceAll(strings.TrimRight(line, " \t\r"), "\t", "    ")
	if divider.MatchString(line) {
		return []string{Rule(width)}
	}
	if display := strings.TrimSpace(line); strings.HasPrefix(display, "$$") || strings.HasPrefix(display, "\\[") {
		line = strings.TrimSpace(PlainMath(display))
	} else {
		line = PlainMath(line)
	}
	line = italic.ReplaceAllString(line, "$1$2$3")
	style := base
	if m := heading.FindString(line); m != "" {
		line, style = line[len(m):], base.Bold(true)
	}
	indent := 0
	if m := bullet.FindStringSubmatch(line); m != nil {
		lead := strings.Repeat(" ", min(len(m[1]), 6))
		line = lead + "• " + line[len(m[0]):]
		indent = len(lead) + 2
	} else if m := numbered.FindString(line); m != "" {
		indent = len(m)
	} else {
		indent = len(line) - len(strings.TrimLeft(line, " "))
	}
	if indent > width/2 {
		indent = 0
	}

	type run struct {
		text       string
		bold, code bool
	}
	var out []string
	var row []run
	column, lead := 0, ""
	endRow := func() {
		rendered := lead
		for _, r := range row {
			st := style
			if r.bold {
				st = st.Bold(true)
			}
			if r.code {
				st = st.Foreground(ColorSecondary)
			}
			rendered += st.Render(r.text)
		}
		out = append(out, rendered)
		lead, row, column = strings.Repeat(" ", indent), nil, indent
	}
	add := func(r run) {
		if n := len(row); n > 0 && row[n-1].bold == r.bold && row[n-1].code == r.code {
			row[n-1].text += r.text
		} else {
			row = append(row, r)
		}
		column += ansi.StringWidth(r.text)
	}

	var word []run
	flushWord := func() {
		w := 0
		for _, r := range word {
			w += ansi.StringWidth(r.text)
		}
		if column > indent && column+w > width {
			endRow()
		}
		fits := column+w <= width
		for _, r := range word {
			if fits {
				add(r)
				continue
			}
			for _, c := range r.text { // a word longer than the line
				if column+ansi.StringWidth(string(c)) > width {
					endRow()
				}
				add(run{string(c), r.bold, r.code})
			}
		}
		word = nil
	}
	bold, code := false, false
	runes := []rune(line)
	for i := 0; i < len(runes); i++ {
		switch {
		case runes[i] == '*' && i+1 < len(runes) && runes[i+1] == '*':
			bold = !bold
			i++
		case runes[i] == '`':
			code = !code
		case runes[i] == ' ':
			flushWord()
			if column < width {
				add(run{" ", bold, code})
			}
		default:
			if n := len(word); n > 0 && word[n-1].bold == bold && word[n-1].code == code {
				word[n-1].text += string(runes[i])
			} else {
				word = append(word, run{string(runes[i]), bold, code})
			}
		}
	}
	flushWord()
	endRow()
	return out
}

// Plain returns the lines of a reply without markup, for labels that are cut to one row.
func Plain(text string) []string {
	return strings.Split(ansi.Strip(strings.Join(MarkdownBlock(text, 1<<16, lipgloss.NewStyle()), "\n")), "\n")
}

// CodeFence opens and closes a block of code in a reply.
const CodeFence = "```"

func isFence(line string) bool { return strings.HasPrefix(strings.TrimSpace(line), CodeFence) }

func codeLine(line string, width int) []string {
	line = strings.ReplaceAll(strings.TrimRight(line, " \r"), "\t", "    ")
	rows := strings.Split(ansi.Hardwrap(line, max(1, width-2), true), "\n")
	for i, row := range rows {
		rows[i] = "  " + SteelStyle.Render(row)
	}
	return rows
}

// MarkdownBlock renders a whole reply, collapsing runs of blank lines. Code is left as written.
func MarkdownBlock(text string, width int, base lipgloss.Style) []string {
	var out []string
	blank, code := true, false
	for _, line := range strings.Split(strings.TrimSpace(text), "\n") {
		if isFence(line) {
			code = !code
			continue
		}
		if code {
			out, blank = append(out, codeLine(line, width)...), false
			continue
		}
		if strings.TrimSpace(strings.ReplaceAll(line, "$$", "")) == "" {
			if !blank {
				out = append(out, "")
			}
			blank = true
			continue
		}
		blank = false
		out = append(out, Markdown(line, width, base)...)
	}
	for len(out) > 0 && out[len(out)-1] == "" {
		out = out[:len(out)-1]
	}
	return out
}

var feedbackLabel = regexp.MustCompile(`(?is)^\s*(?:[*_]*SCORE[*_]*:\s*[\d.]+[*_]*)?\s*(?:[*_]*FEEDBACK[*_]*:)?\s*`)

// Feedback drops the "SCORE: 0.9 FEEDBACK:" labels from a critique. The score has its own place.
func Feedback(critique string) string { return feedbackLabel.ReplaceAllString(critique, "") }

// Tail returns the last n lines of a rendered block.
func Tail(lines []string, n int) []string {
	if n <= 0 {
		return nil
	}
	if len(lines) > n {
		return lines[len(lines)-n:]
	}
	return lines
}

// LastParagraph is the closing statement of a reply, which is where models put the answer.
func LastParagraph(text string) string {
	paragraphs := strings.Split(strings.TrimSpace(text), "\n\n")
	return strings.TrimSpace(paragraphs[len(paragraphs)-1])
}
