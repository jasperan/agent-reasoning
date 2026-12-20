# agent-reasoning: fact sheet (every fact `path:line`; paths relative to repo root)

Branch `feat/bubbles-v2`. Package version 1.0.8 (`pyproject.toml:7`, `src/agent_reasoning/__init__.py:25`).

## PINNED PROMISE (one sentence)
After this video the viewer knows that agent-reasoning turns a model-name suffix (`model+strategy`) into one of sixteen small Python generators, each a different loop of Ollama calls, parses and decisions, and has seen the repo's own numbers for when that structure helps (and when it only costs calls).

## 1. What it is
- Tagline: "Transform standard open-source LLMs into reliable problem solvers with 16 advanced cognitive architectures. From predicting the next token to predicting the next thought." README.md:7, :73
- Wraps Ollama-served models ("like gemma3, llama3"): README.md:71; Python 3.10+, backend Ollama: README.md:10-11; CLAUDE.md:9-11
- Ships a FastAPI proxy that impersonates the Ollama API so any Ollama-compatible client gains strategies without code changes: CLAUDE.md:4; README.md:436
- Quick start: `uv sync && ollama pull gemma3:270m && uv run agent-reasoning`: README.md:80
- License MIT: README.md:716. Status badge "Experimental": README.md:16. PyPI package `agent-reasoning`: README.md:88
- Count conflict: 16 strategies (README.md:7,12; CLAUDE.md:4; `AGENT_MAP` has 31 keys over 16 distinct classes, counted with ast on `src/agent_reasoning/interceptor.py:22-54`; `AGENT_METADATA` has 16 ids `src/agent_reasoning/agent_metadata.py:7`). The notebook and docs page say 11 (`notebooks/agent_reasoning_demo.ipynb` cell 0; `docs/agent-reasoning-visual.html` title). Video uses 16 (code truth).

The sixteen (AGENT_MAP primary ids, `src/agent_reasoning/interceptor.py:22-54`): standard, cot, tot, react, recursive, reflection, consistency, decomposed, least_to_most, refinement, complex_refinement, debate, mcts, analogical, socratic, meta (`agent_metadata.py:7-238`).

## 2. Interceptor (routing by model name)
- `ReasoningInterceptor`: "drop-in replacement for a standard Ollama client object... checks for reasoning strategies in the model name (e.g. 'gemma+cot')": interceptor.py:57-62
- `generate()` mimics ollama.generate: interceptor.py:71
- Parse: default strategy "standard"; if "+" in model: `base_model, strategy_tag = model.split("+", 1)`; strategy lowercased/stripped: interceptor.py:75-81
- Unknown strategy: warning, falls back to "standard": interceptor.py:83-85
- `agent_class = AGENT_MAP[strategy]; agent = agent_class(model=base_model)`: interceptor.py:88-89
- stream=True returns generator of dicts `{"model","response","done":False}` then `{"done":True,"response":""}`; otherwise accumulates and returns `{"model","response","done":True}`: interceptor.py:93-101, 118-125
- `chat()` flattens messages to `ROLE: content` lines ending `ASSISTANT: `, then reuses generate: interceptor.py:103-116
- Aliases, e.g. `chain_of_thought`->cot, `tree_of_thoughts`->tot, `rlm`->recursive, `ltm`->least_to_most, `pipeline`->complex_refinement, `adversarial`->debate, `monte_carlo`->mcts, `analogy`, `questioning`->socratic, `auto`->meta: interceptor.py:22-54
- README usage: `client.generate(model="gemma3:270m+tot", prompt="I have a 3-gallon and 5-gallon jug. How do I measure 4 gallons?")`: README.md:395-401
- Ollama host: `config.yaml` at repo root, default `http://localhost:11434`; `ReasoningInterceptor(host=...)`: config.py:8, :69-72; README.md:140-177; interceptor.py:64-69
- Extending: subclass `BaseAgent`, implement `stream(self, query)`, register in `AGENT_MAP`: README.md:565-581; CLAUDE.md:76

## 3. Agent contract
- `BaseAgent(ABC)`: owns `self.client = OllamaClient(model=...)`: agents/base.py:17-18
- Every agent implements `stream(query)`, a generator of text chunks: agents/base.py:85-94; README.md:570
- `run()` drives the stream and prints chunks: agents/base.py:66-83
- Call budget: `max_calls` kwarg; `_check_budget()` increments a counter, False once over: agents/base.py:23-24, :44-57; message "[Budget exceeded: n/max LLM calls]" base.py:59-61
- Debug pause: `_debug_event.wait()` between calls: agents/base.py:26-30
- Agents with `stream_structured()` yield `StreamEvent` objects (event_type query/text/node/...): e.g. agents/cot.py:15-16, agents/tot.py:30
- `OllamaClient.generate`: POST `{base_url}/api/generate`, defaults temperature 0.7, top_k 40, top_p 0.9, num_predict 2048, timeout 120: client.py:17-29, :47; yields chunks from the NDJSON stream: client.py:50-57

## 4. Strategies, mechanics from code (all in `src/agent_reasoning/agents/`)
Each fact cites the file in `agents/`.

### Standard
- Prompt `"Question: {query}\n\nAnswer:"`, one call: standard.py:14-16
### Chain-of-Thought
- One call; prompt appends "Think step-by-step... Number each step (Step 1, Step 2, etc.). Provide a detailed final answer.": cot.py:25-31
- While streaming, regex `Step\s*(\d+)|^(\d+)\.|^\*\*Step\s*(\d+)` detects a new step number and emits a `chain_step` event: cot.py:46-60
### Self-Consistency
- `samples=5` default: consistency.py:13. README example/benchmark output uses k=3: README.md:597-605; main.py:43
- Each sample: prompt "Think step-by-step... End your answer with 'Final Answer: <answer>'.", temperature 0.7: consistency.py:51-56
- Answer extracted with `Final Answer:\s*(.*)`, else "Unknown": consistency.py:63-65
- Majority vote: `Counter(answers).most_common(1)`; prints "Majority Logic: X (n/k votes)": consistency.py:75-76, :89
- Real run on 270m (raw): Sample 1 "Unknown", Sample 2 "Unknown", Sample 3 "<answer>", "Majority Logic: Unknown (2/3 votes)": benchmark_output.txt:10-13
### Decomposed
- Call 1: "Break down the following complex problem into a numbered list of simple sub-tasks": decomposed.py:48
- Each non-empty line of the reply becomes a `SubTask`: decomposed.py:61-68
- Each sub-task solved in turn with prompt "Context so far:\n{context}\n\nCurrent Task: ...": decomposed.py:80; context grows `Task:/Result:` after each: decomposed.py:98
- Final call synthesises from all results: decomposed.py:102
### Least-to-Most
- Call 1: list sub-questions "starting from the easiest/foundational ones to the final question": least_to_most.py:19
- Each line answered with `Context:\n{history}`; history grows `Q:/A:`: least_to_most.py:34, :43
- No synthesis call: output is the sequence of answers (contrast with Decomposed): least_to_most.py:28-43 (file ends at :43)
### Tree of Thoughts (BFS)
- `width = 2`, `depth = 3`: tot.py:12-13; run label "Tree of Thoughts (BFS)": tot.py:15
- Per level, for each surviving thought ask for `width` options ("Provide {width} distinct possible next steps... Option 1, Option 2"): tot.py:59-72; split on "Option ": tot.py:69-72
- Each candidate scored: "Rate this reasoning path from 0.0 to 1.0 ... Output ONLY the number": tot.py:89-93; parse failure defaults to 0.1: tot.py:103
- Prune: sort by score desc, keep top `width`, mark the rest `is_pruned`: tot.py:116-124
- Best = first survivor after the last level, marked `is_best`; final call writes the answer from the best trace with a "logic engine" system prompt: tot.py:128-159
- Derived call count (width 2, depth 3, no budget cut): level 1 = 1 expand + 2 score; level 2 = 2 + 4; level 3 = 2 + 4; + 1 final = 16 LLM calls (reading tot.py:54-96, 141-159)
- Metadata trade-off: "High token cost (width x depth LLM calls)": agent_metadata.py:29; width default 2 (1-5), depth default 3 (1-6): agent_metadata.py:30-45
- README sample trace: "Step 1/3 ... Path Score: 0.0 / 1.0 ... Found solution state": README.md:612-627
- Real raw output 270m: scores 0.0/1.0, 1.0/1.0/0.1, 1.0x4, final answer "1. Pour water from the 5-gallon jug into the 3-gallon jug. 2. You now have 5 gallons of water in the 3-gallon jug.": benchmark_output.txt:22-41
### MCTS
- `max_simulations=20`, `exploration_constant=1.414`, `max_children=2`: mcts.py:13-15
- UCB1: `wins/visits + c*sqrt(ln(parent_visits)/visits)`; unvisited = infinity: mcts.py:36-40
- Selection descends by UCB1 until a node with fewer than `max_children` children: mcts.py:42-62
- Expansion: one LLM call (temperature 0.8) for one next reasoning step, becomes a child: mcts.py:64-99
- Simulation: one LLM call scores the path 0.0-1.0 (default 0.5 on parse failure): mcts.py:101-123
- Backpropagation: every ancestor `visits += 1`, `wins += score`: mcts.py:125-131
- Best path: from root follow the child with the highest wins/visits: mcts.py:133-155
- Final answer: one call from the best path: mcts.py:232-245
- Derived call count: 20 x (expand + score) + 1 = 41
### Self-Reflection
- `max_turns = 5`: self_reflection.py:27
- Draft call; then loop: critique prompt "If the answer is correct and complete, output ONLY 'CORRECT'. Otherwise, list the errors."; stops if "CORRECT" in critique and len < 20: self_reflection.py:61-72
- Else improvement call "Provide the corrected final answer.": self_reflection.py:79-88
### Refinement Loop
- Generator -> Critic (0.0-1.0 score) -> Refiner; `score_threshold=0.9`, `max_iterations=10`: refinement_loop.py:8-26, :21
- Critic must answer `SCORE: [number]` / `FEEDBACK: [...]`; parsed by regex, default score 0.5: refinement_loop.py:104-107; agents/parsing.py:6-25
- Accept when `score >= threshold`, else refine and loop; after max iterations "Using best draft": refinement_loop.py:135-144, :176-185
### Complex Refinement Pipeline
- Five stages: Technical Accuracy, Structure & Clarity, Technical Depth, Examples & Analogies, Professional Polish: complex_refinement.py:43, :75, :108, :141, :174
- Each stage loops critic -> refiner up to `max_iterations_per_stage=3`, threshold 0.9, then moves on: complex_refinement.py:224, :299, :340-356, :398-402
- Guard: if refiner output looks like a placeholder (under 30% length, "paste", "provide the", "i'm ready"), keeps the previous draft: complex_refinement.py:377-395
- Derived max calls: 1 draft + 5 x 3 x 2 = 31
### Adversarial Debate
- `rounds=3`: debate.py:8
- Each round: PRO argument, CON rebuttal (sees PRO), JUDGE call (non-streaming) must reply `PRO_SCORE / CON_SCORE / WINNER / COMMENTARY`; scores 0-10: debate.py:42-123
- Later rounds feed the previous arguments and "Judge said" back in: debate.py:47-56
- Missing score defaults 5.0; no winner -> higher score wins: debate.py:135-145
- Final synthesis call over all rounds ("balanced answer"): debate.py:158-185
- Derived calls: 3 x 3 + 1 = 10
### Socratic
- `max_questions=5`: socratic.py:8
- Each question: generate next clarifying question ("probe a key assumption, definition, or sub-problem"), answer it itself, then a one-sentence "what does this narrow down": socratic.py:30-90
- Final synthesis from all Q/A/insight: socratic.py:100-129
- Derived calls: 5 x 3 + 1 = 16
### Analogical
- `num_analogies=3`: analogical.py:8
- Phase 1 identify abstract structure ("Do NOT solve it yet"); Phase 2 generate 3 analogies from different domains; Phase 3 pick one and transfer the solution; then synthesis: analogical.py:25, :45, :68, :90
- Derived calls: 4
### ReAct
- Tools in the system prompt: `web_search[query]`, `calculate[expression]`, `search[query]`: react.py:184-189
- Loop up to `max_steps = 5`; each step generates with `stop=["Observation:"]` so the model cannot invent tool output: react.py:205, :216-218
- Action regex `Action:\s*(\w+)\s*\[(.*?)\]`; Action wins over a hallucinated Final Answer; observation appended and loop continues; "Final Answer:" ends: react.py:224-268
- `calculate`: restricted AST walker, no eval, whitelist abs/round/min/max, 500-char cap: react.py:9, :12-78, :88-93
- `web_search`: POSTs DuckDuckGo HTML and scrapes top 2 snippets: react.py:95-128
- `search`: Wikipedia API, with a tiny fallback dict: react.py:130-163
- Real 270m run: step 1 Action web_search[current CEO of Google] returns Sundar Pichai...; steps 2-3 "Unknown tool": benchmark_output.txt:127-146
### Recursive (RLM)
- LLM writes Python in ```python blocks; executed with `exec(code, env)`; `env` has `"__builtins__": {}`, `INPUT` (the query), `sub_llm`, a few safe builtins: recursive.py:34-54, :156
- `sub_llm(prompt)` calls `self.client.generate`, so it cannot re-trigger agent routing: recursive.py:17-24
- Loop up to `max_steps = 8`; stdout becomes `Observation`; history carried forward; stops when `FINAL_ANSWER` is set: recursive.py:87, :109, :148-176
- 30 s alarm timeout around exec: recursive.py:148-158
- Arena sample (gemma3:latest, 0.84 s): one step, `FINAL_ANSWER = "The meaning of life is what you make it..."`: arena_report.md:300-313
### Meta-Reasoning
- One classification call -> `CATEGORY / CONFIDENCE / REASON`: meta.py:29-40
- Routing table: math->cot, logic->tot, creative->reflection, factual->react, multi_step->decomposed, code->recursive, debate_worthy->debate, analogical->analogical, philosophical->socratic, planning->least_to_most, general->cot: meta.py:10-22
- Instantiates the chosen agent, prints "Delegating to {agent.name}", forwards its events: meta.py:102-108
### No-LLM recommender
- Keyword-regex recommender, "without requiring an LLM call. Faster and cheaper than MetaReasoningAgent": recommender.py:1-6; `recommend(query, top_k=3)`: recommender.py:161

## 5. Composition
- `AgentChain(["decomposed","reflection"])`: each step gets "Previous analysis:\n{output}" + "Using {strategy} strategy, continue with:\n{query}": chain.py:34-90, :74
- `ReasoningCircuit` templates: deep_analysis (decomposed -> cot -> reflection), robust_answer (cot,tot,react flagged parallel -> reflection), creative_exploration (analogical -> debate -> refinement): circuits.py:7-22
- `ReasoningEnsemble`: run strategies, cluster responses by embedding similarity (all-MiniLM-L6-v2, threshold 0.85), majority vote: ensemble.py:23-34
- `ResponseCache`: LRU+TTL (256 entries, 3600 s) keyed by (model, strategy, query): cache.py:32, :35-60

## 6. Surfaces
### Gateway server
- Packaged server (`agent-reasoning-server`, `src/agent_reasoning/server.py`): `/api/generate` (NDJSON stream), `/api/tags`; binds 127.0.0.1 by default because it is unauthenticated and "recursive" executes LLM-authored Python; `--port` default 8080, `--ollama-host`: server.py:44-91, :94-97, :105-116; pyproject.toml:86-87
- Root `server.py` (`python server.py`) imports the unified `AGENT_MAP` and adds `/api/agents` (metadata), `/api/generate_structured` (StreamEvents as NDJSON), `/api/debug/start|step|run`, `DELETE /api/debug/{id}`, `parameters` passed to agent constructors: server.py:12-15, :24-30, :100-145, :156-161, :163-300
- Conflict: packaged `src/agent_reasoning/server.py:25-35` has its own 9-strategy AGENT_MAP; root server.py uses the full map (server.py:15). Video says "the gateway" and shows `+cot` curl from README.
- README curl: POST /api/generate with model gemma3:270m+cot; GET /api/agents; GET /api/tags: README.md:451-463. Base URL http://localhost:8080: README.md:447
### Python CLI (`agent_cli.py`, rich + questionary)
- Menu: 9 agents, Refinement demo, Complex Pipeline, HEAD-TO-HEAD, ARENA, BENCHMARKS, About Agents, Session History, Select Model: agent_cli.py:1799-1823; README.md:237-258
- Flags `--arena --benchmark --head-to-head --agents --accuracy --refinement-demo --pipeline-demo`: agent_cli.py:1873-1879; README.md:223-228
- Timing metrics TTFT, total time, tokens/sec; sessions saved to `data/sessions/`: README.md:262-263
- Arena (CLI): runs strategies one after another, table of time and response length, optional save to `arena_report.md`: agent_cli.py:330-408
### Go TUI (`tui/`, Bubble Tea + Lipgloss)
- README: "7 views, 10 structured visualizers, ~9,800 lines of Go": README.md:270; auto-starts the server: README.md:279
- Views: Chat, Arena, Duel, Debugger, Benchmarks, Sessions, Agent Guide: README.md:377-387
- Chat: sidebar of 16 agents, streaming, metrics bar; `v` toggles structured visualization, `p` hyperparameter tuner, `?` strategy advisor (MetaReasoningAgent): README.md:283-291
- Arena: "All 16 agents race simultaneously... 4x4 grid... leaderboard bar": README.md:295-299
- Duel: two agents side by side; `j` runs an LLM judge: README.md:303
- Debugger: pause between LLM calls, step `n`, continue `c`, back `b`, inspector `i`: README.md:309, :369-372
- Benchmarks: 4 tabs Reasoning / Accuracy / Speed / Compare: README.md:315-319
- Visualizer registry maps agents to 10 distinct visualizers (steps, tree, swimlane, voting, diff, pipeline, debate, socratic, analogy, task tree): tui/internal/viz/registry.go:4-18
- Python side visualizer map: tot->tree, react->swimlane, consistency->voting, reflection/refinement->diff, cot->steps, debate->debate, decomposed/ltm->task: src/agent_reasoning/visualization/__init__.py:26-46
- Keybindings: README.md:354-375
### Other
- Notebook `notebooks/agent_reasoning_demo.ipynb` (demo of strategies + arena + interceptor): README.md:186-188
- Interactive explorer (Next.js): README.md:37; `interactive/README.md`

## 7. Results the repo reports
### 7a. Accuracy, `qwen3.5:9b` (9.7B Q4_K_M), README.md:498-520
Stated: "Full eval across 13 strategies (4,200 evaluations, March 2026)": README.md:500. Table lists 11 strategies (README.md:502-514); video shows the 11.
| Strategy | GSM8K | MMLU | ARC-C | Avg |
| Chain of Thought | 94.0 | 82.0 | 90.0 | 88.7 |
| Recursive | 96.0 | 78.0 | 88.0 | 87.3 |
| Self-Consistency | 92.0 | 80.0 | 88.0 | 86.7 |
| Tree of Thoughts | 96.0 | 74.0 | 90.0 | 86.7 |
| Standard (baseline) | 96.0 | 66.0 | 82.0 | 81.3 |
| Self-Reflection | 96.0 | 60.0 | 86.0 | 80.7 |
| Refinement Loop | 94.0 | 60.0 | 80.0 | 78.0 |
| Socratic | 74.0 | 76.0 | 84.0 | 78.0 |
| Debate | 60.0 | 72.0 | 86.0 | 72.7 |
| Decomposed | 88.0 | 54.0 | 60.0 | 67.3 |
| ReAct | 84.0 | 46.0 | 70.0 | 66.7 |
- Key findings (README.md:516-520): CoT highest average 88.7%, +16 over Standard on MMLU and +8 on ARC-C; Recursive and ToT close behind 86.7-87.3; Self-Consistency matches ToT 86.7; Standard scores 96.0 on GSM8K but 66.0 on MMLU.
- Cross-check against raw files: README rows match `benchmarks/results/combined_20260328_045902/tier1_fast/accuracy_summary_20260328_045902.tsv` (standard, cot, recursive, decomposed: 50 questions per dataset, `config.samples_per_dataset: 50`, source huggingface, seed 42, `accuracy_combined.json` config) and `benchmarks/results/qwen_rerun_20260329_044842/accuracy_summary_20260329_044848.tsv` (consistency, react, refinement, reflection, tot, debate, socratic, analogy). Examples verified: CoT gsm8k 47/50=94.0, mmlu 41/50=82.0, arc 45/50=90.0.
- Conflict: README.md:491-496 says embedded sets of 30/30/25/20 questions; the 2026-03 data used 50 per dataset from HuggingFace. Video says "fifty questions per dataset" only for the March run (JSON config), citing the JSON.
- Not in the README table: least_to_most (tier1: gsm8k 16.0, mmlu 30.0, arc 32.0), complex_refinement, mcts, meta. Video does not show them as results.
- Original tier 2-4 files in `combined_20260328_045902` show latencies of a few ms (failed calls), superseded by `qwen_rerun_*`; not shown.
- Earlier Feb run on `gemma3:latest` (`benchmarks/accuracy_summary_20260206_084624.tsv`): not used on screen.
### 7b. Latency (README Appendix C): charts only; per-strategy ordering text "multi-call agents like Refinement and Decomposed take longer; single-pass agents like CoT are faster": README.md:682
### 7c. Arena report (gemma3:latest, query "What is the meaning of life?"): arena_report.md:2-3
Wall-clock seconds: STANDARD 9.75 (:5), COT 10.21 (:52), TOT 32.82 (:103), REACT 8.54 (:254), RECURSIVE 0.84 (:300), REFLECTION 8.26 (:315), DECOMPOSED 97.29 (:418), LEAST_TO_MOST 67.33 (:855), CONSISTENCY 23.61 (:1086).
### 7d. Raw benchmark output (`gemma3:270m`, main.py suite): benchmark_output.txt:1-147; README presents tidied versions (README.md:591-672) that differ from the raw file (e.g. README jug answer has 7 clean steps README.md:628-635, raw file ends at "5 gallons of water in the 3-gallon jug" benchmark_output.txt:39-40). README itself warns "gemma3:270m is extremely small and prone to logic errors": README.md:587, :593.
### 7e. Ollama vs OCI latency table: benchmarks/BENCHMARK_REPORT.md:57-68 (not covered in video beyond mention)

## 8. Quotes allowed on screen
- "From predicting the next token to predicting the next thought." README.md:73
- Appending the strategy with '+' to the model name: README.md:397

## 9. Known mismatches to report
1. 16 vs 11 strategies (README/CLAUDE vs notebook/docs).
2. README "13 strategies" vs 11 listed.
3. README "30 embedded questions" vs 50 HuggingFace questions in the March JSON config.
4. Packaged server has 9 strategies; root server has all.
5. Circuit "parallel" step runs agents in a plain for loop (circuits.py:84-99).
6. README sample outputs are tidied versions of benchmark_output.txt.
