package ui

import (
	"strings"

	"charm.land/bubbles/v2/key"
	"charm.land/bubbles/v2/viewport"
	tea "charm.land/bubbletea/v2"
)

// ChatMessage represents a single message in the chat
type ChatMessage struct {
	Role    string // "user" or "assistant"
	Content string
}

// Chat represents the main chat panel.
//
// The transcript is kept as wrapped, styled lines. A streamed token only renders
// the source line it lands on again, so its cost does not grow with the transcript.
// Everything is rendered again on message boundaries, resizes and clears.
type Chat struct {
	lines   []string // rendered transcript
	yOffset int

	messages    []ChatMessage
	streamBuf   strings.Builder // current streaming content
	tailSource  int             // where the unfinished source line starts in streamBuf
	tailLine    int             // where that source line starts in lines
	inCode      bool            // the source lines being rendered are inside a code block
	isStreaming bool

	agentID     string
	agentName   string
	description string
	model       string
	width       int
	height      int
	vpWidth     int
	vpHeight    int
}

const (
	mouseWheelDelta  = 3
	streamCursorText = "▌"
	chatIndent       = "  "
)

// NewChat creates a new chat component
func NewChat() *Chat {
	c := &Chat{agentID: "standard", agentName: "Direct answer", model: "qwen3.5:4b"}
	c.SetSize(60, 20)
	return c
}

// SetSize updates the chat dimensions
func (c *Chat) SetSize(width, height int) {
	c.width, c.height = width, height
	c.vpWidth = max(1, width-4)
	c.vpHeight = max(1, height-2) // title and the blank line under it
	c.rebuild()
}

// SetAgent updates the current agent
func (c *Chat) SetAgent(id, name string) {
	c.agentID, c.agentName = id, name
	c.rebuild()
}

// SetDescription updates the line shown next to the agent's name.
func (c *Chat) SetDescription(text string) { c.description = text }

// SetModel updates the model shown on the opening screen.
func (c *Chat) SetModel(model string) {
	c.model = model
	c.rebuild()
}

// AddUserMessage adds a user message
func (c *Chat) AddUserMessage(content string) {
	c.messages = append(c.messages, ChatMessage{Role: "user", Content: content})
	c.rebuild()
	c.scrollToEnd()
}

// StartStreaming begins streaming mode
func (c *Chat) StartStreaming() {
	c.isStreaming = true
	c.streamBuf.Reset()
	c.rebuild()
	c.scrollToEnd()
}

// AppendStreaming appends content to the streaming message. The view follows the
// newest line unless the reader has scrolled up.
func (c *Chat) AppendStreaming(content string) {
	if content == "" {
		return
	}
	c.streamBuf.WriteString(content)
	if !c.isStreaming {
		return
	}
	follow := c.atBottom()
	c.renderStream()
	if follow {
		c.scrollToEnd()
	}
}

// renderStream renders the stream from its last unfinished source line on.
func (c *Chat) renderStream() {
	c.lines = c.lines[:c.tailLine]
	rest := c.streamBuf.String()[c.tailSource:]
	for {
		end := strings.IndexByte(rest, '\n')
		if end < 0 {
			break
		}
		c.lines = append(c.lines, c.renderLine(rest[:end])...)
		rest = rest[end+1:]
		c.tailSource += end + 1
		c.tailLine = len(c.lines)
	}
	tail := []string{""}
	if !isFence(rest) {
		tail = c.renderLine(rest)
	}
	tail[len(tail)-1] += AccentStyle.Render(streamCursorText)
	c.lines = append(c.lines, tail...)
}

func (c *Chat) renderLine(line string) []string {
	if isFence(line) {
		c.inCode = !c.inCode
		return nil
	}
	if c.inCode {
		return codeLine(line, c.vpWidth)
	}
	style := TextStyle
	if strings.HasPrefix(line, "[Error") || strings.HasPrefix(line, "Error:") {
		style = ErrorStyle
	}
	return Markdown(line, c.vpWidth, style)
}

// FinishStreaming completes the streaming and saves the message
func (c *Chat) FinishStreaming() { c.endStream("") }

// CancelStreaming stops the stream, keeping what was received
func (c *Chat) CancelStreaming() { c.endStream("\n\n[Cancelled]") }

func (c *Chat) endStream(note string) {
	follow := c.atBottom()
	if c.streamBuf.Len() > 0 {
		c.messages = append(c.messages, ChatMessage{Role: "assistant", Content: c.streamBuf.String() + note})
	}
	c.streamBuf.Reset()
	c.isStreaming = false
	c.rebuild()
	if follow {
		c.scrollToEnd()
	}
}

// Clear clears all messages
func (c *Chat) Clear() {
	c.messages = nil
	c.streamBuf.Reset()
	c.isStreaming = false
	c.rebuild()
}

// IsStreaming returns whether the chat is in streaming mode
func (c *Chat) IsStreaming() bool { return c.isStreaming }

// StreamingText returns the content accumulated for the in-flight response.
func (c *Chat) StreamingText() string { return c.streamBuf.String() }

// Messages returns a copy of the completed transcript messages.
func (c *Chat) Messages() []ChatMessage { return append([]ChatMessage{}, c.messages...) }

// rebuild renders the whole transcript again.
func (c *Chat) rebuild() {
	c.lines, c.inCode = nil, false
	if len(c.messages) == 0 && !c.isStreaming {
		c.lines = strings.Split(RenderSplash(c.vpWidth, c.vpHeight, c.model, c.agentID), "\n")
		c.yOffset = 0
		return
	}
	for _, msg := range c.messages {
		if msg.Role == "user" {
			question := Markdown(msg.Content, max(1, c.vpWidth-2), StrongStyle)
			for i, line := range question {
				mark := "  "
				if i == 0 {
					mark = AccentStyle.Render("› ")
				}
				c.lines = append(c.lines, mark+line)
			}
		} else {
			for _, line := range strings.Split(strings.TrimRight(msg.Content, "\n"), "\n") {
				c.lines = append(c.lines, c.renderLine(line)...)
			}
			c.inCode = false
		}
		c.lines = append(c.lines, "")
	}
	c.tailSource, c.tailLine = 0, len(c.lines)
	if c.isStreaming {
		c.renderStream()
	}
	c.yOffset = min(c.yOffset, c.maxYOffset())
}

func (c *Chat) maxYOffset() int { return max(0, len(c.lines)-c.vpHeight) }
func (c *Chat) atBottom() bool  { return c.yOffset >= c.maxYOffset() }
func (c *Chat) scrollToEnd()    { c.yOffset = c.maxYOffset() }
func (c *Chat) scroll(n int)    { c.yOffset = min(max(0, c.yOffset+n), c.maxYOffset()) }

// Update handles scrolling keys and the mouse wheel.
func (c *Chat) Update(msg tea.Msg) (*Chat, tea.Cmd) {
	keys := viewport.DefaultKeyMap()
	switch msg := msg.(type) {
	case tea.KeyPressMsg:
		switch {
		case key.Matches(msg, keys.PageDown):
			c.scroll(c.vpHeight)
		case key.Matches(msg, keys.PageUp):
			c.scroll(-c.vpHeight)
		case key.Matches(msg, keys.HalfPageDown):
			c.scroll(c.vpHeight / 2)
		case key.Matches(msg, keys.HalfPageUp):
			c.scroll(-c.vpHeight / 2)
		case key.Matches(msg, keys.Down):
			c.scroll(1)
		case key.Matches(msg, keys.Up):
			c.scroll(-1)
		}
	case tea.MouseWheelMsg:
		switch msg.Button {
		case tea.MouseWheelDown:
			c.scroll(mouseWheelDelta)
		case tea.MouseWheelUp:
			c.scroll(-mouseWheelDelta)
		}
	}
	return c, nil
}

// Title renders the line that names the strategy and says what it does.
func (c *Chat) Title() string {
	name := StrongStyle.Render(c.agentName)
	room := c.vpWidth - len([]rune(c.agentName)) - 2
	if c.description == "" || room < 12 {
		return name
	}
	return name + "  " + FaintStyle.Render(Clip(c.description, room))
}

// Panel places content under the strategy's title, at the size of the chat area.
func (c *Chat) Panel(content string) string {
	lines := strings.Split(c.Title()+"\n\n"+content, "\n")
	for i := range lines {
		lines[i] = chatIndent + lines[i]
	}
	return Fit(strings.Join(lines, "\n"), c.width, c.height)
}

// View renders the chat panel
func (c *Chat) View() string {
	end := min(len(c.lines), c.yOffset+c.vpHeight)
	return c.Panel(strings.Join(c.lines[min(c.yOffset, end):end], "\n"))
}
