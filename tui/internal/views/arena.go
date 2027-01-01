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
)

// --- Arena-local message types ---

type arenaCellChunkMsg struct {
	agentID string
	events  []client.StructuredEvent
}

type arenaCellDoneMsg struct {
	agentID  string
	duration time.Duration
}

type arenaCellErrorMsg struct {
	agentID string
	err     error
}

type arenaSavedMsg struct{ err error }

// --- Status and phase types ---

type ArenaCellStatus int

const (
	CellWaiting ArenaCellStatus = iota
	CellRunning
	CellDone
	CellError
)

type ArenaPhase int

const (
	ArenaInput ArenaPhase = iota
	ArenaRacing
	ArenaSummary
)

// --- Cell type ---

type ArenaCell struct {
	AgentID   string
	AgentName string
	Status    ArenaCellStatus
	Content   strings.Builder
	Answer    string
	Tokens    int
	TPS       float64
	Duration  time.Duration
	StartTime time.Time
	Error     string
	rate      decodeRate

	eventChan <-chan client.StructuredEvent
	errChan   <-chan error
}

// add records streamed text and, once it is known, the answer.
func (c *ArenaCell) add(events []client.StructuredEvent) error {
	for _, e := range events {
		content, _ := e.Data["content"].(string)
		switch e.EventType {
		case "text":
			c.Content.WriteString(content)
			c.Tokens++
		case "final":
			c.Answer = viz.Conclusion(content)
		case "error":
			message, _ := e.Data["message"].(string)
			return errors.New(message)
		}
	}
	return nil
}

// --- View ---

// ArenaView runs every strategy on one question and ranks them as they finish.
type ArenaView struct {
	ctx      *app.Context
	cells    []*ArenaCell
	query    string
	prompt   *ui.QueryForm
	phase    ArenaPhase
	cancels  []context.CancelFunc
	finished []string // agent IDs in finish order
	saved    string   // result of the last save
	width    int
	height   int
	keys     KeyMap
}

func NewArenaView(appCtx *app.Context) *ArenaView {
	return &ArenaView{
		ctx: appCtx,
		prompt: ui.NewQueryForm(
			"Query",
			"Every strategy answers the same question at the same time.",
			"Enter your query...",
		),
		phase: ArenaInput,
		keys:  defaultKeyMap(),
	}
}

func (v *ArenaView) ID() app.ViewID { return app.ViewArena }

func (v *ArenaView) Init() tea.Cmd {
	v.phase = ArenaInput
	v.query = ""
	v.prompt.Reset()
	v.rebuildCells()
	return v.prompt.Activate()
}

func (v *ArenaView) SetSize(width, height int) {
	v.width = width
	v.height = height
	v.prompt.SetWidth(width - 4)
}

func (v *ArenaView) rebuildCells() {
	v.finished, v.cancels, v.saved = nil, nil, ""
	v.cells = nil
	for _, a := range agentList(v.ctx) {
		v.cells = append(v.cells, &ArenaCell{AgentID: a.ID, AgentName: a.Name})
	}
}

// --- Update ---

func (v *ArenaView) Update(msg tea.Msg) (app.View, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.KeyPressMsg:
		return v.handleKey(msg)

	case arenaCellChunkMsg:
		cell := v.findCell(msg.agentID)
		if cell == nil {
			return v, nil
		}
		shown := cell.Tokens
		if err := cell.add(msg.events); err != nil {
			cell.Status, cell.Error = CellError, err.Error()
			v.finish(msg.agentID)
			return v, nil
		}
		cell.TPS = cell.rate.add(cell.Tokens-shown, time.Now())
		return v, nextArenaChunk(cell)

	case arenaCellDoneMsg:
		if cell := v.findCell(msg.agentID); cell != nil {
			cell.Status = CellDone
			cell.Duration = msg.duration
		}
		v.finish(msg.agentID)

	case arenaCellErrorMsg:
		if cell := v.findCell(msg.agentID); cell != nil {
			cell.Status = CellError
			cell.Error = msg.err.Error()
		}
		v.finish(msg.agentID)

	case arenaSavedMsg:
		v.saved = "Saved to Sessions"
		if msg.err != nil {
			v.saved = "Not saved: " + msg.err.Error()
		}

	default:
		// huh reports a field transition (next field, next group) as an ordinary
		// message once the bubbletea runtime has run the command the field
		// returned, so those messages have to reach the prompt as well - not just
		// the key presses that produced them.
		return v, v.pumpForm(msg)
	}
	return v, nil
}

func (v *ArenaView) finish(agentID string) {
	v.finished = append(v.finished, agentID)
	if len(v.finished) >= len(v.cells) {
		v.phase = ArenaSummary
	}
}

// pumpForm routes a message to the query prompt and applies the result when the
// prompt finishes or is dismissed. Both the key path and the runtime-message
// path go through here so the transition happens exactly once.
func (v *ArenaView) pumpForm(msg tea.Msg) tea.Cmd {
	if v.phase != ArenaInput {
		return nil
	}
	cmd := v.prompt.Update(msg)
	if v.prompt.Done() {
		v.query = v.prompt.Value()
		v.prompt.Reset()
		return tea.Batch(cmd, v.startRace(v.query))
	}
	if v.prompt.Aborted() {
		// huh swallows ctrl+c as its own abort binding, so forward it to the
		// application quit the README documents rather than silently eating it.
		return tea.Quit
	}
	return cmd
}

func (v *ArenaView) handleKey(msg tea.KeyPressMsg) (app.View, tea.Cmd) {
	// Esc stays bound to "back to chat" rather than being handed to huh,
	// which only binds ctrl+c. See README keybindings.
	if key.Matches(msg, v.keys.Escape) {
		v.cancelAll()
		return v, toChat
	}
	switch v.phase {
	case ArenaInput:
		return v, v.pumpForm(msg)

	case ArenaRacing:
		if key.Matches(msg, v.keys.Quit) {
			v.cancelAll()
			return v, toChat
		}

	case ArenaSummary:
		switch {
		case key.Matches(msg, v.keys.Enter):
			v.rebuildCells()
			return v, v.startRace(v.query)
		case msg.String() == "s" && v.saved == "":
			return v, v.save()
		}
	}
	return v, nil
}

// --- Racing logic ---

func (v *ArenaView) startRace(query string) tea.Cmd {
	v.phase = ArenaRacing
	var cmds []tea.Cmd
	for _, cell := range v.cells {
		ctx, cancel := context.WithCancel(context.Background())
		v.cancels = append(v.cancels, cancel)

		cell.Status = CellRunning
		cell.StartTime = time.Now()
		model := fmt.Sprintf("%s+%s", v.ctx.CurrentModel, cell.AgentID)
		cell.eventChan, cell.errChan = v.ctx.ServerClient.GenerateStructured(ctx, model, query, v.ctx.AgentParams[cell.AgentID])
		cmds = append(cmds, nextArenaChunk(cell))
	}
	return tea.Batch(cmds...)
}

func nextArenaChunk(cell *ArenaCell) tea.Cmd {
	id, events, errs, start := cell.AgentID, cell.eventChan, cell.errChan, cell.StartTime
	return func() tea.Msg {
		batch, err := readBatch(events, errs)
		switch {
		case err != nil:
			return arenaCellErrorMsg{agentID: id, err: err}
		case len(batch) == 0:
			return arenaCellDoneMsg{agentID: id, duration: time.Since(start)}
		}
		return arenaCellChunkMsg{agentID: id, events: batch}
	}
}

func (v *ArenaView) cancelAll() {
	for _, cancel := range v.cancels {
		cancel()
	}
	v.cancels = nil
}

func (v *ArenaView) findCell(agentID string) *ArenaCell {
	for _, c := range v.cells {
		if c.AgentID == agentID {
			return c
		}
	}
	return nil
}

// ranking lists the cells that have ended, first to finish first.
func (v *ArenaView) ranking() []*ArenaCell {
	cells := make([]*ArenaCell, 0, len(v.finished))
	for _, id := range v.finished {
		if c := v.findCell(id); c != nil {
			cells = append(cells, c)
		}
	}
	return cells
}

// save stores the run as a session, where it can be read again and exported.
func (v *ArenaView) save() tea.Cmd {
	store := v.ctx.SessionStore
	if store == nil {
		return nil
	}
	record := session.Session{
		ID: session.GenerateID("arena"), Type: session.TypeArena,
		Model: v.ctx.CurrentModel, Strategy: "arena", Query: v.query,
	}
	var table strings.Builder
	table.WriteString("| Rank | Strategy | Time | Tokens | Answer |\n|---|---|---|---|---|\n")
	for i, c := range v.ranking() {
		answer := c.Answer
		if c.Error != "" {
			answer = "Error: " + c.Error
		}
		fmt.Fprintf(&table, "| %d | %s | %.1fs | %d | %s |\n",
			i+1, c.AgentName, c.Duration.Seconds(), c.Tokens, strings.ReplaceAll(answer, "|", "\\|"))
		record.ArenaResults = append(record.ArenaResults, session.ArenaResult{
			AgentID: c.AgentID, AgentName: c.AgentName, Response: c.Answer,
			Duration: c.Duration.Seconds(), Tokens: c.Tokens, TPS: c.TPS, Error: c.Error,
		})
		record.Metrics.TokenCount += c.Tokens
		record.Metrics.TotalMS = max(record.Metrics.TotalMS, float64(c.Duration.Milliseconds()))
	}
	record.Response = table.String()
	return func() tea.Msg { return arenaSavedMsg{err: store.Save(record)} }
}

// --- View rendering ---

func (v *ArenaView) View() string {
	bodyH := ui.FrameBodyHeight(v.height)
	title := ui.StrongStyle.Render("Arena")
	model := ui.ModelName(v.ctx.CurrentModel, "")
	inner := v.width - 2

	switch v.phase {
	case ArenaRacing:
		title += "  " + ui.QuietStyle.Render(ui.Clip(v.query, v.width-40))
		right := ui.FaintStyle.Render(fmt.Sprintf("%d of %d finished", len(v.finished), len(v.cells)))
		return ui.Frame(v.width, v.height, title, right, v.renderGrid(bodyH), ui.Hints(inner, "esc", "stop and go back"))

	case ArenaSummary:
		title += "  " + ui.QuietStyle.Render(ui.Clip(v.query, v.width-40))
		footer := ui.Spread(ui.Hints(inner, "enter", "run again", "s", "save", "esc", "back to chat"),
			ui.AccentStyle.Render(v.saved), inner)
		return ui.Frame(v.width, v.height, title, model, v.renderSummary(), footer)
	}

	var names []string
	for _, c := range v.cells {
		if c.AgentID != "standard" {
			names = append(names, c.AgentName)
		}
	}
	field := ui.QuietStyle.Render(fmt.Sprintf("%d strategies and a direct answer will run", len(names))) + "\n" +
		strings.Join(ui.Markdown(strings.Join(names, ", "), max(10, v.width-4), ui.FaintStyle), "\n")
	return ui.Frame(v.width, v.height, title, model,
		"\n"+indent(v.prompt.View()+"\n\n"+field, 2), ui.Hints(inner, "enter", "start", "esc", "back to chat"))
}

func (v *ArenaView) columns() int {
	switch {
	case v.width >= 180:
		return 6
	case v.width >= 120:
		return 4
	}
	return 3
}

// renderGrid fills the body with one cell per strategy. The cells left over in the last
// row hold the standings.
func (v *ArenaView) renderGrid(height int) string {
	cols := v.columns()
	rows := (len(v.cells) + cols - 1) / cols
	width := (v.width - 2 - 3*(cols-1)) / cols
	divider := ui.LineStyle.Render(" │ ")

	// The last row needs no rule under it, so count one line more than the body has.
	ruled := (height+1)/rows >= 5
	if ruled {
		height++
	}

	var lines []string
	for r := range rows {
		textH := (height*(r+1))/rows - (height*r)/rows
		if ruled {
			textH--
		}
		blocks := make([][]string, cols)
		for c := range cols {
			content := ""
			if i := r*cols + c; i < len(v.cells) {
				content = renderCell(v.cells[i], width, textH)
			} else if i == len(v.cells) {
				content = v.renderStandings(width, textH)
			}
			blocks[c] = strings.Split(ui.Fit(content, width, textH), "\n")
		}
		for l := range textH {
			parts := make([]string, cols)
			for c := range cols {
				parts[c] = blocks[c][l]
			}
			lines = append(lines, " "+strings.Join(parts, divider))
		}
		if ruled && r < rows-1 {
			bars := make([]string, cols)
			for c := range cols {
				bars[c] = strings.Repeat("─", width)
			}
			lines = append(lines, ui.LineStyle.Render(" "+strings.Join(bars, "─┼─")))
		}
	}
	return strings.Join(lines, "\n")
}

func renderCell(cell *ArenaCell, width, height int) string {
	icon, name, text := "○", ui.QuietStyle, ui.QuietStyle
	stats := ui.FaintStyle.Render("queued")
	body := newest(cell.Content.String(), width, height-1, text)
	switch {
	case cell.Status == CellRunning && cell.Tokens > 0:
		icon, name = "●", ui.AccentStyle
		stats = ui.FaintStyle.Render(fmt.Sprintf("%d tok", cell.Tokens))
	case cell.Status == CellDone:
		icon, name = "✓", ui.SteelStyle
		stats = ui.SteelStyle.Render(fmt.Sprintf("%.1fs", cell.Duration.Seconds()))
		body = ui.Markdown(cell.Answer, width, ui.TextStyle)
		if last := height - 2; last >= 0 && len(body) > last+1 {
			body[last] = ui.Clip(body[last]+" …", width)
		}
	case cell.Status == CellError:
		icon, name, stats = "✗", ui.ErrorStyle, ""
		body = ui.Markdown(cell.Error, width, ui.ErrorStyle)
	}
	label := ui.ShortName(cell.AgentID, cell.AgentName)
	return ui.Spread(name.Render(icon+" "+label), stats, width) + "\n" + strings.Join(body, "\n")
}

func (v *ArenaView) renderStandings(width, height int) string {
	ranking := v.ranking()
	if len(ranking) == 0 {
		return ui.FaintStyle.Render("Finish order") + "\n" + ui.FaintStyle.Render("No answer yet")
	}
	lines := []string{ui.FaintStyle.Render("Finish order")}
	for i, c := range ranking[max(0, len(ranking)-height+1):] {
		place := max(0, len(ranking)-height+1) + i + 1
		lines = append(lines, ui.Spread(
			ui.QuietStyle.Render(fmt.Sprintf("%2d %s", place, ui.ShortName(c.AgentID, c.AgentName))),
			ui.FaintStyle.Render(fmt.Sprintf("%.1fs", c.Duration.Seconds())), width))
	}
	return strings.Join(lines, "\n")
}

// renderSummary ranks the strategies by finish time and shows what each one answered.
func (v *ArenaView) renderSummary() string {
	ranking := v.ranking()
	slowest := 0.0
	for _, c := range ranking {
		slowest = max(slowest, c.Duration.Seconds())
	}
	bar := 0
	if v.width >= 110 {
		bar = 14
	}
	left := func(rank, name string) string { return fmt.Sprintf(" %3s  %-16s  ", rank, name) }
	right := func(duration, tokens, rate string) string {
		return fmt.Sprintf("%7s  %6s  %6s  ", duration, tokens, rate)
	}
	head := left("#", "Strategy") + strings.Repeat(" ", bar) + right("Time", "Tokens", "Tok/s")
	answerW := max(8, v.width-len(head)-1)
	lines := []string{ui.FaintStyle.Render(head + "Answer"), ui.Rule(v.width)}
	for i, c := range ranking {
		style, meter := ui.QuietStyle, ui.SteelStyle
		if i == 0 {
			style, meter = ui.AccentStyle, ui.AccentStyle
		}
		answer := ui.TextStyle.Render(ui.Clip(c.Answer, answerW))
		if c.Status == CellError {
			answer = ui.ErrorStyle.Render(ui.Clip(c.Error, answerW))
		}
		seconds := c.Duration.Seconds()
		lines = append(lines, style.Render(left(fmt.Sprint(i+1), ui.ShortName(c.AgentID, c.AgentName)))+
			ui.Meter(seconds/max(slowest, 0.001), bar, meter)+
			style.Render(right(fmt.Sprintf("%.1fs", seconds), fmt.Sprint(c.Tokens), fmt.Sprintf("%.1f", c.TPS)))+answer)
	}
	return strings.Join(lines, "\n")
}
