package views

import (
	"encoding/json"
	"fmt"
	"sort"
	"strings"

	"agent-reasoning-tui/internal/app"
	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/ui"
	"agent-reasoning-tui/internal/viz"

	"charm.land/bubbles/v2/key"
	tea "charm.land/bubbletea/v2"
)

// DebugPhase tracks the lifecycle of a debug session.
type DebugPhase int

const (
	DebugInput    DebugPhase = iota // User types query
	DebugStepping                   // Paused on a finished step
	DebugRunning                    // Receiving events
	DebugComplete                   // Session finished
)

// Messages for async operations. They carry the session they belong to, so a late
// reply from an abandoned session is ignored.
type (
	debugStartedMsg struct {
		sessionID string
		err       error
	}
	debugEventMsg struct {
		sessionID string
		event     *client.StructuredEvent
		done      bool
		err       error
	}
)

// debugStep is one unit of reasoning: the event that opened it (a thought, a tree node,
// a sample) and everything streamed until the next one opens.
type debugStep struct {
	events []client.StructuredEvent
	opened bool
}

// DebugView is the step-through reasoning debugger.
type DebugView struct {
	ctx    *app.Context
	prompt *ui.QueryForm

	visualizer  viz.Visualizer
	steps       []debugStep
	current     int                     // index of the step on screen
	pending     *client.StructuredEvent // opens the step after the last one
	runAll      bool                    // do not pause between steps
	sessionID   string
	phase       DebugPhase
	inspectMode bool // show raw JSON
	agentID     string
	query       string

	width  int
	height int

	statusMsg string
}

// DebugKeyMap defines keybindings for DebugView.
type DebugKeyMap struct {
	Next     key.Binding
	Continue key.Binding
	Back     key.Binding
	Inspect  key.Binding
	Quit     key.Binding
}

func defaultDebugKeyMap() DebugKeyMap {
	return DebugKeyMap{
		Next:     key.NewBinding(key.WithKeys("n")),
		Continue: key.NewBinding(key.WithKeys("c")),
		Back:     key.NewBinding(key.WithKeys("b")),
		Inspect:  key.NewBinding(key.WithKeys("i")),
		Quit:     key.NewBinding(key.WithKeys("q", "esc")),
	}
}

// NewDebugView creates a new DebugView.
func NewDebugView(appCtx *app.Context) *DebugView {
	return &DebugView{
		ctx: appCtx,
		prompt: ui.NewQueryForm(
			"Query",
			"The strategy runs one step at a time and waits for you in between.",
			"Enter your query...",
		),
		phase: DebugInput,
	}
}

func (v *DebugView) ID() app.ViewID { return app.ViewDebug }

func (v *DebugView) Init() tea.Cmd {
	v.reset()
	v.phase = DebugInput
	v.statusMsg = ""
	v.inspectMode = false
	v.prompt.Reset()

	// Set by the chat screen's debug key.
	if query := v.ctx.PendingQuery; query != "" {
		v.ctx.PendingQuery = ""
		return v.startDebugSession(v.strategy(), query)
	}
	return v.prompt.Activate()
}

func (v *DebugView) reset() {
	v.steps, v.current, v.pending = nil, 0, nil
	v.sessionID, v.runAll = "", false
}

// strategy is the one chosen in the chat screen.
func (v *DebugView) strategy() string {
	if v.ctx.CurrentAgent == "" {
		return "cot"
	}
	return v.ctx.CurrentAgent
}

func (v *DebugView) SetSize(width, height int) {
	v.width = width
	v.height = height
	v.prompt.SetWidth(width - 4)
	if v.visualizer != nil {
		v.visualizer.SetSize(v.traceSize())
	}
}

func (v *DebugView) traceSize() (width, height int) {
	return max(20, v.width*3/5-2), ui.FrameBodyHeight(v.height) - 2
}

func (v *DebugView) Update(msg tea.Msg) (app.View, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.KeyPressMsg:
		if v.phase == DebugInput {
			// Only Esc leaves the prompt: the huh field owns the text, so "q" is an
			// ordinary character instead of quitting mid-query.
			if msg.String() == "esc" {
				return v, toChat
			}
			return v, v.pumpForm(msg)
		}
		return v, v.handleStepKey(msg)

	case debugStartedMsg:
		if msg.err != nil {
			v.statusMsg = fmt.Sprintf("Error: %v", msg.err)
			v.phase = DebugInput
			return v, v.prompt.Activate()
		}
		v.sessionID = msg.sessionID
		v.statusMsg = ""
		v.phase = DebugRunning
		return v, v.fetchEvent()

	case debugEventMsg:
		if msg.sessionID == "" || msg.sessionID != v.sessionID {
			return v, nil
		}
		return v, v.receive(msg)

	default:
		// huh reports a field transition (next field, next group) as an ordinary
		// message once the bubbletea runtime has run the command the field
		// returned, so the prompt has to receive those as well - not just the key
		// presses that produced them.
		return v, v.pumpForm(msg)
	}
}

// receive adds an event to the current step, or pauses when it opens the next one.
func (v *DebugView) receive(msg debugEventMsg) tea.Cmd {
	switch {
	case msg.err != nil:
		v.statusMsg = fmt.Sprintf("Error: %v", msg.err)
		v.phase, v.sessionID = DebugComplete, ""
		return nil
	case msg.done:
		v.phase, v.sessionID = DebugComplete, ""
		return nil
	}
	last := len(v.steps) - 1
	if opensStep(*msg.event) && last >= 0 && v.steps[last].opened {
		if !v.runAll {
			v.pending = msg.event
			v.phase = DebugStepping
			return nil
		}
		v.steps = append(v.steps, debugStep{})
	}
	v.add(*msg.event)
	return v.fetchEvent()
}

// opensStep reports whether an event begins a new unit of reasoning. Streamed text and
// updates belong to the unit that is already open.
func opensStep(e client.StructuredEvent) bool {
	switch e.EventType {
	case "text", "query", "phase":
		return false
	}
	return !e.IsUpdate
}

// add appends an event to the last step and shows it.
func (v *DebugView) add(e client.StructuredEvent) {
	if len(v.steps) == 0 {
		v.steps = append(v.steps, debugStep{})
	}
	step := &v.steps[len(v.steps)-1]
	step.events = append(step.events, e)
	step.opened = step.opened || opensStep(e)
	v.current = len(v.steps) - 1
	if v.visualizer != nil {
		v.visualizer.Update(e)
	}
}

// pumpForm routes a message to the query prompt and starts the debug session
// once a query is submitted. Both the key path and the runtime-message path go
// through here so the transition happens exactly once.
func (v *DebugView) pumpForm(msg tea.Msg) tea.Cmd {
	if v.phase != DebugInput {
		return nil
	}
	cmd := v.prompt.Update(msg)
	if v.prompt.Done() {
		query := v.prompt.Value()
		v.prompt.Reset()
		return tea.Batch(cmd, v.startDebugSession(v.strategy(), query))
	}
	if v.prompt.Aborted() {
		// huh owns ctrl+c while the prompt is focused; keep it as the app quit.
		return tea.Quit
	}
	return cmd
}

func (v *DebugView) handleStepKey(msg tea.KeyPressMsg) tea.Cmd {
	keys := defaultDebugKeyMap()
	switch {
	case key.Matches(msg, keys.Quit):
		if sid := v.sessionID; sid != "" {
			v.sessionID = ""
			go v.ctx.ServerClient.DebugCancel(sid) //nolint:errcheck
		}
		return toChat

	case key.Matches(msg, keys.Next):
		if v.current < len(v.steps)-1 {
			v.show(v.current + 1)
			return nil
		}
		return v.advance()

	case key.Matches(msg, keys.Continue):
		v.runAll = true
		v.show(len(v.steps) - 1)
		return v.advance()

	case key.Matches(msg, keys.Back):
		// Events keep arriving for the last step while it runs, so wait for it.
		if v.current > 0 && v.phase != DebugRunning {
			v.show(v.current - 1)
		}

	case key.Matches(msg, keys.Inspect):
		v.inspectMode = !v.inspectMode
	}
	return nil
}

// advance opens the next step and runs it until the one after it opens.
func (v *DebugView) advance() tea.Cmd {
	if v.phase != DebugStepping || v.pending == nil {
		return nil
	}
	v.phase = DebugRunning
	v.steps = append(v.steps, debugStep{})
	v.add(*v.pending)
	v.pending = nil
	return v.fetchEvent()
}

// show replays the run up to the given step.
func (v *DebugView) show(step int) {
	if step < 0 || step == v.current {
		return
	}
	v.current = step
	if v.visualizer == nil {
		return
	}
	v.visualizer.Reset()
	for _, s := range v.steps[:step+1] {
		for _, e := range s.events {
			v.visualizer.Update(e)
		}
	}
}

// startDebugSession initiates a debug session on the server.
func (v *DebugView) startDebugSession(agentID, query string) tea.Cmd {
	v.reset()
	v.agentID, v.query = agentID, query
	v.statusMsg = "Starting..."
	v.phase = DebugRunning
	w, h := v.traceSize()
	v.visualizer = viz.GetVisualizer(agentID, w, h)

	model := fmt.Sprintf("%s+%s", v.ctx.CurrentModel, agentID)
	params := v.ctx.AgentParams[agentID]
	return func() tea.Msg {
		sid, err := v.ctx.ServerClient.DebugStart(model, query, params)
		return debugStartedMsg{sessionID: sid, err: err}
	}
}

func (v *DebugView) fetchEvent() tea.Cmd {
	sid := v.sessionID
	return func() tea.Msg {
		event, done, err := v.ctx.ServerClient.DebugStep(sid)
		return debugEventMsg{sessionID: sid, event: event, done: done, err: err}
	}
}

// --- View rendering ---

func (v *DebugView) View() string {
	inner := v.width - 2
	title := ui.StrongStyle.Render("Debugger")
	if v.phase == DebugInput {
		body := "\n" + indent(v.prompt.View(), 2)
		if v.statusMsg != "" {
			body += "\n\n" + indent(ui.ErrorStyle.Render(v.statusMsg), 2)
		}
		return ui.Frame(v.width, v.height, title+"  "+ui.QuietStyle.Render("step through "+agentName(v.ctx, v.strategy())),
			ui.ModelName(v.ctx.CurrentModel, v.strategy()), body, ui.Hints(inner, "enter", "start", "esc", "back to chat"))
	}

	width, height := v.traceSize()
	left := ui.Fit(v.renderTrace(width, height), width, height)
	right := v.renderInspector(v.width-width-5, height)

	status := ui.AccentStyle.Render("● running")
	hints := []string{"b", "back", "i", "raw JSON", "q", "quit"}
	switch {
	case v.phase == DebugStepping:
		status = ui.AccentStyle.Render("‖ paused")
		hints = append([]string{"n", "next step", "c", "run to the end"}, hints...)
	case v.phase == DebugComplete:
		status = ui.SteelStyle.Render("✓ complete")
		hints = append([]string{"n", "next step"}, hints...)
	case !v.runAll:
		hints = append([]string{"c", "run to the end"}, hints[2:]...)
	}
	if v.statusMsg != "" {
		status = ui.ErrorStyle.Render(ui.Clip(v.statusMsg, 40))
		if v.sessionID == "" && v.phase == DebugRunning {
			status = ui.FaintStyle.Render(v.statusMsg)
		}
	}
	return ui.Frame(v.width, v.height,
		title+"  "+ui.QuietStyle.Render(ui.Clip(v.query, v.width-44)),
		ui.ModelName(v.ctx.CurrentModel, v.agentID),
		"\n"+indent(split(left, right, width, v.width-2, height), 1),
		ui.Spread(ui.Hints(inner-14, hints...), status, inner))
}

func (v *DebugView) renderTrace(width, height int) string {
	if v.visualizer != nil {
		return strings.Join(ui.Tail(strings.Split(v.visualizer.View(), "\n"), height), "\n")
	}
	var text strings.Builder
	for _, s := range v.steps[:min(len(v.steps), v.current+1)] {
		for _, e := range s.events {
			if e.EventType == "text" {
				content, _ := e.Data["content"].(string)
				text.WriteString(content)
			}
		}
	}
	return strings.Join(newest(text.String(), width, height, ui.TextStyle), "\n")
}

// renderInspector shows the state the strategy last reported in this step.
func (v *DebugView) renderInspector(width, height int) string {
	if len(v.steps) == 0 {
		return ui.FaintStyle.Render("Waiting for the first step...")
	}
	step := v.steps[v.current]
	state, tokens := step.events[0], 0
	for _, e := range step.events {
		if e.EventType == "text" {
			tokens++
		} else {
			state = e
		}
	}
	heading := fmt.Sprintf("Step %d", v.current+1)
	if v.phase == DebugComplete || v.current < len(v.steps)-1 {
		heading += fmt.Sprintf(" of %d", len(v.steps))
	}
	lines := []string{
		ui.Spread(ui.StrongStyle.Render(heading), ui.FaintStyle.Render(fmt.Sprintf("%d text events", tokens)), width),
		ui.SteelStyle.Render(state.EventType), "",
	}
	if v.inspectMode {
		raw, _ := json.MarshalIndent(map[string]any{
			"event_type": state.EventType, "is_update": state.IsUpdate, "data": state.Data,
		}, "", "  ")
		for _, line := range strings.Split(string(raw), "\n") {
			lines = append(lines, ui.QuietStyle.Render(ui.Clip(line, width)))
		}
		return ui.Fit(strings.Join(lines, "\n"), width, height)
	}

	// Short values first, so a long text cannot push them off the panel.
	keys := sortedKeys(state.Data)
	sort.SliceStable(keys, func(i, j int) bool {
		return len(fmt.Sprint(state.Data[keys[i]])) < len(fmt.Sprint(state.Data[keys[j]]))
	})
	for _, k := range keys {
		value := state.Data[k]
		text := strings.TrimSpace(fmt.Sprint(value))
		if value == nil || text == "" || k == "icon" { // icons are for the CLI panels
			continue
		}
		if len(text) <= width-len(k)-2 && !strings.Contains(text, "\n") {
			lines = append(lines, ui.Spread(ui.FaintStyle.Render(k), ui.TextStyle.Render(text), width))
			continue
		}
		lines = append(lines, "", ui.FaintStyle.Render(k))
		lines = append(lines, ui.MarkdownBlock(text, width, ui.QuietStyle)...)
	}
	return ui.Fit(strings.Join(lines, "\n"), width, height)
}
