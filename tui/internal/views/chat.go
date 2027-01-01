package views

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"time"

	"agent-reasoning-tui/internal/app"
	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/session"
	"agent-reasoning-tui/internal/ui"
	"agent-reasoning-tui/internal/viz"

	"charm.land/bubbles/v2/key"
	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
)

// Focus represents which component has focus within ChatView.
type Focus int

const (
	FocusSidebar Focus = iota
	FocusInput
)

// Internal message types for streaming.
type (
	// stream is the run a message belongs to; messages of a cancelled run are dropped.
	streamChunkMsg struct {
		stream  int
		agentID string
		content string
		tokens  int // number of chunks merged into this message (0 = 1)
	}
	streamDoneMsg struct {
		stream   int
		agentID  string
		duration float64
	}
	streamErrorMsg struct {
		stream  int
		agentID string
		err     error
	}
	streamStructuredMsg struct {
		stream  int
		agentID string
		events  []client.StructuredEvent
	}
	// streamTickMsg keeps the clock moving while the model thinks without sending text.
	streamTickMsg struct{ stream int }
)

// KeyMap defines the keybindings for ChatView.
type KeyMap struct {
	Up              key.Binding
	Down            key.Binding
	Enter           key.Binding
	Tab             key.Binding
	Escape          key.Binding
	Quit            key.Binding
	ToggleViz       key.Binding
	Debug           key.Binding
	StrategyAdvisor key.Binding
	Sessions        key.Binding
}

func defaultKeyMap() KeyMap {
	return KeyMap{
		Up: key.NewBinding(
			key.WithKeys("up", "k"),
			key.WithHelp("↑/k", "up"),
		),
		Down: key.NewBinding(
			key.WithKeys("down", "j"),
			key.WithHelp("↓/j", "down"),
		),
		Enter: key.NewBinding(
			key.WithKeys("enter"),
			key.WithHelp("enter", "select/submit"),
		),
		Tab: key.NewBinding(
			key.WithKeys("tab"),
			key.WithHelp("tab", "switch focus"),
		),
		Escape: key.NewBinding(
			key.WithKeys("esc"),
			key.WithHelp("esc", "cancel"),
		),
		Quit: key.NewBinding(
			key.WithKeys("ctrl+c", "q"),
			key.WithHelp("q/ctrl+c", "quit"),
		),
		ToggleViz: key.NewBinding(
			key.WithKeys("v"),
			key.WithHelp("v", "toggle viz mode"),
		),
		Debug: key.NewBinding(
			key.WithKeys("d", "D"),
			key.WithHelp("d", "debug last query"),
		),
		StrategyAdvisor: key.NewBinding(
			key.WithKeys("ctrl+g"),
			key.WithHelp("ctrl+g", "strategy advisor"),
		),
		Sessions: key.NewBinding(
			key.WithKeys("S"),
			key.WithHelp("S", "sessions"),
		),
	}
}

// advisorOverlay holds state for the strategy advisor popup.
type advisorOverlay struct {
	active        bool
	loading       bool
	recommendedID string
	reason        string
	err           string
}

// advisorResultMsg is sent when the meta-agent response arrives.
type advisorResultMsg struct {
	strategy string // agent ID, e.g. "tot"
	reason   string
	err      error
}

// ChatView handles the main chat interface: sidebar, input, streaming, model selector.
type ChatView struct {
	ctx *app.Context

	// UI components
	header        *ui.Header
	sidebar       *ui.Sidebar
	chat          *ui.Chat
	input         *ui.Input
	modelSelector *ui.ModelSelector
	metrics       *ui.MetricsBar
	hyperParams   *ui.HyperParams

	// State
	focus        Focus
	currentAgent string
	width        int
	height       int

	// Streaming control
	stream          int // number of the current run
	streamCancel    context.CancelFunc
	streamRespChan  <-chan client.GenerateResponse
	streamErrChan   <-chan error
	streamEventChan <-chan client.StructuredEvent
	streamStart     time.Time
	streamTTFT      time.Duration
	rate            decodeRate
	tokenCount      int
	gotFirstChunk   bool
	lastQuery       string          // saved before input is reset, used for session auto-save
	streamResponse  strings.Builder // accumulates full response for auto-save

	// Visualization
	visualizer viz.Visualizer
	vizMode    bool
	traceReady bool // the strategy has sent more than text
	vizScroll  int  // lines scrolled up from the newest one

	// Strategy advisor overlay
	advisor advisorOverlay

	// Keys
	keys KeyMap
}

// NewChatView creates a ChatView wired to the shared Context.
func NewChatView(appCtx *app.Context) *ChatView {
	v := &ChatView{
		ctx:           appCtx,
		header:        ui.NewHeader(),
		sidebar:       ui.NewSidebar(),
		chat:          ui.NewChat(),
		input:         ui.NewInput(),
		modelSelector: ui.NewModelSelector(),
		metrics:       ui.NewMetricsBar(),
		hyperParams:   ui.NewHyperParams(),
		focus:         FocusSidebar,
		keys:          defaultKeyMap(),
	}
	v.setAgent(appCtx.CurrentAgent)
	v.SyncFromContext()
	return v
}

// --- app.View interface ---

func (v *ChatView) ID() app.ViewID { return app.ViewChat }

// Init picks up what other screens changed: the connection, the strategy list, the chosen
// strategy and a question to ask again.
func (v *ChatView) Init() tea.Cmd {
	v.SyncFromContext()
	return nil
}

func (v *ChatView) SetSize(width, height int) {
	v.width = width
	v.height = height
	v.updateSizes()
}

func (v *ChatView) Update(msg tea.Msg) (app.View, tea.Cmd) {
	var cmds []tea.Cmd

	switch msg := msg.(type) {
	case tea.KeyPressMsg:
		// Hyperparams overlay intercepts all keys when active.
		if v.hyperParams.Active() {
			applied, values := v.hyperParams.Update(msg)
			if applied {
				if v.ctx.AgentParams == nil {
					v.ctx.AgentParams = make(map[string]map[string]float64)
				}
				v.ctx.AgentParams[v.currentAgent] = values
			}
			return v, nil
		}

		return v.handleKeyMsg(msg)

	case tea.MouseWheelMsg:
		switch {
		case !v.showsTrace():
			v.chat.Update(msg)
		case msg.Button == tea.MouseWheelUp:
			v.vizScroll += 3
		case msg.Button == tea.MouseWheelDown:
			v.vizScroll = max(0, v.vizScroll-3)
		}

	case streamChunkMsg:
		if msg.stream != v.stream {
			return v, nil
		}
		v.receiveText(msg.content, max(1, msg.tokens))
		cmds = append(cmds, v.nextStreamChunk(msg.agentID))

	case streamStructuredMsg:
		if msg.stream != v.stream {
			return v, nil
		}
		var textContent strings.Builder
		tokens := 0
		for _, event := range msg.events {
			if v.visualizer != nil {
				v.visualizer.Update(event)
				v.traceReady = v.traceReady || opensStep(event) && event.EventType != "final" && event.EventType != "done"
			}
			// Only text deltas and errors go into the chat panel. Structured
			// events (chain_step, sample, react_step, ...) re-send the full
			// accumulated object on every is_update, so piping their content
			// here duplicates the text deltas and grows the transcript
			// quadratically; the visualizer renders that state instead.
			switch event.EventType {
			case "text":
				if c, ok := event.Data["content"].(string); ok && c != "" {
					textContent.WriteString(c)
					tokens++
				}
			case "error":
				if m, ok := event.Data["message"].(string); ok {
					textContent.WriteString("Error: ")
					textContent.WriteString(m)
				}
			}
		}
		if textContent.Len() > 0 {
			v.receiveText(textContent.String(), tokens)
		}
		cmds = append(cmds, v.nextStructuredEvent(msg.agentID))

	case streamTickMsg:
		if msg.stream == v.stream && v.chat.IsStreaming() {
			v.metrics.SetDuration(time.Since(v.streamStart))
			cmds = append(cmds, v.nextTick())
		}

	case streamDoneMsg:
		if msg.stream != v.stream {
			return v, nil
		}
		v.chat.FinishStreaming()
		v.metrics.SetDuration(time.Duration(msg.duration * float64(time.Second)))
		v.saveSession(msg.duration)

	case streamErrorMsg:
		if msg.stream != v.stream {
			return v, nil
		}
		v.chat.AppendStreaming(fmt.Sprintf("\n\n[Error: %v]", msg.err))
		v.chat.FinishStreaming()
		v.vizMode = false // the message is in the transcript

	case app.ServerConnectedMsg, app.ServerDisconnectedMsg, app.AgentsLoadedMsg:
		v.SyncFromContext()

	case modelsLoadedMsg:
		v.modelSelector.SetModels(msg.models)

	case modelsErrorMsg:
		v.modelSelector.SetError(msg.err.Error())

	case advisorResultMsg:
		v.advisor.loading = false
		if msg.err != nil {
			v.advisor.err = msg.err.Error()
		} else {
			v.advisor.recommendedID = msg.strategy
			v.advisor.reason = msg.reason
		}
	}

	return v, tea.Batch(cmds...)
}

// receiveText adds streamed text to the transcript and updates the live metrics.
func (v *ChatView) receiveText(text string, tokens int) {
	v.streamResponse.WriteString(text)
	v.chat.AppendStreaming(text)
	elapsed := time.Since(v.streamStart)
	if !v.gotFirstChunk && elapsed > headingTime {
		v.gotFirstChunk = true
		v.streamTTFT = elapsed
		v.metrics.SetTTFT(elapsed)
	}
	v.tokenCount += tokens
	v.metrics.SetTokens(v.tokenCount)
	v.metrics.SetTPS(v.rate.add(tokens, time.Now()))
	v.metrics.SetDuration(elapsed)
}

// saveSession keeps a finished answer for the session browser.
func (v *ChatView) saveSession(seconds float64) {
	if !v.ctx.Config.Sessions.AutoSave || v.ctx.SessionStore == nil {
		return
	}
	s := session.Session{
		ID:       session.GenerateID(v.currentAgent),
		Type:     session.TypeChat,
		Model:    v.ctx.CurrentModel,
		Strategy: v.currentAgent,
		Query:    v.lastQuery,
		Response: v.streamResponse.String(),
		Metrics: session.Metrics{
			TTFT_MS:    float64(v.streamTTFT.Milliseconds()),
			TotalMS:    seconds * 1000,
			TPS:        float64(v.tokenCount) / max(seconds, 0.001),
			TokenCount: v.tokenCount,
		},
	}
	go v.ctx.SessionStore.Save(s) //nolint:errcheck
}

// showsTrace reports whether the strategy's own view is on screen instead of its text.
// Until the strategy has sent something to draw, the text is the better view.
func (v *ChatView) showsTrace() bool { return v.vizMode && v.visualizer != nil && v.traceReady }

func (v *ChatView) View() string {
	content := v.chat.View()
	if v.showsTrace() {
		lines := append(v.question(), v.clipToChatArea(v.visualizer.View()))
		content = v.chat.Panel(strings.Join(lines, "\n"))
	}
	view := strings.Join([]string{
		v.header.View(),
		lipgloss.JoinHorizontal(lipgloss.Top, v.sidebar.View(), content),
		v.input.View(),
		" " + v.footer(),
	}, "\n")

	switch {
	case v.modelSelector.IsActive():
		return centred(v.modelSelector.View(), view)
	case v.hyperParams.Active():
		return centred(v.hyperParams.View(), view)
	case v.advisor.active:
		return centred(v.renderAdvisorOverlay(), view)
	}
	return view
}

// footer shows the numbers of the last run and the keys that work right now.
func (v *ChatView) footer() string {
	width := v.width - 2
	stats := ""
	if v.ctx.Config.UI.MetricsBar {
		stats = v.metrics.View()
	}
	view := "raw text"
	if !v.vizMode {
		view = "step view"
	}
	var hints []string
	switch {
	case v.chat.IsStreaming():
		hints = []string{"esc", "stop"}
	case v.focus == FocusInput:
		hints = []string{"enter", "ask", "tab", "strategies", "ctrl+g", "suggest a strategy", "ctrl+c", "quit"}
	default:
		hints = []string{"enter", "select", "tab", "ask"}
		if v.visualizer != nil {
			hints = append(hints, "v", view)
		}
		if len(v.parameters()) > 0 {
			hints = append(hints, "p", "parameters")
		}
		hints = append(hints, "d", "debug", "S", "sessions", "q", "quit")
	}
	if stats == "" {
		return ui.Hints(width, hints...)
	}
	return ui.Spread(stats, ui.Hints(width-lipgloss.Width(stats)-3, hints...), width)
}

// parameters are the settings of the current strategy. Some have none.
func (v *ChatView) parameters() map[string]app.ParameterSchema {
	for _, a := range v.ctx.Agents {
		if a.ID == v.currentAgent {
			return a.Parameters
		}
	}
	return nil
}

func (v *ChatView) sidebarWidth() int {
	if w := v.ctx.Config.UI.SidebarWidth; w >= 14 {
		return min(w, 40)
	}
	return ui.SidebarWidth + 2
}

func (v *ChatView) traceWidth() int { return min(120, max(1, v.width-v.sidebarWidth()-4)) }

// question is what was asked, on two lines at most, and the blank line under it. It stays
// above the steps while they scroll.
func (v *ChatView) question() []string {
	if v.lastQuery == "" || v.height < 14 {
		return nil
	}
	width := max(1, v.traceWidth()-2)
	lines := ui.Markdown(v.lastQuery, width, ui.StrongStyle)
	if len(lines) > 2 {
		lines = []string{lines[0], ui.Clip(strings.Join(lines[1:], " "), width)}
	}
	for i := range lines {
		lines[i] = []string{ui.AccentStyle.Render("› "), "  "}[min(i, 1)] + lines[i]
	}
	return append(lines, "")
}

// traceSize is the room a strategy's view has under its title and the question.
func (v *ChatView) traceSize() (width, height int) {
	return v.traceWidth(), max(1, v.height-7-len(v.question()))
}

// clipToChatArea bounds the visualizer output to the space the chat panel
// occupies. The visualizer renders its whole state, which grows with every step;
// letting it stretch the frame makes bubbletea lay out and diff the full transcript
// on every message, and pushes the header and input off the screen. The newest
// lines are kept so a growing trace stays pinned to its latest step, unless the reader
// has scrolled up.
func (v *ChatView) clipToChatArea(content string) string {
	width, height := v.traceSize()
	lines := strings.Split(content, "\n")
	v.vizScroll = min(v.vizScroll, max(0, len(lines)-height))
	lines = ui.Tail(lines[:len(lines)-v.vizScroll], height)
	for i, line := range lines {
		lines[i] = ui.Clip(line, width)
	}
	return strings.Join(lines, "\n")
}

// SyncFromContext pulls shared state that may have been changed externally: the
// connection and strategy list by the root model, the strategy by the agent guide, and
// both strategy and question by the session browser.
func (v *ChatView) SyncFromContext() {
	v.header.SetConnected(v.ctx.Connected)
	v.header.SetModel(v.ctx.CurrentModel)
	v.chat.SetModel(v.ctx.CurrentModel)
	if v.ctx.Connected {
		v.input.SetPlaceholder("Enter your query...")
	} else if v.ctx.ServerClient != nil {
		v.input.SetPlaceholder("Enter your query... (the gateway is offline, retrying)")
	}
	if len(v.ctx.Agents) > 0 {
		items := make([]ui.AgentItem, len(v.ctx.Agents))
		for i, a := range v.ctx.Agents {
			items[i] = ui.AgentItem{ID: a.ID, Name: a.Name}
		}
		v.sidebar.SetAgents(items)
	}
	if id := v.ctx.CurrentAgent; id != "" && id != v.currentAgent {
		v.setAgent(id)
		v.chat.Clear()
		v.visualizer = nil
		v.metrics.Reset()
		v.setFocus(FocusInput)
	}
	if v.ctx.PendingQuery != "" {
		v.input.SetValue(v.ctx.PendingQuery)
		v.ctx.PendingQuery = ""
		v.setFocus(FocusInput)
	}
}

// setAgent makes a strategy answer the next question, here and in the other screens.
func (v *ChatView) setAgent(id string) {
	if id == "" {
		id = "standard"
	}
	v.currentAgent = id
	v.ctx.CurrentAgent = id
	v.sidebar.SetCurrent(id)
	v.sidebar.Select(id)
	v.header.SetStrategy(id)
	v.chat.SetDescription(ui.Summary(id))
	v.chat.SetAgent(id, agentName(v.ctx, id))
}

func (v *ChatView) setFocus(f Focus) {
	v.focus = f
	v.sidebar.SetFocused(f == FocusSidebar)
	if f == FocusInput {
		v.input.Focus()
	} else {
		v.input.Blur()
	}
}

// stopStream ends the current run, keeping what was received.
func (v *ChatView) stopStream() {
	if !v.chat.IsStreaming() {
		return
	}
	if v.streamCancel != nil {
		v.streamCancel()
	}
	v.stream++
	v.chat.CancelStreaming()
}

// open switches to another screen. Only the screen that is open receives messages, so a
// running answer is stopped first.
func (v *ChatView) open(target app.ViewID) tea.Cmd {
	v.stopStream()
	return func() tea.Msg { return app.SwitchViewMsg{Target: target} }
}

// --- Key handling ---

func (v *ChatView) handleKeyMsg(msg tea.KeyPressMsg) (app.View, tea.Cmd) {
	// Strategy advisor overlay intercepts all keys when active
	if v.advisor.active && !v.advisor.loading {
		return v.handleAdvisorKey(msg)
	}

	// Model selector overlay intercepts everything when active
	if v.modelSelector.IsActive() {
		return v.handleModelSelectorKey(msg)
	}

	// While the input has focus, printable keys are text, not shortcuts
	if v.focus == FocusInput && msg.Text != "" {
		return v.handleInputKey(msg)
	}

	// Global keys
	switch {
	case key.Matches(msg, v.keys.Quit):
		if v.chat.IsStreaming() { // the first press only stops the answer
			v.stopStream()
			return v, nil
		}
		return v, tea.Quit

	case key.Matches(msg, v.keys.Escape):
		v.stopStream()
		return v, nil

	case key.Matches(msg, v.keys.Tab):
		v.setFocus(FocusInput - v.focus)
		return v, nil

	case key.Matches(msg, v.keys.ToggleViz):
		v.vizMode = !v.vizMode
		return v, nil

	case msg.String() == "p":
		if schemas := v.parameters(); len(schemas) > 0 {
			v.hyperParams.SetSize(v.width, v.height)
			v.hyperParams.Open(agentName(v.ctx, v.currentAgent), schemas, v.ctx.AgentParams[v.currentAgent])
		}
		return v, nil

	case key.Matches(msg, v.keys.Sessions):
		return v, v.open(app.ViewSessions)

	case key.Matches(msg, v.keys.Debug):
		// The debugger starts on the last question, if there is one.
		v.ctx.PendingQuery = v.lastQuery
		return v, v.open(app.ViewDebug)

	case msg.Code == tea.KeyPgUp, msg.Code == tea.KeyPgDown:
		_, page := v.traceSize()
		switch {
		case !v.showsTrace():
			v.chat.Update(msg)
		case msg.Code == tea.KeyPgUp:
			v.vizScroll += page / 2
		default:
			v.vizScroll = max(0, v.vizScroll-page/2)
		}
		return v, nil
	}

	// Route to focused component
	if v.focus == FocusSidebar {
		return v.handleSidebarKey(msg)
	}
	return v.handleInputKey(msg)
}

func (v *ChatView) handleSidebarKey(msg tea.KeyPressMsg) (app.View, tea.Cmd) {
	switch {
	case key.Matches(msg, v.keys.Up):
		v.sidebar.MoveUp()
	case key.Matches(msg, v.keys.Down):
		v.sidebar.MoveDown()
	case key.Matches(msg, v.keys.Enter):
		return v.handleSidebarSelect()
	}
	return v, nil
}

func (v *ChatView) handleSidebarSelect() (app.View, tea.Cmd) {
	switch selected := v.sidebar.Selected(); selected {
	case "arena":
		return v, v.open(app.ViewArena)
	case "duel":
		return v, v.open(app.ViewDuel)
	case "benchmark":
		return v, v.open(app.ViewBenchmark)
	case "debug":
		return v, v.open(app.ViewDebug)
	case "agent_info":
		return v, v.open(app.ViewAgentInfo)
	case "sessions":
		return v, v.open(app.ViewSessions)

	case "model":
		v.modelSelector.Show()
		v.modelSelector.SetLoading(true)
		return v, v.loadModels()

	default:
		v.useAgent(selected)
	}
	return v, nil
}

// useAgent starts a new conversation with a strategy.
func (v *ChatView) useAgent(id string) {
	v.stopStream()
	v.visualizer = nil
	v.metrics.Reset()
	v.setAgent(id)
	v.chat.Clear()
	v.setFocus(FocusInput)
}

func (v *ChatView) handleInputKey(msg tea.KeyPressMsg) (app.View, tea.Cmd) {
	switch {
	case key.Matches(msg, v.keys.StrategyAdvisor):
		query := v.input.Value()
		if query != "" && v.ctx.Connected {
			v.advisor = advisorOverlay{active: true, loading: true}
			return v, v.queryStrategyAdvisor(query)
		}
		return v, nil

	case key.Matches(msg, v.keys.Enter):
		// Block submission when disconnected.
		if !v.ctx.Connected {
			return v, nil
		}

		query := v.input.Value()
		if query == "" {
			return v, nil
		}

		v.stopStream()
		v.lastQuery = query
		v.chat.AddUserMessage(query)
		v.chat.StartStreaming()
		v.input.Reset()

		return v, v.startStream(v.currentAgent, query)

	default:
		var cmd tea.Cmd
		v.input, cmd = v.input.Update(msg)
		return v, cmd
	}
}

func (v *ChatView) handleModelSelectorKey(msg tea.KeyPressMsg) (app.View, tea.Cmd) {
	switch {
	case key.Matches(msg, v.keys.Up):
		v.modelSelector.MoveUp()
	case key.Matches(msg, v.keys.Down):
		v.modelSelector.MoveDown()
	case key.Matches(msg, v.keys.Enter):
		selected := v.modelSelector.Selected()
		if selected != "" {
			v.ctx.CurrentModel = selected
			v.header.SetModel(selected)
			v.chat.SetModel(selected)
		}
		v.modelSelector.Hide()
	case key.Matches(msg, v.keys.Escape):
		v.modelSelector.Hide()
	}
	return v, nil
}

// --- Sizing ---

func (v *ChatView) updateSizes() {
	contentHeight := max(1, v.height-5) // header 2, input 2, footer 1
	v.header.SetWidth(v.width)
	v.sidebar.SetWidth(v.sidebarWidth())
	v.sidebar.SetHeight(contentHeight)
	v.chat.SetSize(max(1, v.width-v.sidebarWidth()), contentHeight)
	v.input.SetWidth(v.width)
	v.modelSelector.SetSize(min(50, v.width-4), v.height)
	v.hyperParams.SetSize(v.width, v.height)
	if v.visualizer != nil {
		v.visualizer.SetSize(v.traceSize())
	}
}

// --- Streaming ---

// startStream initiates a new streaming request.
// When viz mode is on and the agent has a visualizer, uses GenerateStructured.
func (v *ChatView) startStream(agentID, query string) tea.Cmd {
	ctx, cancel := context.WithCancel(context.Background())
	v.stream++
	v.streamCancel = cancel
	v.streamStart = time.Now()
	v.tokenCount = 0
	v.gotFirstChunk = false
	v.streamTTFT = 0
	v.rate = decodeRate{}
	v.streamResponse.Reset()
	v.metrics.Reset()
	v.vizScroll, v.traceReady = 0, false

	model := fmt.Sprintf("%s+%s", v.ctx.CurrentModel, agentID)
	params := v.ctx.AgentParams[agentID]

	v.visualizer = nil
	if v.ctx.Config.Defaults.Visualization {
		width, height := v.traceSize()
		v.visualizer = viz.GetVisualizer(agentID, width, height)
	}
	v.vizMode = v.visualizer != nil
	if v.vizMode {
		v.streamEventChan, v.streamErrChan = v.ctx.ServerClient.GenerateStructured(ctx, model, query, params)
		return tea.Batch(v.nextStructuredEvent(agentID), v.nextTick())
	}
	v.streamRespChan, v.streamErrChan = v.ctx.ServerClient.GenerateWithParams(ctx, model, query, params)
	return tea.Batch(v.nextStreamChunk(agentID), v.nextTick())
}

func (v *ChatView) nextTick() tea.Cmd {
	tick := streamTickMsg{stream: v.stream}
	return tea.Tick(time.Second, func(time.Time) tea.Msg { return tick })
}

// nextStreamChunk reads the next piece of text from the stored channels.
func (v *ChatView) nextStreamChunk(agentID string) tea.Cmd {
	stream, resp, errs, start := v.stream, v.streamRespChan, v.streamErrChan, v.streamStart
	return func() tea.Msg {
		text, tokens, done, err := readText(resp, errs)
		switch {
		case err != nil:
			return streamErrorMsg{stream: stream, agentID: agentID, err: err}
		case done:
			return streamDoneMsg{stream: stream, agentID: agentID, duration: time.Since(start).Seconds()}
		}
		return streamChunkMsg{stream: stream, agentID: agentID, content: text, tokens: tokens}
	}
}

// nextStructuredEvent reads the next events from the structured event channel.
func (v *ChatView) nextStructuredEvent(agentID string) tea.Cmd {
	stream, events, errs, start := v.stream, v.streamEventChan, v.streamErrChan, v.streamStart
	return func() tea.Msg {
		if events == nil {
			return streamDoneMsg{stream: stream, agentID: agentID}
		}
		batch, err := readBatch(events, errs)
		switch {
		case err != nil:
			return streamErrorMsg{stream: stream, agentID: agentID, err: err}
		case len(batch) == 0:
			return streamDoneMsg{stream: stream, agentID: agentID, duration: time.Since(start).Seconds()}
		}
		return streamStructuredMsg{stream: stream, agentID: agentID, events: batch}
	}
}

// --- Model loading ---

func (v *ChatView) loadModels() tea.Cmd {
	return func() tea.Msg {
		models, err := v.ctx.ServerClient.ListModels()
		if err != nil {
			return modelsErrorMsg{err: err}
		}
		return modelsLoadedMsg{models: models}
	}
}

// modelsLoadedMsg / modelsErrorMsg are handled internally within ChatView.Update.
type modelsLoadedMsg struct{ models []string }
type modelsErrorMsg struct{ err error }

// --- Strategy Advisor ---

// queryStrategyAdvisor asks the meta strategy which one it would pick. Only its
// classification is needed, so the run is cancelled before the answer starts.
func (v *ChatView) queryStrategyAdvisor(query string) tea.Cmd {
	model := fmt.Sprintf("%s+meta", v.ctx.CurrentModel)
	server := v.ctx.ServerClient
	return func() tea.Msg {
		ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
		defer cancel()
		events, errs := server.GenerateStructured(ctx, model, query, nil)
		for {
			batch, err := readBatch(events, errs)
			if err != nil {
				return advisorResultMsg{err: err}
			}
			if len(batch) == 0 {
				return advisorResultMsg{err: errors.New("no suggestion came back")}
			}
			for _, e := range batch {
				if e.EventType == "meta_classification" {
					strategy, _ := e.Data["selected_strategy"].(string)
					reason, _ := e.Data["reasoning"].(string)
					return advisorResultMsg{strategy: strategy, reason: reason}
				}
			}
		}
	}
}

// handleAdvisorKey handles key events when the advisor overlay is visible.
func (v *ChatView) handleAdvisorKey(msg tea.KeyPressMsg) (app.View, tea.Cmd) {
	switch {
	case key.Matches(msg, v.keys.Enter):
		if id := v.advisor.recommendedID; id != "" {
			v.useAgent(id) // the question stays in the input
		}
		v.advisor.active = false
	case key.Matches(msg, v.keys.Escape):
		v.advisor.active = false
	}
	return v, nil
}

// renderAdvisorOverlay renders the strategy advisor popup box.
func (v *ChatView) renderAdvisorOverlay() string {
	width := min(56, v.width-8)
	lines := []string{ui.FaintStyle.Render("Suggested strategy"), ""}
	switch {
	case v.advisor.loading:
		lines = append(lines, ui.QuietStyle.Render("Reading your question..."))
	case v.advisor.err != "":
		lines = append(lines, ui.Markdown(v.advisor.err, width, ui.ErrorStyle)...)
		lines = append(lines, "", ui.Hints(width, "esc", "close"))
	default:
		id := v.advisor.recommendedID
		lines = append(lines, ui.AccentStyle.Render(agentName(v.ctx, id))+"  "+ui.QuietStyle.Render(ui.Summary(id)), "")
		lines = append(lines, ui.MarkdownBlock(v.advisor.reason, width, ui.TextStyle)...)
		lines = append(lines, "", ui.Hints(width, "enter", "use it", "esc", "keep "+agentName(v.ctx, v.currentAgent)))
	}
	return ui.ModalStyle.Render(ui.Fit(strings.Join(lines, "\n"), width, len(lines)))
}
