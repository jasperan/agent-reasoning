package ui

import (
	"fmt"
	"strings"

	"charm.land/bubbles/v2/key"
	"charm.land/bubbles/v2/viewport"
	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
	"github.com/charmbracelet/x/ansi"
)

// ChatMessage represents a single message in the chat
type ChatMessage struct {
	Role    string // "user" or "assistant"
	Content string
}

// Chat represents the main chat panel.
//
// The transcript is kept as rendered lines and updated incrementally: appending
// a streamed token only touches the last line and the width bookkeeping, so
// the cost of a token is independent of the transcript length. A full rebuild
// (what used to run on every token) only happens on message boundaries,
// resizes and clears.
type Chat struct {
	lines            []string // rendered transcript lines
	lineWidths       []int    // ansi.StringWidth of each line
	longestLineWidth int
	yOffset          int
	xOffset          int

	messages    []ChatMessage
	streamBuf   strings.Builder // current streaming content
	isStreaming bool
	agentName   string
	agentID     string
	width       int
	height      int
	vpWidth     int
	vpHeight    int
	cursorTail  string // styled streaming cursor appended to the last line
}

// horizontalStep and mouseWheelDelta mirror the bubbles viewport defaults.
const (
	horizontalStep   = 6
	mouseWheelDelta  = 3
	initialVPWidth   = 60
	initialVPHeight  = 20
	streamCursorText = " ●"
)

// NewChat creates a new chat component
func NewChat() *Chat {
	c := &Chat{
		messages:    []ChatMessage{},
		isStreaming: false,
		agentName:   "Standard",
		agentID:     "standard",
		width:       60,
		height:      20,
		vpWidth:     initialVPWidth,
		vpHeight:    initialVPHeight,
	}
	return c
}

// SetSize updates the chat dimensions
func (c *Chat) SetSize(width, height int) {
	c.width = width
	c.height = height
	vpWidth := width - 4   // Account for padding
	vpHeight := height - 4 // Account for title and padding
	if vpWidth < 1 {
		vpWidth = 1
	}
	if vpHeight < 1 {
		vpHeight = 1
	}
	c.vpWidth = vpWidth
	c.vpHeight = vpHeight
	c.rebuild()
}

// SetAgent updates the current agent
func (c *Chat) SetAgent(id, name string) {
	c.agentID = id
	c.agentName = name
}

// AddUserMessage adds a user message
func (c *Chat) AddUserMessage(content string) {
	c.messages = append(c.messages, ChatMessage{
		Role:    "user",
		Content: content,
	})
	c.rebuild()
}

// StartStreaming begins streaming mode
func (c *Chat) StartStreaming() {
	c.isStreaming = true
	c.streamBuf.Reset()
	c.rebuild()
}

// AppendStreaming appends content to the streaming message.
//
// The hot path only rewrites the last transcript line (which carries the
// streaming cursor) and appends any new lines, so a token costs O(token)
// instead of O(transcript). A full rebuild is used when the transcript is not
// in the expected shape (not streaming, first token, or a carriage return).
func (c *Chat) AppendStreaming(content string) {
	if content == "" {
		return
	}
	if !c.isStreaming {
		// Nothing renders the streaming buffer while not streaming.
		c.streamBuf.WriteString(content)
		return
	}
	if strings.ContainsRune(content, '\r') {
		c.streamBuf.WriteString(content)
		c.rebuild()
		return
	}
	n := len(c.lines)
	if n == 0 || c.cursorTail == "" || !strings.HasSuffix(c.lines[n-1], c.cursorTail) {
		c.streamBuf.WriteString(content)
		c.rebuild()
		return
	}

	c.streamBuf.WriteString(content)
	tail := c.cursorTail
	tailWidth := ansi.StringWidth(tail)
	last := c.lines[n-1]
	base := last[:len(last)-len(tail)]
	baseWidth := c.lineWidths[n-1] - tailWidth

	parts := strings.Split(content, "\n")
	firstWidth := baseWidth + ansi.StringWidth(parts[0])
	if len(parts) == 1 {
		c.lines[n-1] = base + parts[0] + tail
		firstWidth += tailWidth
		c.lineWidths[n-1] = firstWidth
		if firstWidth > c.longestLineWidth {
			c.longestLineWidth = firstWidth
		}
		c.yOffset = c.maxYOffset()
		return
	}
	c.lines[n-1] = base + parts[0]
	c.lineWidths[n-1] = firstWidth
	if firstWidth > c.longestLineWidth {
		c.longestLineWidth = firstWidth
	}
	for i := 1; i < len(parts); i++ {
		line := parts[i]
		w := ansi.StringWidth(line)
		if i == len(parts)-1 {
			c.lines = append(c.lines, line+tail)
			w += tailWidth
		} else {
			c.lines = append(c.lines, line)
		}
		c.lineWidths = append(c.lineWidths, w)
		if w > c.longestLineWidth {
			c.longestLineWidth = w
		}
	}
	// The full rebuild always jumped to the bottom, so a token keeps the
	// view pinned to the newest line.
	c.yOffset = c.maxYOffset()
}

// FinishStreaming completes the streaming and saves the message
func (c *Chat) FinishStreaming() {
	if c.streamBuf.Len() > 0 {
		c.messages = append(c.messages, ChatMessage{
			Role:    "assistant",
			Content: c.streamBuf.String(),
		})
	}
	c.streamBuf.Reset()
	c.isStreaming = false
	c.rebuild()
}

// CancelStreaming cancels and discards the streaming content
func (c *Chat) CancelStreaming() {
	if c.streamBuf.Len() > 0 {
		c.messages = append(c.messages, ChatMessage{
			Role:    "assistant",
			Content: c.streamBuf.String() + "\n\n[Cancelled]",
		})
	}
	c.streamBuf.Reset()
	c.isStreaming = false
	c.rebuild()
}

// Clear clears all messages
func (c *Chat) Clear() {
	c.messages = []ChatMessage{}
	c.streamBuf.Reset()
	c.isStreaming = false
	c.rebuild()
}

// IsStreaming returns whether the chat is in streaming mode
func (c *Chat) IsStreaming() bool {
	return c.isStreaming
}

// StreamingText returns the content accumulated for the in-flight response.
func (c *Chat) StreamingText() string {
	return c.streamBuf.String()
}

// Messages returns a copy of the completed transcript messages.
func (c *Chat) Messages() []ChatMessage {
	out := make([]ChatMessage, len(c.messages))
	copy(out, c.messages)
	return out
}

// rebuild recomputes the transcript lines from messages + streaming content.
func (c *Chat) rebuild() {
	var content string
	if len(c.messages) == 0 && !c.isStreaming {
		content = RenderSplash(c.vpWidth, c.vpHeight)
	} else {
		var b strings.Builder

		for _, msg := range c.messages {
			if msg.Role == "user" {
				b.WriteString(ChatUserStyle.Render("You: "))
				b.WriteString(msg.Content)
			} else {
				b.WriteString(ChatAssistantStyle.Render("Assistant:"))
				b.WriteString("\n")
				b.WriteString(msg.Content)
			}
			b.WriteString("\n\n")
		}

		// Add streaming content if any
		if c.isStreaming {
			b.WriteString(ChatAssistantStyle.Render("Assistant:"))
			b.WriteString("\n")
			b.WriteString(c.streamBuf.String())
			b.WriteString(ChatStreamingStyle.Render(streamCursorText))
		}
		content = b.String()
	}

	// The bubbles viewport normalized CRLF before splitting; keep that.
	content = strings.ReplaceAll(content, "\r\n", "\n")
	c.lines = strings.Split(content, "\n")
	c.lineWidths = make([]int, len(c.lines))
	c.longestLineWidth = 0
	for i, line := range c.lines {
		w := ansi.StringWidth(line)
		c.lineWidths[i] = w
		if w > c.longestLineWidth {
			c.longestLineWidth = w
		}
	}
	if c.isStreaming {
		c.cursorTail = ChatStreamingStyle.Render(streamCursorText)
	} else {
		c.cursorTail = ""
	}
	c.yOffset = c.maxYOffset()
}

func (c *Chat) maxYOffset() int {
	maxOff := len(c.lines) - c.vpHeight
	if maxOff < 0 {
		maxOff = 0
	}
	return maxOff
}

func (c *Chat) maxXOffset() int {
	maxOff := c.longestLineWidth - c.vpWidth
	if maxOff < 0 {
		maxOff = 0
	}
	return maxOff
}

func (c *Chat) atTop() bool    { return c.yOffset <= 0 }
func (c *Chat) atBottom() bool { return c.yOffset >= c.maxYOffset() }

func (c *Chat) setYOffset(n int) {
	if n < 0 {
		n = 0
	}
	if max := c.maxYOffset(); n > max {
		n = max
	}
	c.yOffset = n
}

func (c *Chat) setXOffset(n int) {
	if n < 0 {
		n = 0
	}
	if max := c.maxXOffset(); n > max {
		n = max
	}
	c.xOffset = n
}

func (c *Chat) scrollDown(n int) {
	if c.atBottom() || n == 0 || len(c.lines) == 0 {
		return
	}
	c.setYOffset(c.yOffset + n)
}

func (c *Chat) scrollUp(n int) {
	if c.atTop() || n == 0 || len(c.lines) == 0 {
		return
	}
	c.setYOffset(c.yOffset - n)
}

func (c *Chat) pageDown() {
	if c.atBottom() {
		return
	}
	c.scrollDown(c.vpHeight)
}

func (c *Chat) pageUp() {
	if c.atTop() {
		return
	}
	c.scrollUp(c.vpHeight)
}

func (c *Chat) halfPageDown() {
	if c.atBottom() {
		return
	}
	c.scrollDown(c.vpHeight / 2)
}

func (c *Chat) halfPageUp() {
	if c.atTop() {
		return
	}
	c.scrollUp(c.vpHeight / 2)
}

func (c *Chat) scrollLeft(n int)  { c.setXOffset(c.xOffset - n) }
func (c *Chat) scrollRight(n int) { c.setXOffset(c.xOffset + n) }

// Update handles viewport updates (keys and mouse wheel, matching the bubbles
// viewport default keymap and wheel behaviour).
func (c *Chat) Update(msg tea.Msg) (*Chat, tea.Cmd) {
	keys := viewport.DefaultKeyMap()
	switch msg := msg.(type) {
	case tea.KeyPressMsg:
		switch {
		case key.Matches(msg, keys.PageDown):
			c.pageDown()
		case key.Matches(msg, keys.PageUp):
			c.pageUp()
		case key.Matches(msg, keys.HalfPageDown):
			c.halfPageDown()
		case key.Matches(msg, keys.HalfPageUp):
			c.halfPageUp()
		case key.Matches(msg, keys.Down):
			c.scrollDown(1)
		case key.Matches(msg, keys.Up):
			c.scrollUp(1)
		case key.Matches(msg, keys.Left):
			c.scrollLeft(horizontalStep)
		case key.Matches(msg, keys.Right):
			c.scrollRight(horizontalStep)
		}
	case tea.MouseWheelMsg:
		switch msg.Button {
		case tea.MouseWheelDown:
			if msg.Mod.Contains(tea.ModShift) {
				c.scrollRight(horizontalStep)
				break
			}
			c.scrollDown(mouseWheelDelta)
		case tea.MouseWheelUp:
			if msg.Mod.Contains(tea.ModShift) {
				c.scrollLeft(horizontalStep)
				break
			}
			c.scrollUp(mouseWheelDelta)
		case tea.MouseWheelLeft:
			c.scrollLeft(horizontalStep)
		case tea.MouseWheelRight:
			c.scrollRight(horizontalStep)
		}
	}
	return c, nil
}

// visibleLines returns the lines currently visible in the viewport.
func (c *Chat) visibleLines() []string {
	maxHeight := c.vpHeight
	maxWidth := c.vpWidth
	if maxHeight == 0 || maxWidth == 0 {
		return nil
	}
	ridx := c.yOffset
	if ridx > len(c.lines) {
		ridx = len(c.lines)
	}
	bottom := ridx + maxHeight
	if bottom > len(c.lines) {
		bottom = len(c.lines)
	}
	if bottom < ridx {
		bottom = ridx
	}
	var lines []string
	if len(c.lines) > 0 && bottom > ridx {
		lines = make([]string, bottom-ridx)
		copy(lines, c.lines[ridx:bottom])
	}
	if (c.xOffset == 0 && c.longestLineWidth <= maxWidth) || maxWidth == 0 {
		return lines
	}
	for i := range lines {
		lines[i] = ansi.Cut(lines[i], c.xOffset, c.xOffset+maxWidth)
	}
	return lines
}

// View renders the chat panel
func (c *Chat) View() string {
	title := ChatTitleStyle.Render(fmt.Sprintf("[%s] %s", c.agentID, c.agentName))
	sepWidth := c.width - 4
	if sepWidth < 0 {
		sepWidth = 0
	}
	separator := lipgloss.NewStyle().Foreground(ColorMuted).Render(strings.Repeat("─", sepWidth))

	body := ""
	if c.vpWidth != 0 && c.vpHeight != 0 {
		body = lipgloss.NewStyle().
			Width(c.vpWidth).
			Height(c.vpHeight).
			Render(strings.Join(c.visibleLines(), "\n"))
	}

	content := lipgloss.JoinVertical(lipgloss.Left,
		title,
		separator,
		body,
	)

	return ChatPanelStyle.Width(c.width).Height(c.height).Render(content)
}
