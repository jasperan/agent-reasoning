package views

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"time"

	"agent-reasoning-tui/internal/app"
	"agent-reasoning-tui/internal/client"
	"agent-reasoning-tui/internal/huhstyle"
	"agent-reasoning-tui/internal/ui"

	"charm.land/bubbles/v2/key"
	tea "charm.land/bubbletea/v2"
	"charm.land/huh/v2"
)

// --- Duel-local message types ---

type duelChunkMsg struct {
	side    int // 0 = left, 1 = right
	content string
	tokens  int
}

type duelDoneMsg struct {
	side     int
	duration time.Duration
}

type duelErrorMsg struct {
	side int
	err  error
}

type duelJudgeChunkMsg struct{ content string }
type duelJudgeDoneMsg struct{}
type duelJudgeErrorMsg struct{ err error }

// --- Phase type ---

type DuelPhase int

const (
	DuelSelection DuelPhase = iota
	DuelInput
	DuelRacing
	DuelResults
)

// --- Side state ---

type duelSide struct {
	agentID   string
	agentName string
	content   strings.Builder
	tokens    int
	tps       float64
	ttft      time.Duration
	duration  time.Duration
	startTime time.Time
	done      bool
	err       string

	respChan <-chan client.GenerateResponse
	errChan  <-chan error
	cancel   context.CancelFunc
}

// --- View ---

// DuelView runs two strategies on one question, side by side.
type DuelView struct {
	ctx    *app.Context
	phase  DuelPhase
	prompt *ui.QueryForm
	query  string
	width  int
	height int
	keys   KeyMap

	// Agent selection
	agents   []ui.Agent
	pair     *huh.Form // two Selects: left and right combatant
	left     *duelSide
	right    *duelSide
	leftIdx  int // index into agents, bound to the left Select
	rightIdx int // index into agents, bound to the right Select

	// Judge
	judgeContent strings.Builder
	judgeRunning bool
	judgeDone    bool
	judgeCancel  context.CancelFunc
	judgeRespCh  <-chan client.GenerateResponse
	judgeErrCh   <-chan error
}

func NewDuelView(appCtx *app.Context) *DuelView {
	v := &DuelView{
		ctx: appCtx,
		prompt: ui.NewQueryForm(
			"Query",
			"Both strategies answer this; the model can then judge the two answers.",
			"Enter your query...",
		),
		phase: DuelSelection,
		keys:  defaultKeyMap(),
		left:  &duelSide{},
		right: &duelSide{},
	}
	v.agents = agentList(appCtx)
	v.buildPairForm()
	return v
}

// buildPairForm rebuilds the two-agent picker for the current agent list.
//
// Options are resolved eagerly into a static slice on purpose: huh's accessible
// mode reads the option list synchronously and never runs an OptionsFunc, so a
// lazy option source would render an empty list for screen-reader users.
func (v *DuelView) buildPairForm() {
	opts := make([]huh.Option[int], 0, len(v.agents))
	for i, a := range v.agents {
		opts = append(opts, huh.NewOption(a.Name, i))
	}

	v.leftIdx = 0
	v.rightIdx = 0
	if len(v.agents) > 1 {
		v.rightIdx = 1
	}

	v.pair = huh.NewForm(
		huh.NewGroup(
			huh.NewSelect[int]().
				Key("left").
				Title("Left agent").
				Options(opts...).
				Value(&v.leftIdx),
		),
		huh.NewGroup(
			huh.NewSelect[int]().
				Key("right").
				Title("Right agent").
				Options(opts...).
				Value(&v.rightIdx).
				Validate(func(right int) error {
					if right == v.leftIdx {
						return errors.New("pick a different agent than the left side")
					}
					return nil
				}),
		),
	).
		WithLayout(huh.LayoutColumns(2)).
		WithShowHelp(false).
		WithTheme(huh.ThemeFunc(huhstyle.Theme)).
		WithAccessible(huhstyle.Accessible())
	v.sizePair()
}

// formWidth keeps the forms inside the view with a margin.
func (v *DuelView) formWidth() int { return max(20, v.width-4) }

func (v *DuelView) sizePair() {
	v.pair.WithWidth(min(90, v.formWidth()))
	if v.height > 0 {
		v.pair.WithHeight(max(5, min(len(v.agents)+3, ui.FrameBodyHeight(v.height)-1)))
	}
}

func (v *DuelView) updatePair(msg tea.Msg) tea.Cmd {
	model, cmd := v.pair.Update(msg)
	if f, ok := model.(*huh.Form); ok {
		v.pair = f
	}
	return cmd
}

func (v *DuelView) ID() app.ViewID { return app.ViewDuel }

func (v *DuelView) Init() tea.Cmd {
	v.phase = DuelSelection
	v.query = ""
	v.left, v.right = &duelSide{}, &duelSide{}
	v.resetJudge()
	v.prompt.Reset()
	// Refresh agent list in case ctx.Agents was populated after construction.
	v.agents = agentList(v.ctx)
	v.buildPairForm()
	return v.pair.Init()
}

func (v *DuelView) SetSize(width, height int) {
	v.width = width
	v.height = height
	v.prompt.SetWidth(v.formWidth())
	v.sizePair()
}

// --- Update ---

func (v *DuelView) Update(msg tea.Msg) (app.View, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.KeyPressMsg:
		return v.handleKey(msg)

	case duelChunkMsg:
		side := v.side(msg.side)
		side.content.WriteString(msg.content)
		side.tokens += msg.tokens
		elapsed := time.Since(side.startTime)
		if side.ttft == 0 {
			side.ttft = elapsed
		}
		if elapsed > 0 {
			side.tps = float64(side.tokens) / elapsed.Seconds()
		}
		return v, v.nextDuelChunk(msg.side)

	case duelDoneMsg:
		side := v.side(msg.side)
		side.duration = msg.duration
		if s := msg.duration.Seconds(); s > 0 {
			side.tps = float64(side.tokens) / s
		}
		v.finish(side)

	case duelErrorMsg:
		side := v.side(msg.side)
		side.err = msg.err.Error()
		v.finish(side)

	case duelJudgeChunkMsg:
		v.judgeContent.WriteString(msg.content)
		return v, v.nextJudgeChunk()

	case duelJudgeDoneMsg:
		v.judgeRunning, v.judgeDone = false, true

	case duelJudgeErrorMsg:
		v.judgeRunning, v.judgeDone = false, true
		v.judgeContent.WriteString(fmt.Sprintf("\n[Judge error: %v]", msg.err))

	case app.ServerConnectedMsg, app.ServerDisconnectedMsg:
		// no-op

	default:
		// huh reports a field transition (next field, next group) as an ordinary
		// message once the bubbletea runtime has run the command the field
		// returned, so those messages have to reach the active form as well - not
		// just the key presses that produced them.
		return v, v.pumpForm(msg)
	}
	return v, nil
}

func (v *DuelView) finish(side *duelSide) {
	side.done = true
	if v.left.done && v.right.done {
		v.phase = DuelResults
	}
}

// pumpForm routes a message to whichever form is showing and applies the result
// when a form finishes or is dismissed. Both the key path and the
// runtime-message path go through here so each transition happens exactly once.
func (v *DuelView) pumpForm(msg tea.Msg) tea.Cmd {
	switch v.phase {
	case DuelSelection:
		cmd := v.updatePair(msg)
		if v.pair.State == huh.StateCompleted {
			v.startFromSelection()
			v.phase = DuelInput
			return tea.Sequence(cmd, v.prompt.Activate())
		}
		if v.pair.State == huh.StateAborted {
			// huh owns ctrl+c while a form is focused; keep the documented quit.
			return tea.Quit
		}
		return cmd

	case DuelInput:
		return v.applyPromptResult(v.prompt.Update(msg))
	}
	return nil
}

// applyPromptResult turns a finished query prompt into a duel run.
func (v *DuelView) applyPromptResult(cmd tea.Cmd) tea.Cmd {
	if v.prompt.Done() {
		v.query = v.prompt.Value()
		v.prompt.Reset()
		return tea.Batch(cmd, v.startDuel())
	}
	if v.prompt.Aborted() {
		return tea.Quit
	}
	return cmd
}

func (v *DuelView) handleKey(msg tea.KeyPressMsg) (app.View, tea.Cmd) {
	escape := key.Matches(msg, v.keys.Escape)
	switch v.phase {
	case DuelSelection:
		if escape {
			return v, toChat
		}
		return v, v.pumpForm(msg)

	case DuelInput:
		if escape {
			v.phase = DuelSelection
			v.buildPairForm()
			return v, v.pair.Init()
		}
		return v, v.pumpForm(msg)

	case DuelRacing:
		if escape || key.Matches(msg, v.keys.Quit) {
			v.cancelAll()
			return v, toChat
		}

	case DuelResults:
		switch {
		case escape:
			v.cancelAll()
			return v, toChat
		case msg.String() == "j" && !v.judgeRunning && !v.judgeDone:
			return v, v.startJudge()
		case key.Matches(msg, v.keys.Enter):
			v.cancelAll()
			return v, v.startDuel()
		}
	}
	return v, nil
}

// startFromSelection copies the chosen agents into the racing sides.
func (v *DuelView) startFromSelection() {
	l, r := v.agents[v.leftIdx], v.agents[v.rightIdx]
	v.left = &duelSide{agentID: l.ID, agentName: l.Name}
	v.right = &duelSide{agentID: r.ID, agentName: r.Name}
}

func (v *DuelView) side(side int) *duelSide {
	if side == 0 {
		return v.left
	}
	return v.right
}

// --- Streaming ---

func (v *DuelView) startDuel() tea.Cmd {
	v.phase = DuelRacing
	v.resetJudge()
	for i := range 2 {
		old := v.side(i)
		ctx, cancel := context.WithCancel(context.Background())
		side := &duelSide{agentID: old.agentID, agentName: old.agentName, startTime: time.Now(), cancel: cancel}
		model := fmt.Sprintf("%s+%s", v.ctx.CurrentModel, side.agentID)
		side.respChan, side.errChan = v.ctx.ServerClient.GenerateWithParams(ctx, model, v.query, v.ctx.AgentParams[side.agentID])
		if i == 0 {
			v.left = side
		} else {
			v.right = side
		}
	}
	return tea.Batch(v.nextDuelChunk(0), v.nextDuelChunk(1))
}

func (v *DuelView) nextDuelChunk(side int) tea.Cmd {
	s := v.side(side)
	resp, errs, start := s.respChan, s.errChan, s.startTime
	return func() tea.Msg {
		text, tokens, done, err := readText(resp, errs)
		switch {
		case err != nil:
			return duelErrorMsg{side: side, err: err}
		case done:
			return duelDoneMsg{side: side, duration: time.Since(start)}
		}
		return duelChunkMsg{side: side, content: text, tokens: tokens}
	}
}

func (v *DuelView) cancelAll() {
	for _, cancel := range []context.CancelFunc{v.left.cancel, v.right.cancel, v.judgeCancel} {
		if cancel != nil {
			cancel()
		}
	}
}

// --- LLM Judge ---

func (v *DuelView) resetJudge() {
	v.judgeContent.Reset()
	v.judgeRunning, v.judgeDone = false, false
}

func (v *DuelView) startJudge() tea.Cmd {
	v.resetJudge()
	v.judgeRunning = true

	prompt := fmt.Sprintf(
		"Compare these two responses to: '%s'\n\nResponse A (%s):\n%s\n\nResponse B (%s):\n%s\n\nWhich is better and why? Be brief.",
		v.query,
		v.left.agentName, v.left.content.String(),
		v.right.agentName, v.right.content.String(),
	)

	ctx, cancel := context.WithCancel(context.Background())
	v.judgeCancel = cancel

	// Use standard model (no strategy) for judge
	v.judgeRespCh, v.judgeErrCh = v.ctx.ServerClient.Generate(ctx, v.ctx.CurrentModel, prompt)
	return v.nextJudgeChunk()
}

func (v *DuelView) nextJudgeChunk() tea.Cmd {
	resp, errs := v.judgeRespCh, v.judgeErrCh
	return func() tea.Msg {
		text, _, done, err := readText(resp, errs)
		switch {
		case err != nil:
			return duelJudgeErrorMsg{err: err}
		case done:
			return duelJudgeDoneMsg{}
		}
		return duelJudgeChunkMsg{content: text}
	}
}

// --- View rendering ---

func (v *DuelView) View() string {
	inner := v.width - 2
	title := ui.StrongStyle.Render("Head-to-Head")
	model := ui.ModelName(v.ctx.CurrentModel, "")
	versus := "  " + ui.QuietStyle.Render(v.left.agentName+" vs "+v.right.agentName)

	switch v.phase {
	case DuelSelection:
		return ui.Frame(v.width, v.height, title+"  "+ui.QuietStyle.Render("pick two strategies"), model,
			"\n"+indent(v.pair.View(), 2),
			ui.Hints(inner, "↑/↓", "choose", "enter", "next", "shift+tab", "left side", "esc", "back to chat"))

	case DuelInput:
		return ui.Frame(v.width, v.height, title+versus, model, "\n"+indent(v.prompt.View(), 2),
			ui.Hints(inner, "enter", "start", "esc", "pick again"))
	}

	title += "  " + ui.QuietStyle.Render(ui.Clip(v.query, v.width-40))
	height := ui.FrameBodyHeight(v.height)
	if v.phase == DuelRacing {
		return ui.Frame(v.width, v.height, title, model, v.renderSides(height), ui.Hints(inner, "esc", "stop and go back"))
	}

	footer := ui.Hints(inner, "j", "let the model judge", "enter", "run again", "esc", "back to chat")
	if !v.judgeRunning && !v.judgeDone {
		return ui.Frame(v.width, v.height, title, model, v.renderSides(height), footer)
	}
	footer = ui.Hints(inner, "enter", "run again", "esc", "back to chat")
	judgeH := max(6, height*2/5)
	verdict := newest(v.judgeContent.String(), max(1, v.width-4), judgeH-2, ui.TextStyle)
	heading := ui.AccentStyle.Render("Verdict") + "  " + ui.FaintStyle.Render("by "+v.ctx.CurrentModel)
	if len(verdict) == 0 {
		verdict = []string{ui.FaintStyle.Render("Reading both answers...")}
	}
	return ui.Frame(v.width, v.height, title, model,
		v.renderSides(height-judgeH)+"\n"+ui.Rule(v.width)+"\n"+
			indent(heading+"\n"+strings.Join(verdict, "\n"), 1), footer)
}

func (v *DuelView) renderSides(height int) string {
	half := (v.width - 5) / 2
	return indent(split(renderSide(v.left, half, height), renderSide(v.right, half, height), half, v.width-2, height), 1)
}

func renderSide(s *duelSide, width, height int) string {
	name, status := ui.AccentStyle, "● running"
	if s.done {
		name, status = ui.SteelStyle, fmt.Sprintf("✓ %.1fs", s.duration.Seconds())
	}
	body := newest(s.content.String(), width, height-4, ui.TextStyle)
	if s.err != "" {
		status = "✗ failed"
		body = ui.Markdown(s.err, width, ui.ErrorStyle)
	}
	stats := ui.FaintStyle.Render("waiting for the first token")
	if s.ttft > 0 {
		stats = ui.Stats(fmt.Sprintf("%.2fs", s.ttft.Seconds()), "to first token",
			fmt.Sprint(s.tokens), "tokens", fmt.Sprintf("%.1f", s.tps), "tok/s")
	}
	head := ui.Spread(name.Render(s.agentName), name.Render(status), width)
	return ui.Fit(head+"\n\n"+strings.Join(body, "\n"), width, height-2) + "\n\n" + ui.Clip(stats, width)
}
