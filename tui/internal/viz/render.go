package viz

import (
	"regexp"
	"strings"

	"agent-reasoning-tui/internal/ui"

	"charm.land/lipgloss/v2"
)

var (
	stepMarker   = regexp.MustCompile(`(?i)^[\s#*_>-]*(?:step\s*\d+|\d+[.)])[\s:.)*_-]*`)
	answerMarker = regexp.MustCompile(`(?i)final answer[*_\s]*:`)
	// The label of an answer that is a single value: "#### 42", "**Answer:** B".
	answerLabel = regexp.MustCompile(`(?i)^(?:#{4}\s*|[*_]*answer[*_\s]*:[*_\s]*)`)
	// A line that only announces the answer, such as "### Conclusion" or "**Final Answer**".
	answerHeading = regexp.MustCompile(`(?i)^[#*_\s]*(?:the\s+)?(?:(?:final\s+)?answer|conclusion|result)[*_:\s]*$`)
	headingLine   = regexp.MustCompile(`^\s*(?:#+ .*|\*\*[^*]+\*\*:?)\s*$`)
	emphasis      = strings.NewReplacer("**", "", "__", "", "`", "")
)

// waiting is the placeholder shown before the first event of a run.
func waiting(what string) string { return ui.FaintStyle.Render("Waiting for " + what + "...") }

// section renders a heading and, under it, a body hung from a rail. The rail is amber
// while the section is being written and fades once it is finished.
func section(label, title, right string, body []string, width int, active bool) string {
	head, rail := ui.SteelStyle, ui.LineStyle
	if active {
		head, rail = ui.AccentStyle, ui.AccentStyle
	}
	left := head.Render(label)
	if title != "" {
		room := width - lipgloss.Width(label) - lipgloss.Width(right) - 4
		left += "  " + ui.StrongStyle.Render(ui.Clip(title, max(1, room)))
	}
	lines := []string{ui.Spread(left, ui.QuietStyle.Render(right), width)}
	for len(body) > 0 && strings.TrimSpace(body[0]) == "" {
		body = body[1:]
	}
	for len(body) > 0 && strings.TrimSpace(body[len(body)-1]) == "" {
		body = body[:len(body)-1]
	}
	for _, line := range body {
		lines = append(lines, rail.Render("│ ")+line)
	}
	return strings.Join(lines, "\n")
}

// answerSection shows how a reply concludes: all of it when short, else its last paragraph.
func answerSection(content string, width int) string {
	return section("Answer", "", "", ui.MarkdownBlock(conclusion(content), max(1, width-2), ui.StrongStyle), width, true)
}

// draftSection shows the end of an answer that is still being written.
func draftSection(draft string, width, rows int) string {
	body := ui.MarkdownBlock(draft, max(1, width-2), ui.TextStyle)
	return section("Answer", "", "", ui.Tail(body, rows), width, true)
}

// isBanner recognises the status lines that strategies put in their text trace, such as
// "\n**Synthesizing final answer...**\n". They arrive whole, unlike the model's words.
func isBanner(text string) bool {
	return strings.HasPrefix(text, "\n") && strings.HasSuffix(text, "\n") && strings.TrimSpace(text) != "" ||
		strings.HasPrefix(text, "### ")
}

// Conclusion is the closing statement of a reply on one line.
func Conclusion(content string) string {
	lines := ui.Plain(ui.LastParagraph(conclusion(content)))
	return strings.Join(strings.Fields(strings.Join(lines, " ")), " ")
}

func conclusion(content string) string {
	content = strings.TrimSpace(content)
	if at := answerMarker.FindAllStringIndex(content, -1); len(at) > 0 {
		if tail := strings.Trim(content[at[len(at)-1][1]:], " *_\n"); tail != "" {
			return tail
		}
	}
	if strings.Count(content, "\n") >= 4 {
		content = ui.LastParagraph(content)
	}
	if first, rest, ok := strings.Cut(content, "\n"); ok && (answerHeading.MatchString(first) || headingLine.MatchString(first)) {
		return strings.TrimSpace(rest)
	}
	return strings.TrimSpace(answerLabel.ReplaceAllString(content, ""))
}

// splitTitle separates a step's own heading ("**Step 2: Solve**") from its text. Text
// before the heading, such as "Here is the breakdown:", is dropped.
func splitTitle(content string) (title, body string) {
	lines := strings.Split(strings.TrimSpace(content), "\n")
	for i, line := range lines {
		marker := stepMarker.FindString(line)
		if marker == "" {
			continue
		}
		title = strings.Trim(ui.PlainMath(emphasis.Replace(line[len(marker):])), " .:#")
		return title, strings.TrimSpace(strings.Join(lines[i+1:], "\n"))
	}
	return "", strings.TrimSpace(content)
}

// headline is the first line of a text with its markdown removed.
func headline(content string) string {
	for _, line := range strings.Split(content, "\n") {
		if line = strings.Trim(emphasis.Replace(line), " #*:-"); line != "" {
			return strings.TrimSpace(strings.Join(ui.Plain(line), ""))
		}
	}
	return ""
}

// columns places two blocks side by side, aligned on a hairline.
func columns(left, right []string, width int) []string {
	col := max(1, (width-3)/2)
	rows := max(len(left), len(right))
	l := strings.Split(ui.Fit(strings.Join(left, "\n"), col, rows), "\n")
	r := strings.Split(ui.Fit(strings.Join(right, "\n"), col, rows), "\n")
	out := make([]string, 0, rows)
	for i := range rows {
		out = append(out, l[i]+ui.LineStyle.Render(" │ ")+r[i])
	}
	return out
}
