package views

import (
	"strings"
	"time"

	"agent-reasoning-tui/internal/app"
	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"

	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
	"github.com/charmbracelet/x/ansi"
)

const mainTitle = "Agent Reasoning TUI"

func toChat() tea.Msg { return app.SwitchViewMsg{Target: app.ViewChat} }

// agentList returns the gateway's strategies, or the built-in list until it has answered.
func agentList(ctx *app.Context) []ui.Agent {
	if len(ctx.Agents) == 0 {
		return ui.DefaultAgents()
	}
	agents := make([]ui.Agent, len(ctx.Agents))
	for i, a := range ctx.Agents {
		agents[i] = ui.Agent{ID: a.ID, Name: a.Name, Description: ui.Summary(a.ID)}
	}
	return agents
}

// agentName is the display name of a strategy.
func agentName(ctx *app.Context, id string) string {
	for _, a := range agentList(ctx) {
		if a.ID == id {
			return a.Name
		}
	}
	return id
}

// maxStreamBatch bounds how many ready chunks are merged into one message.
// bubbletea renders (calls View) synchronously for every message, so merging
// the chunks that are already buffered keeps the UI thread from paying a full
// frame per token when the upstream is fast.
const maxStreamBatch = 64

// readBatch waits for the next item and takes the ones already buffered behind it. An
// empty batch means the stream has ended. The client closes errs before items, so a
// closed errs is ignored until every buffered item has been read.
func readBatch[T any](items <-chan T, errs <-chan error) ([]T, error) {
	for {
		select {
		case item, ok := <-items:
			if !ok {
				select {
				case err := <-errs:
					return nil, err
				default:
					return nil, nil
				}
			}
			batch := []T{item}
			for len(batch) < maxStreamBatch {
				select {
				case next, ok := <-items:
					if !ok {
						return batch, nil
					}
					batch = append(batch, next)
				default:
					return batch, nil
				}
			}
			return batch, nil
		case err, ok := <-errs:
			if err != nil {
				return nil, err
			}
			if !ok {
				errs = nil
			}
		}
	}
}

// headingTime is how soon after the start text is still the strategy's own heading, such
// as "Reasoning:". No model answers that fast, so it does not count as the first token.
const headingTime = 30 * time.Millisecond

// decodeRate measures tokens per second while text arrives. Strategies also make calls
// whose text is never streamed, and that waiting says nothing about the model's speed.
type decodeRate struct {
	last   time.Time
	tokens int
	busy   time.Duration
}

const streamPause = 500 * time.Millisecond

func (r *decodeRate) add(tokens int, now time.Time) float64 {
	if gap := now.Sub(r.last); !r.last.IsZero() && gap < streamPause {
		r.tokens += tokens
		r.busy += gap
	}
	r.last = now
	return float64(r.tokens) / max(r.busy.Seconds(), 0.001)
}

// readText reads the next piece of a reply and the number of chunks it was made of.
// done reports that the reply is complete.
func readText(items <-chan client.GenerateResponse, errs <-chan error) (text string, chunks int, done bool, err error) {
	if items == nil {
		return "", 0, true, nil
	}
	for {
		batch, err := readBatch(items, errs)
		if err != nil || len(batch) == 0 {
			return "", 0, true, err
		}
		var sb strings.Builder
		for _, r := range batch {
			if r.Response != "" {
				sb.WriteString(r.Response)
				chunks++
			}
		}
		if chunks > 0 {
			return sb.String(), chunks, false, nil
		}
	}
}

// newest renders the last rows lines of a reply that is still growing. Only the source
// lines that can be visible are rendered.
func newest(text string, width, rows int, style lipgloss.Style) []string {
	text = strings.TrimRight(text, "\n ")
	from := len(text)
	for range 2*rows + 2 {
		if from = strings.LastIndexByte(text[:max(0, from)], '\n'); from < 0 {
			break
		}
	}
	visible := text[max(0, from):]
	if strings.Count(text[:max(0, from)], ui.CodeFence)%2 == 1 {
		visible = ui.CodeFence + "\n" + visible
	}
	return ui.Tail(ui.MarkdownBlock(visible, width, style), rows)
}

// indent shifts a block right by n columns.
func indent(block string, n int) string {
	pad := strings.Repeat(" ", n)
	return pad + strings.ReplaceAll(block, "\n", "\n"+pad)
}

// split places two blocks side by side on a hairline, filling width by height.
func split(left, right string, leftWidth, width, height int) string {
	l := strings.Split(ui.Fit(left, leftWidth, height), "\n")
	r := strings.Split(ui.Fit(right, width-leftWidth-3, height), "\n")
	for i := range l {
		l[i] += ui.LineStyle.Render(" │ ") + r[i]
	}
	return strings.Join(l, "\n")
}

// centred draws a box over the middle of a screen, which is dimmed behind it.
func centred(box, screen string) string {
	rows := strings.Split(ansi.Strip(screen), "\n")
	for i := range rows {
		rows[i] = ui.LineStyle.Render(rows[i])
	}
	screen = strings.Join(rows, "\n")
	x := (lipgloss.Width(screen) - lipgloss.Width(box)) / 2
	y := (lipgloss.Height(screen) - lipgloss.Height(box)) / 2
	return placeOverlay(max(0, x), max(0, y), box, screen)
}

func placeOverlay(x, y int, overlay, background string) string {
	rows := strings.Split(background, "\n")
	for i, line := range strings.Split(overlay, "\n") {
		if y+i >= len(rows) {
			break
		}
		row := rows[y+i]
		rows[y+i] = ansi.Truncate(row, x, "") + line + ansi.TruncateLeft(row, x+lipgloss.Width(line), "")
	}
	return strings.Join(rows, "\n")
}
