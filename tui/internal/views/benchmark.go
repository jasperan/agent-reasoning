package views

import (
	"encoding/json"
	"fmt"
	"image/color"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"agent-reasoning-tui/internal/app"
	"agent-reasoning-tui/internal/ui"

	"charm.land/bubbles/v2/key"
	"charm.land/bubbles/v2/progress"
	"charm.land/bubbles/v2/table"
	tea "charm.land/bubbletea/v2"
	"charm.land/lipgloss/v2"
)

// BenchmarkTab identifies which tab is active.
type BenchmarkTab int

const (
	TabReasoning BenchmarkTab = iota
	TabAccuracy
	TabSpeed
	TabCompare
)

// SpeedResult maps one row from ollama_results.json.
type SpeedResult struct {
	Model      string  `json:"model"`
	TTFT_MS    float64 `json:"ttft_ms"`
	LatencyMS  float64 `json:"latency_ms"`
	OutputToks int     `json:"output_tokens"`
	TPS        float64 `json:"tps"`
}

// AccuracyEntry maps one row from accuracy_full_*.json.
type AccuracyEntry struct {
	Dataset  string `json:"dataset"`
	Strategy string `json:"strategy"`
	Correct  bool   `json:"correct"`
}

// AccuracyFile is the top-level wrapper of the accuracy JSON files.
type AccuracyFile struct {
	Model   string          `json:"model"`
	Results []AccuracyEntry `json:"results"`
}

// OCIResult maps one row from oci_results.json / oci_benchmark_results.json.
type OCIResult struct {
	Model       string  `json:"model"`
	DisplayName string  `json:"display_name"`
	TTFT_MS     float64 `json:"ttft_ms"`
	LatencyMS   float64 `json:"latency_ms"`
	OutputToks  int     `json:"output_tokens"`
	TPS         float64 `json:"tps"`
	CostEst     float64 `json:"cost_estimate"`
	Error       *string `json:"error"`
}

// OCIFile is the top-level wrapper of oci_results.json.
type OCIFile struct {
	Results []OCIResult `json:"results"`
}

// BenchmarkView is a 4-tab dashboard reading JSON files directly.
type BenchmarkView struct {
	ctx    *app.Context
	tab    BenchmarkTab
	width  int
	height int
	keys   KeyMap

	speedData    []SpeedResult
	accuracyData []AccuracyEntry
	ociData      []OCIResult

	accuracyFile string
}

func NewBenchmarkView(appCtx *app.Context) *BenchmarkView {
	return &BenchmarkView{
		ctx:  appCtx,
		tab:  TabReasoning,
		keys: defaultKeyMap(),
	}
}

func (v *BenchmarkView) ID() app.ViewID { return app.ViewBenchmark }

func (v *BenchmarkView) Init() tea.Cmd {
	v.loadData()
	return nil
}

func (v *BenchmarkView) SetSize(width, height int) {
	v.width = width
	v.height = height
}

func (v *BenchmarkView) Update(msg tea.Msg) (app.View, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.KeyPressMsg:
		return v.handleKey(msg)
	}
	return v, nil
}

func (v *BenchmarkView) handleKey(msg tea.KeyPressMsg) (app.View, tea.Cmd) {
	switch {
	case key.Matches(msg, v.keys.Escape):
		return v, toChat

	case msg.String() == "1":
		v.tab = TabReasoning
	case msg.String() == "2":
		v.tab = TabAccuracy
	case msg.String() == "3":
		v.tab = TabSpeed
	case msg.String() == "4":
		v.tab = TabCompare

	case msg.String() == "h":
		if v.tab > TabReasoning {
			v.tab--
		}
	case msg.String() == "l":
		if v.tab < TabCompare {
			v.tab++
		}

	}
	return v, nil
}

func (v *BenchmarkView) View() string {
	height := ui.FrameBodyHeight(v.height) - 2
	return ui.Frame(v.width, v.height, ui.StrongStyle.Render("Benchmarks"), ui.FaintStyle.Render(v.sourceOf(v.tab)),
		v.renderTabs()+"\n"+ui.Rule(v.width)+"\n"+ui.Fit(v.renderContent(height), v.width, height),
		ui.Hints(v.width-2, "1-4", "switch tab", "h/l", "previous, next", "esc", "back to chat"))
}

// sourceOf names the result file behind a tab.
func (v *BenchmarkView) sourceOf(tab BenchmarkTab) string {
	if tab == TabReasoning || tab == TabAccuracy {
		return v.accuracyFile
	}
	return "ollama_results.json"
}

func (v *BenchmarkView) renderTabs() string {
	labels := []string{"Agent Reasoning", "Accuracy", "Inference Speed", "OCI vs Ollama"}
	var tabs string
	for i, label := range labels {
		style := ui.QuietStyle
		if BenchmarkTab(i) == v.tab {
			style = ui.AccentStyle
		}
		tabs += ui.FaintStyle.Render(fmt.Sprintf(" %d ", i+1)) + style.Render(label) + " "
	}
	return tabs
}

func (v *BenchmarkView) renderContent(height int) string {
	switch v.tab {
	case TabReasoning:
		return v.renderReasoning()
	case TabAccuracy:
		return v.renderAccuracy()
	case TabSpeed:
		return v.renderSpeed()
	case TabCompare:
		return v.renderCompare(height)
	}
	return ""
}

// tally counts correct answers.
type tally struct{ correct, total int }

func (t tally) percent() float64 {
	if t.total == 0 {
		return 0
	}
	return float64(t.correct) / float64(t.total) * 100
}

// --- Tab 1: Agent Reasoning ---

func (v *BenchmarkView) renderReasoning() string {
	if len(v.accuracyData) == 0 {
		return v.noDataMsg("No benchmark results found. Run benchmarks from CLI:\n  python agent_cli.py --benchmark")
	}
	type cell struct{ strategy, dataset string }
	counts := map[cell]tally{}
	datasets, strategies := map[string]bool{}, map[string]bool{}
	for _, e := range v.accuracyData {
		t := counts[cell{e.Strategy, e.Dataset}]
		t.total++
		if e.Correct {
			t.correct++
		}
		counts[cell{e.Strategy, e.Dataset}] = t
		datasets[e.Dataset], strategies[e.Strategy] = true, true
	}
	columns := sortedKeys(datasets)
	best := map[string]float64{}
	head := fmt.Sprintf("%-18s", "Strategy")
	for _, ds := range columns {
		head += fmt.Sprintf("  %-14s", ui.Clip(ds, 14))
		for strat := range strategies {
			best[ds] = max(best[ds], counts[cell{strat, ds}].percent())
		}
	}
	lines := []string{ui.FaintStyle.Render(head), ui.Rule(max(1, v.width-4))}
	for _, strat := range sortedKeys(strategies) {
		line := ui.QuietStyle.Render(fmt.Sprintf("%-18s", ui.Clip(strat, 18)))
		for _, ds := range columns {
			t := counts[cell{strat, ds}]
			if t.total == 0 {
				line += ui.FaintStyle.Render(fmt.Sprintf("  %-14s", "-"))
				continue
			}
			style := ui.TextStyle
			if t.percent() == best[ds] {
				style = ui.AccentStyle
			}
			line += "  " + style.Render(fmt.Sprintf("%-4s", fmt.Sprintf("%.0f%%", t.percent()))) + ui.FaintStyle.Render(fmt.Sprintf(" %-9s", fmt.Sprintf("%d/%d", t.correct, t.total)))
		}
		lines = append(lines, line)
	}
	lines = append(lines, "", ui.FaintStyle.Render("Amber marks the best result in each column."))
	return "\n" + indent(strings.Join(lines, "\n"), 2)
}

// --- Tab 2: Accuracy ---

// renderBar renders a progress bar using bubbles/progress.
//
// progress.WithColorFunc is used rather than progress.WithColors: WithColors
// interpolates between the supplied colours by fill fraction, which would draw a
// gradient these bars have never had. Every hand-rolled bar here picks ONE colour
// from a threshold, so the colour function ignores its arguments and returns it.
//
// WithoutPercentage is required because every caller already renders its own
// percentage on the same row; progress would otherwise append a second one.
// The fill characters are set explicitly because progress defaults to a half
// block for blending resolution, whereas these bars have always been █/░.
//
// The fraction is clamped at the top. progress does not clamp upward, and it
// reports only total/current, which are already sanitised. It DOES handle a
// negative or NaN fraction (both render as an empty bar), so no guard is needed
// there. It does NOT handle over-full correctly: measured, a fraction of +Inf
// renders an EMPTY bar, which is the wrong direction for a value above 1.
func renderBar(fraction float64, width int, colorFn func() color.Color) string {
	if fraction > 1 {
		fraction = 1
	}
	p := progress.New(
		progress.WithWidth(width),
		progress.WithFillCharacters(progress.DefaultFullCharFullBlock, progress.DefaultEmptyCharBlock),
		progress.WithoutPercentage(),
		progress.WithColorFunc(func(_, _ float64) color.Color { return colorFn() }),
	)
	// The empty track keeps the bar's own colour. progress defaults it to a fixed
	// grey, but the bars this replaces drew the FILLED and EMPTY characters in ONE
	// colour (lipgloss.NewStyle().Foreground(color).Render(full+empty)), so leaving
	// the default would silently change the appearance of every bar in this view.
	// There is no option for this field, so it is set directly.
	p.EmptyColor = colorFn()
	return p.ViewAs(fraction)
}

func (v *BenchmarkView) renderAccuracy() string {
	if len(v.accuracyData) == 0 {
		return v.noDataMsg("No accuracy data found.\n\nExpected: benchmarks/accuracy_full_*.json")
	}
	byStrategy := map[string]tally{}
	for _, e := range v.accuracyData {
		t := byStrategy[e.Strategy]
		t.total++
		if e.Correct {
			t.correct++
		}
		byStrategy[e.Strategy] = t
	}
	strategies := sortedKeys(byStrategy)
	sort.SliceStable(strategies, func(i, j int) bool {
		return byStrategy[strategies[i]].percent() > byStrategy[strategies[j]].percent()
	})

	barWidth := max(10, v.width-42)
	lines := []string{ui.StrongStyle.Render("Accuracy by strategy, all datasets together"), ""}
	for i, strat := range strategies {
		t := byStrategy[strat]
		style, tone := ui.QuietStyle, ui.ColorSecondary
		if i == 0 {
			style, tone = ui.AccentStyle, ui.ColorPrimary
		}
		lines = append(lines, style.Render(fmt.Sprintf("%-20s", ui.Clip(strat, 18)))+
			renderBar(t.percent()/100, barWidth, func() color.Color { return tone })+
			style.Render(fmt.Sprintf(" %3.0f%%", t.percent()))+ui.FaintStyle.Render(fmt.Sprintf("  %d/%d", t.correct, t.total)))
	}
	lines = v.spaced(lines, 2)
	return "\n" + indent(strings.Join(lines, "\n"), 2)
}

// spaced puts an empty row between the bars after the heading when the screen has room.
func (v *BenchmarkView) spaced(lines []string, heading int) []string {
	if 2*len(lines)+4 > ui.FrameBodyHeight(v.height) {
		return lines
	}
	out := lines[:heading:heading]
	for _, line := range lines[heading:] {
		out = append(out, line, "")
	}
	return out
}

// --- Tab 3: Inference Speed ---

func (v *BenchmarkView) renderSpeed() string {
	if len(v.speedData) == 0 {
		return v.noDataMsg("No speed data found.\n\nExpected: benchmarks/ollama_results.json")
	}
	type sums struct{ tps, latency, ttft, n float64 }
	byModel := map[string]sums{}
	for _, r := range v.speedData {
		s := byModel[r.Model]
		byModel[r.Model] = sums{s.tps + r.TPS, s.latency + r.LatencyMS, s.ttft + r.TTFT_MS, s.n + 1}
	}
	models := sortedKeys(byModel)
	rate := func(model string) float64 { return byModel[model].tps / byModel[model].n }
	sort.SliceStable(models, func(i, j int) bool { return rate(models[i]) > rate(models[j]) })

	barWidth := max(10, v.width-62)
	lines := []string{
		ui.StrongStyle.Render("Tokens per second, average of every run"), "",
		ui.FaintStyle.Render(fmt.Sprintf("%-22s%*s%9s%11s%13s", "Model", barWidth, "", "tok/s", "total ms", "first token")),
	}
	for i, model := range models {
		s := byModel[model]
		style, tone := ui.QuietStyle, ui.ColorSecondary
		if i == 0 {
			style, tone = ui.AccentStyle, ui.ColorPrimary
		}
		lines = append(lines, style.Render(fmt.Sprintf("%-22s", ui.Clip(model, 20)))+
			renderBar(rate(model)/max(1, rate(models[0])), barWidth, func() color.Color { return tone })+
			style.Render(fmt.Sprintf("%9.1f", rate(model)))+
			ui.QuietStyle.Render(fmt.Sprintf("%11.0f%11.0fms", s.latency/s.n, s.ttft/s.n)))
	}
	lines = v.spaced(lines, 3)
	return "\n" + indent(strings.Join(lines, "\n"), 2)
}

// --- Tab 4: OCI vs Ollama ---

func (v *BenchmarkView) renderCompare(height int) string {
	if len(v.ociData) == 0 || len(v.speedData) == 0 {
		if len(v.ociData) == 0 && len(v.speedData) == 0 {
			return v.noDataMsg("No OCI or Ollama data found.\n\nExpected: benchmarks/oci_results.json and benchmarks/ollama_results.json")
		}
		if len(v.ociData) == 0 {
			return v.noDataMsg("No OCI data found.\n\nExpected: benchmarks/oci_results.json or benchmarks/oci_benchmark_results.json")
		}
		return v.noDataMsg("No Ollama data found.\n\nExpected: benchmarks/ollama_results.json")
	}

	// Aggregate Ollama by model
	type modelStat struct {
		tpsSum float64
		latSum float64
		n      int
		source string
	}
	allStats := map[string]*modelStat{}

	for _, r := range v.speedData {
		if allStats[r.Model] == nil {
			allStats[r.Model] = &modelStat{source: "Ollama"}
		}
		allStats[r.Model].tpsSum += r.TPS
		allStats[r.Model].latSum += r.LatencyMS
		allStats[r.Model].n++
	}

	for _, r := range v.ociData {
		if r.Error != nil {
			continue
		}
		name := r.DisplayName
		if name == "" {
			name = r.Model
		}
		if allStats[name] == nil {
			allStats[name] = &modelStat{source: "OCI"}
		}
		allStats[name].tpsSum += r.TPS
		allStats[name].latSum += r.LatencyMS
		allStats[name].n++
		allStats[name].source = "OCI"
	}

	sortedModels := sortedKeys(allStats)

	title := ui.StrongStyle.Render(" Hosted models on OCI next to local ones on Ollama")

	// table never clips its HEADER to the viewport, so the column widths are kept
	// within the same budget as the rows rather than assumed to fit.
	cols := []table.Column{
		{Title: "Model", Width: 28},
		{Title: "Source", Width: 8},
		{Title: "Avg TPS", Width: 10},
		{Title: "Avg Lat ms", Width: 11},
	}
	rows := make([]table.Row, 0, len(sortedModels))
	for _, name := range sortedModels {
		s := allStats[name]
		avgTPS := s.tpsSum / float64(s.n)
		avgLat := s.latSum / float64(s.n)

		srcColor := ui.ColorPrimary
		if s.source == "OCI" {
			srcColor = ui.ColorSecondary
		}
		tpsColor := ui.ColorSuccess
		if avgTPS < 30 {
			tpsColor = ui.ColorWarning
		}
		latColor := ui.ColorSuccess
		if avgLat > 5000 {
			latColor = ui.ColorWarning
		}

		tps := fmt.Sprintf("%.1f", avgTPS)
		if avgTPS == 0 { // the run did not record a rate
			tps, tpsColor = "-", ui.ColorMuted
		}

		mName := ui.Clip(name, 26)
		// Colour is applied to the cell VALUE. table exposes no per-cell style
		// hook, but renderRow renders the value it is handed and ansi.Truncate
		// preserves SGR, so a styled value keeps its colour and still truncates
		// with an ellipsis instead of dropping the escape.
		rows = append(rows, table.Row{
			mName,
			lipgloss.NewStyle().Foreground(srcColor).Render(s.source),
			lipgloss.NewStyle().Foreground(tpsColor).Render(tps),
			lipgloss.NewStyle().Foreground(latColor).Render(fmt.Sprintf("%.0f", avgLat)),
		})
	}

	// The width must be set BEFORE the first View: the table's internal viewport
	// returns "" when its width is 0, so an unsized table silently renders a header
	// and zero rows. WithWidth covers construction; SetWidth covers later resizes.
	tw := v.width - 2 // the frame below pads one cell on each side
	if tw < 20 {
		tw = 20
	}
	tbl := table.New(
		table.WithColumns(cols),
		table.WithRows(rows),
		table.WithWidth(tw),
		table.WithStyles(table.Styles{
			Header:   ui.FaintStyle.Padding(0, 1),
			Cell:     lipgloss.NewStyle().Padding(0, 1),
			Selected: lipgloss.NewStyle(),
		}),
	)
	// SetHeight already includes the header (View is header + viewport), so the
	// budget is what is left after the title and its blank line. Without this the
	// table rendered every row regardless of the space available.
	if h := height - 2; h > 3 {
		tbl.SetHeight(h)
	}
	return lipgloss.NewStyle().Padding(1, 1).Render(title + "\n\n" + tbl.View())
}

// --- Data loading ---

func (v *BenchmarkView) loadData() {
	dir := filepath.Join(v.ctx.ProjectDir, "benchmarks")

	// Speed data
	speedPath := filepath.Join(dir, "ollama_results.json")
	if data, err := os.ReadFile(speedPath); err == nil {
		var results []SpeedResult
		if json.Unmarshal(data, &results) == nil {
			v.speedData = results
		}
	}

	// Accuracy data — glob for latest
	pattern := filepath.Join(dir, "accuracy_full_*.json")
	if matches, err := filepath.Glob(pattern); err == nil && len(matches) > 0 {
		sort.Strings(matches)
		latest := matches[len(matches)-1]
		v.accuracyFile = filepath.Base(latest)
		if data, err := os.ReadFile(latest); err == nil {
			// Try wrapped format first
			var wrapped AccuracyFile
			if json.Unmarshal(data, &wrapped) == nil && len(wrapped.Results) > 0 {
				v.accuracyData = wrapped.Results
				if wrapped.Model != "" {
					v.accuracyFile = wrapped.Model + ", " + v.accuracyFile
				}
			} else {
				// Try flat array
				var flat []AccuracyEntry
				if json.Unmarshal(data, &flat) == nil {
					v.accuracyData = flat
				}
			}
		}
	}

	// OCI data — try both filenames
	for _, name := range []string{"oci_results.json", "oci_benchmark_results.json"} {
		path := filepath.Join(dir, name)
		data, err := os.ReadFile(path)
		if err != nil {
			continue
		}
		// Try wrapped format
		var wrapped OCIFile
		if json.Unmarshal(data, &wrapped) == nil && len(wrapped.Results) > 0 {
			v.ociData = wrapped.Results
			break
		}
		// Try flat array
		var flat []OCIResult
		if json.Unmarshal(data, &flat) == nil && len(flat) > 0 {
			v.ociData = flat
			break
		}
	}
}

func (v *BenchmarkView) noDataMsg(msg string) string {
	return "\n" + indent(ui.FaintStyle.Render(msg), 2)
}

// sortedKeys returns sorted keys from any map with string keys.
func sortedKeys[V any](m map[string]V) []string {
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	return keys
}
