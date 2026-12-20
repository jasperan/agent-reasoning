"""Narration script and visual direction for "Agent Reasoning: The Thinking Layer".

Conventions: one SCENES entry per Manim scene; `id` == Scene class name == scenes/<id.lower()>.py.
[[name]] = zero-width sync mark (time of the next spoken word). `visual` is direction only.

PROMISE (pinned in facts.md): after this video the viewer knows that agent-reasoning turns a
model-name suffix (model+strategy) into one of sixteen small Python generators, each a different
loop of Ollama calls, parses and decisions, and has seen the repo's own numbers for when that
structure helps and when it only costs calls.

Colour roles (project-specific):
  ROW    the query, the base model, canonical inputs
  DOC    one LLM call (an orange pill / block), prompts, drafts
  PROJ   final answer, accepted, winner
  HOT    pruned, failed, budget exceeded, cost, below-baseline
  GRAPH  structure: edges, the strategy tag, dictionary keys
  HILITE emphasis, best path, "current"
  MUTED  secondary text and credits

Facts: every on-screen/narrated fact is in facts.md with path:line. Grouping the sixteen agents
into "shapes" (line, tree, loop, conversation, tool) is this video's own taxonomy (a liberty).
Call counts per query are DERIVED by reading the agent code (facts.md section 4), not repo-stated.
"""
TITLE = "Agent Reasoning: The Thinking Layer"
SLUG = "agent-reasoning-the-thinking-layer"
VOICE = "af_heart"
SPEED = 1.1
PRONUNCIATIONS = [
    (r"\bOllama\b", "[Ollama](/oʊlˈɑmə/)"),
    (r"\bGemma\b", "[Gemma](/dʒˈɛmə/)"),
    (r"\bgemma three\b", "[gemma](/dʒˈɛmə/) three"),
    (r"\bQwen\b", "[Qwen](/tʃwˈɛn/)"),
    (r"\bGSM8K\b", "G S M eight K"),
    (r"\bMMLU\b", "M M L U"),
    (r"\bARC\b", "A R C"),
    (r"\bMCTS\b", "M C T S"),
    (r"\bUCB1\b", "U C B one"),
    (r"\bRLM\b", "R L M"),
    (r"\bLLM\b", "L L M"),
    (r"\bsub_llm\b", "sub L L M"),
    (r"\bINPUT\b", "input"),
    (r"\bFINAL_ANSWER\b", "final answer"),
    (r"\bAGENT_MAP\b", "agent map"),
    (r"\bDuckDuckGo\b", "Duck Duck Go"),
    (r"\bTUI\b", "T U I"),
    (r"\bCLI\b", "C L I"),
    (r"\buv\b", "U V"),
    (r"\bPRO\b", "pro"),
    (r"\bCON\b", "con"),
    (r"\beval\b", "[eval](/ˈivæl/)"),
    (r"\bReAct\b", "[ReAct](/ɹiˈækt/)"),
    (r"\bPichai\b", "[Pichai](/pɪtʃˈaɪ/)"),
    (r"\bREADME\b", "[README](/ɹˈidmi/)"),
    (r"\bTTFT\b", "time to first token"),
    (r"\bTop K\b", "top K"),
    (r"\bUnknown\b", "unknown"),
]

# ---------------------------------------------------------------------------------------------
# Data blocks (scenes import these: `from script import ACCURACY`)
# ---------------------------------------------------------------------------------------------
# README.md:502-514 (qwen3.5:9b, 9.7B Q4_K_M); rows verified against
# benchmarks/results/combined_20260328_045902/tier1_fast/*.tsv and qwen_rerun_20260329_044842/*.tsv
# (name, GSM8K, MMLU, ARC-C, avg)
ACCURACY = [
    ("Chain of Thought", 94.0, 82.0, 90.0, 88.7),
    ("Recursive", 96.0, 78.0, 88.0, 87.3),
    ("Self-Consistency", 92.0, 80.0, 88.0, 86.7),
    ("Tree of Thoughts", 96.0, 74.0, 90.0, 86.7),
    ("Standard", 96.0, 66.0, 82.0, 81.3),
    ("Self-Reflection", 96.0, 60.0, 86.0, 80.7),
    ("Refinement Loop", 94.0, 60.0, 80.0, 78.0),
    ("Socratic", 74.0, 76.0, 84.0, 78.0),
    ("Debate", 60.0, 72.0, 86.0, 72.7),
    ("Decomposed", 88.0, 54.0, 60.0, 67.3),
    ("ReAct", 84.0, 46.0, 70.0, 66.7),
]
BASELINE_AVG = 81.3          # README.md:508 (Standard)

# arena_report.md (gemma3:latest, "What is the meaning of life?") wall-clock seconds
ARENA_SECONDS = [
    ("Recursive", 0.84),          # arena_report.md:300
    ("Reflection", 8.26),         # :315
    ("ReAct", 8.54),              # :254
    ("Standard", 9.75),           # :5
    ("Chain of Thought", 10.21),  # :52
    ("Consistency", 23.61),       # :1086
    ("Tree of Thoughts", 32.82),  # :103
    ("Least-to-Most", 67.33),     # :855
    ("Decomposed", 97.29),        # :418
]

# DERIVED from agent code (facts.md section 4): LLM calls per query at default parameters.
# (name, calls, is_upper_bound)
CALLS = [
    ("Standard", 1, False),            # agents/standard.py:14
    ("Chain of Thought", 1, False),    # agents/cot.py:25-31
    ("Analogical", 4, False),          # agents/analogical.py:25,45,68,90
    ("Self-Consistency", 5, False),    # agents/consistency.py:13 (samples=5)
    ("Debate", 10, False),             # agents/debate.py:8 (3 rounds x 3 + 1)
    ("Tree of Thoughts", 16, False),   # agents/tot.py:12-13 (3 + 6 + 6 + 1)
    ("Socratic", 16, False),           # agents/socratic.py:8 (5 x 3 + 1)
    ("Self-Reflection", 11, True),     # agents/self_reflection.py:27 (1 + 5 x 2)
    ("Refinement Loop", 21, True),     # agents/refinement_loop.py:21 (1 + 10 x 2)
    ("Pipeline", 31, True),            # agents/complex_refinement.py:224 (1 + 5 x 3 x 2)
    ("MCTS", 41, False),               # agents/mcts.py:13 (20 x 2 + 1)
]

# agents/meta.py:10-22
ROUTING = [("math", "cot"), ("logic", "tot"), ("creative", "reflection"), ("factual", "react"),
           ("multi_step", "decomposed"), ("code", "recursive"), ("debate_worthy", "debate"),
           ("analogical", "analogical"), ("philosophical", "socratic"),
           ("planning", "least_to_most"), ("general", "cot")]

# benchmark_output.txt:22-35 (gemma3:270m raw run): "Path Score" lines per level
TOT_RAW_SCORES = [[0.0, 1.0], [1.0, 1.0, 0.1], [1.0, 1.0, 1.0, 1.0]]

SCENES = [
    # ============================================================================ COLD OPEN
    {"id": "S00_ColdOpen", "title": "Cold open",
     "design": "Black frame. Hero = the model-name string `gemma3:270m` in Mono (ROW), then `+tot` typed on in "
               "GRAPH/HILITE. A sketch of the jug riddle sits above it (two outlined jugs). Then a tiny tree grows "
               "(GRAPH edges, DOC call pills). Ends on the README quote, then the title card (hold >= 2 s). "
               "Uses _shared.model_name().",
     "beats": [
         {"id": "b01",
          "text": "A tiny language model gets a riddle. A three-gallon jug, a five-gallon jug, and a goal: measure "
                  "exactly four gallons. [[name]]This is the model's name. [[plus]]Add a plus sign and three "
                  "letters, and the same model stops answering, and starts exploring.",
          "visual": "Lead-in (first sentence): two outlined jug rectangles (3 and 5 gallon, labelled '3 gal' and '5 gal', "
                    "DOC outline) appear at upper centre with a goal label '4 gal?' (HILITE) between them. At [[name]]: "
                    "model_name('gemma3:270m') fades in at y=-0.6 in Mono size 40, ROW colour. At [[plus]]: '+tot' is "
                    "written on after it ('+' HILITE, 'tot' GRAPH) and Indicate pulses the tag. Keep all on screen."},
         {"id": "b02",
          "text": "Behind that suffix, the model is called again and again. It proposes options, [[score]]scores them, "
                  "[[prune]]throws the weak ones away, and writes its answer from the best path.",
          "visual": "Lead-in: the jugs fade out, the name string moves up to y=2.6 and shrinks; a root node (ROW circle "
                    "'query') appears at (0,1.3) and two child nodes with DOC call-pills grow (first sentence). At [[score]]: "
                    "each leaf gets a small score number (0.0 and 1.0, INK). At [[prune]]: the 0.0 leaf turns HOT and fades "
                    "to 25%; the 1.0 path turns HILITE. Hold the finished mini-tree."},
         {"id": "b03",
          "text": "This is agent reasoning. A thin layer that wraps an open model in sixteen different ways of "
                  "thinking. No new weights. Just control flow around the same model. [[quote]]From predicting the "
                  "next token, to predicting the next thought.",
          "visual": "Lead-in: tree and name fade out; large chip text 'a thin layer around the same model' appears as 16 small "
                    "GRAPH dots in a 4x4 grid (first sentences). At [[quote]]: the README quote in SERIF italic, 2 lines, "
                    "'From predicting the next token,' / 'to predicting the next thought.' (HILITE second line), "
                    "caption 'README' MUTED below."},
         {"id": "b04",
          "text": "By the end you will know how each one works, mechanically, and what the repository's own "
                  "measurements say about when it pays off. [[title]]Agent Reasoning. The Thinking Layer.",
          "visual": "Lead-in: quote fades, 3 small chips fade in left-to-right ('how it works', 'when it pays', "
                    "'what it costs'). At [[title]]: chips fade, title card 'Agent Reasoning' (TITLE size 64, INK) "
                    "with 'The Thinking Layer' (HEADING, PROJ) below, thin PROJ rule; HOLD fully visible >= 2 s then fade to black."},
     ]},
    # ============================================================================ MAP
    {"id": "S01_TheMap", "title": "The map",
     "design": "One-sentence promise as a 3-box pipeline (model+strategy -> agent -> Ollama), then a 4-part agenda "
               "list, then five 'shape' icons (line, tree, loop, conversation, tool) in a row, then source chips. "
               "Uses _shared.shape_icon(kind) and model_name().",
     "beats": [
         {"id": "b01",
          "text": "Here is the whole idea in one sentence. [[model]]The strategy is part of the model name. "
                  "[[agent]]A name routes to an agent. [[loop]]An agent is a loop of calls to Ollama.",
          "visual": "Lead-in: header 'The idea in one sentence' (HEADING) at top. At [[model]]: box 1 with model_name('gemma3:270m', 'cot') "
                    "appears at left. At [[agent]]: arrow + GRAPH box 'agent' at centre. At [[loop]]: arrow + DOC box 'Ollama' "
                    "at right with a small circular arrow glyph (loop) beside it. Keep all three boxes."},
         {"id": "b02",
          "text": "The video has four parts. [[p1]]First, the plumbing: the interceptor and the agent contract. "
                  "[[p2]]Second, sixteen strategies, one at a time. [[p3]]Third, ways to put them to work. "
                  "[[p4]]And fourth, the numbers the repository reports.",
          "visual": "Lead-in: the pipeline shrinks and moves to the top as a small strip. Four numbered rows build down the "
                    "centre-left, each a Chip with a number and a label: '1  The plumbing' at [[p1]], '2  Sixteen strategies' "
                    "at [[p2]], '3  Putting them to work' at [[p3]], '4  The numbers' at [[p4]] (colours GRAPH, DOC, PROJ, HILITE)."},
         {"id": "b03",
          "text": "Part two sorts the sixteen by the shape of their control flow. [[line]]Lines. [[tree]]Trees. "
                  "[[loop]]Loops. [[talk]]Conversations. [[tool]]And tools.",
          "visual": "Lead-in: agenda fades; caption 'sixteen strategies, five shapes' (BODY). Five shape_icon()s in a row at y=0, "
                    "each with a label under it, landing at its mark: [[line]] line (chain of 4 dots), [[tree]] tree (root + 2 + 4), [[loop]] loop "
                    "(circular arrow), [[talk]] conversation (two speech bubbles), [[tool]] tool (box with a gear/wrench-like glyph drawn from shapes)."},
         {"id": "b04",
          "text": "Everything on screen comes from the repository: the code, the README, the benchmark files. "
                  "[[sources]]Where they disagree with each other, we will say so.",
          "visual": "Lead-in: icons fade; five path chips fade in staggered during the first sentence: 'src/agent_reasoning/agents/', "
                    "'README.md', 'benchmarks/', 'arena_report.md', 'benchmark_output.txt' (Mono, MUTED outline). At [[sources]]: "
                    "a HILITE Stamp-like tag 'disagree? we say so' appears and Indicate pulses once. Fade all."},
     ]},
    # ============================================================================ PART 1
    {"id": "S02_Interceptor", "title": "The interceptor",
     "design": "Open with play_chapter_card(self, 'Part 1', 'The plumbing'). SectionHeader('Part 1 · The plumbing', "
               "'ReasoningInterceptor') top-left for the whole scene. Hero = the model-name string splitting, then "
               "the AGENT_MAP dictionary table with two live counters (31 keys, 16 classes). Carries over model_name().",
     "beats": [
         {"id": "b01",
          "text": "The interceptor is a drop-in replacement for an Ollama client. It has the same generate and chat "
                  "methods, [[code]]so existing code keeps working.",
          "visual": "Lead-in: CodeBlock (python, 3 lines) fades in centre during the first sentence: "
                    "'from agent_reasoning import ReasoningInterceptor' / 'client = ReasoningInterceptor()' / "
                    "'response = client.generate(model=\"gemma3:270m+tot\", prompt=\"...\")'. At [[code]]: highlight(2) "
                    "on the generate line (HILITE) and the '+tot' chars get a GRAPH span highlight via chars()."},
         {"id": "b02",
          "text": "Step one: split the model name at the first plus sign. [[base]]Everything before it is the real "
                  "model. [[tag]]Everything after it, lowercased, is the strategy.",
          "visual": "Lead-in: the code block fades; model_name('gemma3:270m', 'tot') at centre, Mono size 44, with a thin "
                    "vertical HILITE split line growing at the plus sign. At [[base]]: left part slides left, Brace-like label "
                    "'base model' (ROW) beneath. At [[tag]]: right part slides right, label 'strategy' (GRAPH) beneath."},
         {"id": "b03",
          "text": "Step two: look the strategy up in a dictionary, AGENT_MAP. [[keys]]It has thirty-one keys, because "
                  "most agents answer to several aliases, but only [[classes]]sixteen distinct classes. "
                  "[[unknown]]An unknown tag does not fail. It logs a warning, and falls back to the standard agent.",
          "visual": "Lead-in: RowTable(['key','class'], [['cot','CoTAgent'],['chain_of_thought','CoTAgent'],['tot','ToTAgent'],"
                    "['tree_of_thoughts','ToTAgent'],['rlm','RecursiveAgent'],['...','...']]) fades in left (GRAPH keys, DOC classes). "
                    "At [[keys]]: DecimalNumber counter 'keys' counts 0->31 (ValueTracker) at right. At [[classes]]: second "
                    "counter 'classes' counts 0->16 and the repeated class names get a PROJ underline. At [[unknown]]: a "
                    "Chip with text 'not-a-strategy' (HOT) arrives, a dashed arrow bends to a new row "
                    "'standard -> StandardAgent' (PROJ) and a small 'warning' tag (HOT) appears."},
         {"id": "b04",
          "text": "Step three: build the agent with the base model, and stream its output. [[stream]]Streaming hands "
                  "back small dictionaries, each with a chunk of text, and a final done marker. Without streaming, "
                  "the chunks are joined into one string.",
          "visual": "Lead-in: table and counters fade; an 'agent' box (GRAPH) at left with 'ToTAgent(model=base)' label in Mono. "
                    "At [[stream]]: five small packet Chips ('response', DOC) stream rightward out of the box one by one, "
                    "then a final packet 'done: true' (PROJ). Below, a MUTED caption 'stream=False -> joined into one string'."},
         {"id": "b05",
          "text": "The chat method is simpler still. [[flat]]It flattens the message list into role-prefixed lines, adds an "
                  "assistant prompt, and reuses generate.",
          "visual": "Lead-in: packets fade; a messages mini-list ('role: user' DocCard-style, flat fields) at left. At [[flat]]: "
                    "it transforms into a Mono panel at right with lines 'USER: Why is the sky blue?' and 'ASSISTANT: ' "
                    "(ASSISTANT prompt line in PROJ), an arrow below labelled 'generate()' (GRAPH). Illustrative question is README's."},
     ]},
    {"id": "S03_AgentContract", "title": "The agent contract",
     "design": "SectionHeader('Part 1 · The plumbing', 'BaseAgent') top-left. Introduces the 'call pill' visual language "
               "(_shared.call_pill, one orange block = one request) and the CallMeter. Hero = a BaseAgent box, then a "
               "JSON request, then three tiny call-pill patterns.",
     "beats": [
         {"id": "b01",
          "text": "Every agent shares one base class. It owns an Ollama client, and it promises a single method. "
                  "[[stream]]Stream. Give it a query, and it yields text, chunk by chunk.",
          "visual": "Lead-in: a large rounded box 'BaseAgent' (GRAPH) appears at centre with a smaller inner box 'OllamaClient' "
                    "(ROW) fading in during the first two sentences. At [[stream]]: Mono line 'stream(query)' (HILITE) "
                    "appears below with an arrow out to a row of chunk Chips streaming to the right."},
         {"id": "b02",
          "text": "The client is thin. It posts to the generate endpoint of Ollama, with temperature zero point seven, "
                  "top K forty, top P zero point nine, [[cap]]and a cap of two thousand forty-eight tokens.",
          "visual": "Lead-in: BaseAgent box shrinks left; a CodeBlock(json) of a valid request body appears right: "
                    "{ \"model\": \"gemma3:270m\", \"prompt\": \"...\", \"stream\": true, \"temperature\": 0.7, \"top_k\": 40, "
                    "\"top_p\": 0.9, \"num_predict\": 2048 } laid out one key per line, with 'POST /api/generate' title. "
                    "At [[cap]]: highlight the num_predict line (HILITE). Keys appear staggered with the words."},
         {"id": "b03",
          "text": "So what makes one agent different from another? Only the shape of its calls. [[calls]]Each orange "
                  "block is one request to the model. [[shapes]]A strategy decides how many, in what order, and what "
                  "each one is allowed to see.",
          "visual": "Lead-in: previous panels fade; a single call_pill() 'one call' at centre with a CallMeter 'LLM calls: 1' under it. "
                    "At [[calls]]: Indicate the pill. At [[shapes]]: three small patterns in a row, built from call pills and GRAPH "
                    "lines, each stagger-in: a straight line of 4 pills, a branching tree of 7, a loop of 3 with a return arrow; "
                    "caption under them 'order, count, visibility' (MUTED)."},
         {"id": "b04",
          "text": "Two safety valves are built in. [[budget]]A call budget: every agent counts its calls, and stops with a "
                  "message when the cap is reached. [[pause]]And a pause hook, so a debugger can hold an agent between calls.",
          "visual": "Lead-in: a loop pattern of call pills at left and a CallMeter with a cap tick (cap 5) at right, meter counting up "
                    "(ValueTracker) as pills light one by one (illustrative cap 5). At [[budget]]: meter hits 6, the last pill turns HOT "
                    "and a HOT Mono line '[Budget exceeded: 6/5 LLM calls]' appears (illustrative numbers; the format is real). "
                    "At [[pause]]: meter and message fade; a 'pause' symbol (two vertical bars, GRAPH) sits between two pills with "
                    "Mono caption '_debug_event.wait()'."},
     ]},
    # ============================================================================ PART 2: LINES
    {"id": "S04_ChainOfThought", "title": "Standard and Chain of Thought",
     "design": "Open with play_chapter_card(self, 'Part 2', 'Sixteen ways to think'). SectionHeader('Part 2 · Lines', "
               "'Standard, Chain of Thought'). Hero = a prompt panel (DOC) that gains lines; the step chain (numbered ROW "
               "nodes joined by GRAPH arrows). CallMeter stays at 1. Ends with a SERIF italic HILITE motto.",
     "beats": [
         {"id": "b01",
          "text": "Start with the baseline. The standard agent wraps your question as question, blank line, answer, "
                  "[[one]]and makes one call. That is the control group.",
          "visual": "Lead-in: Mono panel appears centre: 'Question: {query}' / '' / 'Answer:' (DOC outline) with label "
                    "'standard agent' above. At [[one]]: panel -> one call_pill -> answer chip (PROJ 'answer'); CallMeter 'LLM calls' "
                    "ticks to 1 at lower right."},
         {"id": "b02",
          "text": "Chain of Thought changes only the prompt. [[inject]]It appends an instruction: think step by step, "
                  "number each step, and give a detailed final answer. [[still]]Still exactly one call.",
          "visual": "Lead-in: the standard panel shifts up; header chip 'Chain of Thought' (ROW). At [[inject]]: three appended Mono "
                    "lines write in below the question, HILITE colour: 'Think step-by-step.' / 'Number each step (Step 1, Step 2, ...).' / "
                    "'Provide a detailed final answer.' (short forms of the real instruction). At [[still]]: CallMeter stays 1, Indicate it."},
         {"id": "b03",
          "text": "But the agent is not blind while it streams. [[regex]]A regular expression watches the text for the word "
                  "Step, and a number. [[new]]Each time the number grows, the agent opens a new step, and emits an event.",
          "visual": "Lead-in: prompt panel moves left & shrinks; at right a growing Mono text stream (3 lines: 'Step 1: ...', "
                    "'Step 2: ...', 'Step 3: ...' with ellipses) revealing line by line from the first sentence. At [[regex]]: "
                    "a magnifier-like rounded rectangle (GRAPH) scans over 'Step 2' and Mono pattern 'Step\\s*(\\d+)' appears "
                    "beneath. At [[new]]: ROW numbered circle nodes 1 -> 2 -> 3 pop below the stream, each landing as its step line appears, "
                    "label 'chain_step event' (MUTED)."},
         {"id": "b04",
          "text": "Those events are what the terminal interface draws as a step diagram. The model's output has not "
                  "changed. The structure is only recovered from it. [[motto]]A chain is a prompt, plus a parser.",
          "visual": "Lead-in: stream text fades; the chain nodes 1->2->3->'final' (PROJ) enlarge to the centre. At [[motto]]: motto in SERIF "
                    "italic HILITE centred below 'A chain is a prompt, plus a parser.' tail <= 2.5 s; fade all."},
     ]},
    {"id": "S05_SelfConsistency", "title": "Self-Consistency",
     "design": "SectionHeader('Part 2 · Lines', 'Self-Consistency'). Hero = five sample cards in a row below the query, "
               "then a vote tally of bars; the last beat is a Terminal with the real raw output. Same CallMeter and "
               "call_pill language; answers A/B are illustrative. Ends with motto.",
     "beats": [
         {"id": "b01",
          "text": "Self-consistency asks the same question several times, and lets the answers vote. [[five]]The default "
                  "is five samples, at temperature zero point seven, so the paths differ.",
          "visual": "Lead-in: query chip 'same question' (ROW) at top centre; a row of call pills grows below in the first sentence. "
                    "At [[five]]: five sample cards fan out in a row (each a rounded PANEL card titled 'path 1'..'path 5' with a call pill "
                    "inside); CallMeter ticks 0->5; small tag 'temperature 0.7' (DOC)."},
         {"id": "b02",
          "text": "Each sample ends with a fixed phrase: Final Answer, colon. [[extract]]The agent extracts whatever "
                  "follows. And if the phrase is missing, it records the word unknown.",
          "visual": "Lead-in: each card shows a Mono tail line 'Final Answer: A' etc. appearing one after another during the first sentence "
                    "(answers A, A, B, A, and card 5 with no phrase; illustrative values). At [[extract]]: answer chips 'A','A','B','A' "
                    "(PROJ outline) lift out of cards 1-4 into a row below; card 5 produces a HOT chip 'Unknown'."},
         {"id": "b03",
          "text": "Then a counter tallies the answers, and the most common one wins. [[tally]]Three votes for A, one for B, "
                  "one unknown. [[win]]A wins, and its count is printed as votes out of samples.",
          "visual": "Lead-in: the five chips slide into three columns (A, B, Unknown) as a tally. At [[tally]]: bars grow (ValueTracker) "
                    "A=3, B=1, Unknown=1 (illustrative). At [[win]]: A bar turns PROJ, others fade to 40%; Mono line "
                    "'Majority Logic: A (3/5 votes)' appears below (format real, numbers illustrative)."},
         {"id": "b04",
          "text": "The repository's raw run shows the catch. [[real]]On the tiny two-seventy-M model, two samples extracted "
                  "unknown, one extracted a literal angle-bracket answer, and the majority was unknown, two out of three. "
                  "[[motto]]A vote is only as good as its extraction.",
          "visual": "Lead-in: tally fades; a Terminal(title='benchmark_output.txt', 5 lines) fades in: 'Sample 1: Unknown', 'Sample 2: Unknown', "
                    "'Sample 3: <answer>', 'Majority Logic: Unknown (2/3 votes)' with first line '[ConsistencyAgent]: ... (k=3)' dimmed. "
                    "At [[real]]: lines reveal staggered with the words; the 'Unknown' and '<answer>' strings take HOT. At [[motto]]: "
                    "terminal fades; motto SERIF italic HILITE 'A vote is only as good as its extraction.'"},
     ]},
    {"id": "S06_Decompose", "title": "Decomposed and Least-to-Most",
     "design": "SectionHeader('Part 2 · Lines', 'Decomposed, Least-to-Most'). Hero = a vertical list of 5 sub-task rows (real titles "
               "from the README Tokyo example) joined by a growing 'context' bar (DOC rectangle). Second half: a rising "
               "staircase for least-to-most with a dashed empty 'synthesis' slot. Ends with motto.",
     "beats": [
         {"id": "b01",
          "text": "Decomposed prompting makes one call to split the problem into a numbered list. "
                  "[[tasks]]Each non-empty line of the reply becomes a sub-task.",
          "visual": "Lead-in: query chip 'Plan a 3-day Tokyo itinerary' (ROW) top-left -> call_pill -> a plan blob. At [[tasks]]: five sub-task "
                    "rows stack down the centre (RowTable-like cards with number + title; real titles README.md:646-650): "
                    "'1 Define the Scope', '2 Identify Key Historical Sites', '3 Determine Traveler's Interests', "
                    "'4 Outline the Itinerary', '5 Estimate Duration'. Each starts as a dim PENDING outline."},
         {"id": "b02",
          "text": "Then it solves them one at a time. [[ctx]]Every prompt carries a context string, and after each task, "
                  "the task and its result are appended to it. [[grow]]So the context grows with every step.",
          "visual": "Lead-in: sub-task rows shift left; at right a tall empty DOC rectangle labelled 'context' (MUTED). Task 1 turns HILITE "
                    "(running), a call pill pulses beside it. At [[ctx]]: a thin arrow from task 1 into the context bar and the bar fills "
                    "a first slice. At [[grow]]: tasks 2..5 complete in quick succession (rows turn PROJ outline), the context bar grows "
                    "(ValueTracker) to full height."},
         {"id": "b03",
          "text": "A last call reads all those results, and synthesizes the final answer. [[easy]]Least-to-most uses "
                  "the same skeleton, with two differences. It asks for sub-questions from easiest to hardest, "
                  "[[nosyn]]and there is no synthesis call. The last answer is the output.",
          "visual": "Lead-in: the context bar feeds a final call pill -> PROJ 'final answer' chip (first sentence); then everything slides up "
                    "and shrinks. At [[easy]]: a rising staircase of 4 steps (ROW to HILITE gradient) with labels 'easy' at the bottom and "
                    "'hard' at the top, history shown as Q/A pairs stacking left. At [[nosyn]]: a dashed FAINT outline slot labelled "
                    "'synthesis call' sits at the end with a diagonal line through it, and the top step turns PROJ 'last answer'."},
         {"id": "b04",
          "text": "In the raw run on the small model, the sub-tasks got replies like: [[ok]]Okay, I understand. "
                  "The plan was fine. The solving was not. [[motto]]Decomposition is only as good as the model's plan.",
          "visual": "Lead-in: staircase fades; Terminal(title='benchmark_output.txt') of 4 lines revealing: '1.  **Define the Scope:** ...' -> "
                    "'Result for ...: Okay, I understand.' (real: benchmark_output.txt:62-63) with two more Task/Result pairs. At [[ok]]: "
                    "'Okay, I understand.' strings take HOT. At [[motto]]: motto SERIF italic HILITE."},
     ]},
    # ============================================================================ PART 2: TREES
    {"id": "S07_TreeOfThoughts", "title": "Tree of Thoughts",
     "design": "SectionHeader('Part 2 · Trees', 'Tree of Thoughts'). Hero = a breadth-first tree drawn left to right, 3 levels, "
               "root = ROW query node, thought nodes = circles with a score label, edges GRAPH, DOC call pills on edges, pruned "
               "nodes HOT, best path HILITE. Uses the REAL raw scores of benchmark_output.txt (TOT_RAW_SCORES in script.py); "
               "parent attribution of level-2 and level-3 scores is illustrative. CallMeter counts to 16. Uses _shared.thought_node / "
               "connect(). Ends with motto.",
     "beats": [
         {"id": "b01",
          "text": "Tree of Thoughts explores before it commits. The tree has width two and depth three, "
                  "[[bfs]]and the search is breadth-first.",
          "visual": "Lead-in: root node (ROW, 'query') appears at the left centre (x=-5.2,y=0) with two chips 'width 2' and 'depth 3' (GRAPH) above. "
                    "At [[bfs]]: three faint vertical level guides (FAINT) at x=-1.7, 1.8, 5.2 labelled 'level 1','level 2','level 3' "
                    "sweep in from left to right."},
         {"id": "b02",
          "text": "At each level, every surviving thought is asked for two options. [[expand]]At level one, one call, "
                  "two children. [[score]]Then each child gets its own call, that must answer with a number from "
                  "zero to one.",
          "visual": "Lead-in: root's call pill pulses at the edge. At [[expand]]: two child thought nodes pop at level 1 with edges. "
                    "At [[score]]: two more call pills, then score labels appear beside nodes: 0.0 and 1.0 (real raw scores). "
                    "CallMeter 'LLM calls' counts 0->3."},
         {"id": "b03",
          "text": "Then it prunes. [[sort]]Sort by score, keep the top two, mark the rest pruned. [[level2]]At level two, "
                  "two parents propose children, and everything is scored again. [[prune]]In the raw run, a child scoring "
                  "zero point one is dropped.",
          "visual": "Lead-in: a small Mono caption 'keep top width' near the level-1 guide. At [[sort]]: both level-1 nodes pass (illustrative: width 2 keeps both). "
                    "At [[level2]]: three level-2 children appear (raw run had three scores) with scores 1.0, 1.0, 0.1; CallMeter to 9. At [[prune]]: "
                    "the 0.1 node turns HOT and fades to 25% with a small 'pruned' tag."},
         {"id": "b04",
          "text": "Level three repeats it. After the last level, the first survivor is the best path. [[final]]One "
                  "final call, with a system prompt that calls the model a logic engine, writes the answer from that trace.",
          "visual": "Lead-in: four level-3 leaves appear, all scored 1.0 (real raw output; INK) while two are marked pruned (HOT tag; ties keep the first two). "
                    "At [[final]]: the first survivor path root->...->leaf lights HILITE; a final call pill labelled 'logic engine' leads to a PROJ "
                    "'final answer' chip. CallMeter reaches 15 then 16."},
         {"id": "b05",
          "text": "Count the calls. One expand and two scores at level one. Two expands and four scores at levels two "
                  "and three. Plus the final. [[sixteen]]Sixteen calls for one answer. The metadata admits it: "
                  "[[cost]]high token cost. [[motto]]Explore, score, prune, then write.",
          "visual": "Lead-in: tree dims to 40%; at centre a three-row tally appears: 'level 1: 1 + 2', 'level 2: 2 + 4', 'level 3: 2 + 4', "
                    "'final: 1' (DOC). At [[sixteen]]: a big DecimalNumber counts to 16 (ValueTracker, HILITE) with caption 'LLM calls, width 2, depth 3'. "
                    "At [[cost]]: quote chip 'High token cost' (MUTED, source: agent_metadata.py) with HOT underline. At [[motto]]: motto "
                    "SERIF italic HILITE; fade all."},
     ]},
    {"id": "S08_MonteCarlo", "title": "Monte Carlo Tree Search",
     "design": "SectionHeader('Part 2 · Trees', 'MCTS'). Hero = a growing tree (same drawing language as S07 via _shared thought_node/connect) "
               "plus a 4-chip phase bar along the bottom (Select, Expand, Simulate, Backpropagate) that lights in sequence, and "
               "wins/visits labels that tick with ValueTrackers. A MathTex UCB1 formula centred in the formula beat. Illustrative node scores.",
     "beats": [
         {"id": "b01",
          "text": "Monte Carlo tree search grows its tree one node at a time. [[defaults]]The defaults: twenty simulations, "
                  "at most two children per node, and an exploration constant of one point four one four.",
          "visual": "Lead-in: root node 'N0' (ROW, 'query') at top centre, with label 'visits 0 · wins 0' (MUTED). At [[defaults]]: three chips line up "
                    "above/beside: '20 simulations', '2 children max', 'c = 1.414' (GRAPH)."},
         {"id": "b02",
          "text": "Each simulation has four phases. [[select]]Selection: walk down from the root, choosing children by "
                  "U C B one, until you reach a node that can still grow. [[expand]]Expansion: one call, at temperature "
                  "zero point eight, writes one new reasoning step.",
          "visual": "Lead-in: phase bar of four chips appears at bottom (y=-2.9): 'Select', 'Expand', 'Simulate', 'Backpropagate' (FAINT). "
                    "A small existing tree (root + 2 children, one with 1 child; illustrative) is on screen. At [[select]]: chip 'Select' lights HILITE; "
                    "a HILITE path pulses from the root down to a node with fewer than two children. At [[expand]]: chip 'Expand' lights; "
                    "a call pill and a new child node appear at that node (new node DOC outline) with caption 'temperature 0.8'."},
         {"id": "b03",
          "text": "Simulation here is not a random rollout. [[sim]]It is one call that rates the path, zero to one. "
                  "[[back]]Then backpropagation: every ancestor gets one more visit, and the score added to its wins.",
          "visual": "Lead-in: caption 'not a random rollout' (MUTED) near the Simulate chip while the new node idles. At [[sim]]: chip 'Simulate' lights, a "
                    "call pill, the new node gets score 0.8 (illustrative) in PROJ. At [[back]]: chip 'Backpropagate' lights; a HILITE pulse travels from the "
                    "new node up through every ancestor and each ancestor's 'visits n · wins w' label ticks (ValueTracker, +1 visit, +0.8 wins)."},
         {"id": "b04",
          "text": "The selection score balances two things. [[exploit]]The first term is the average score so far. "
                  "[[explore]]The second grows for nodes visited less often. And an unvisited node scores infinity, "
                  "so everything gets tried.",
          "visual": "Lead-in: tree fades to 25%; centred MathTex $\\frac{w}{n} + c\\sqrt{\\frac{\\ln N}{n}}$ writes in (first sentence), size ~60. "
                    "At [[exploit]]: first term gets a PROJ underline + label 'average score'. At [[explore]]: second term gets HILITE underline + "
                    "label 'grows when n is small'. Last sentence: small Tx(r'n = 0 \\; \\text{gives} \\; \\infty') beneath (no arrow glyph in CMU Serif)."},
         {"id": "b05",
          "text": "After twenty rounds, the agent walks down from the root, always taking the child with the highest "
                  "win rate, [[final]]and writes the final answer from that path. [[count]]Twenty rounds of two calls, plus one: "
                  "forty-one calls. [[motto]]Let the scores decide where to look next.",
          "visual": "Lead-in: full 20-node tree reappears (a bushy tree, illustrative shape, 21 nodes) with visits/wins labels dimmed. A HILITE best path "
                    "descends root->leaf choosing highest win rate (first sentence). At [[final]]: call pill -> PROJ 'final answer'. At [[count]]: "
                    "big DecimalNumber counts 0->41 (ValueTracker) caption '20 x 2 + 1 LLM calls'. At [[motto]]: motto SERIF italic HILITE."},
     ]},
    # ============================================================================ PART 2: LOOPS & CONVERSATIONS
    {"id": "S09_SelfCorrection", "title": "Reflection, refinement, pipeline",
     "design": "SectionHeader('Part 2 · Loops', 'Reflection, Refinement, Pipeline'). Hero = a loop diagram (Draft -> Critique -> Improve with "
               "a return arrow), then a score gauge with a 0.9 threshold line (illustrative scores), then a five-stage pipeline strip. "
               "Uses call_pill and CallMeter. Ends with motto.",
     "beats": [
         {"id": "b01",
          "text": "Three agents share one idea: write, judge, rewrite. Self-reflection drafts an answer, then asks the "
                  "model to review it. [[loop]]If there are errors, they go back into a prompt that asks for the corrected "
                  "answer. [[five]]At most five turns.",
          "visual": "Lead-in: three DOC boxes appear in a triangle: 'Draft' (top-left), 'Critique' (right), 'Improve' (bottom-left) joined by GRAPH arrows as "
                    "the first sentences are spoken. At [[loop]]: HILITE pulse runs Critique -> Improve -> Critique, a return arrow labelled 'errors' (HOT). "
                    "At [[five]]: five small turn dots under the loop fill one by one; label 'max_turns = 5'."},
         {"id": "b02",
          "text": "The loop has one exit. [[correct]]If the critique is just the word CORRECT, under twenty characters, "
                  "the agent stops. [[ret]]Anything longer is treated as a list of errors.",
          "visual": "Lead-in: loop diagram moves left; a Critique output panel appears at right with Mono text 'CORRECT' growing (PROJ). At [[correct]]: a PROJ arrow "
                    "exits the loop to a 'final answer' chip; Mono rule 'len(critique) < 20' (MUTED) beneath. At [[ret]]: the panel is replaced "
                    "(FadeOut then FadeIn) by a longer paragraph blob with two bullet lines (HOT) and the arrow goes back into the loop."},
         {"id": "b03",
          "text": "The refinement loop makes the critic quantitative. It must reply with a line that says SCORE, and a "
                  "number, then a line that says FEEDBACK. [[parse]]A parser reads the score, and if it cannot find one, "
                  "assumes point five.",
          "visual": "Lead-in: Mono panel with two lines 'SCORE: 0.7' / 'FEEDBACK: ...' (format real, 0.7 illustrative) writes in at centre-left. At [[parse]]: "
                    "regex-highlight of '0.7' (HILITE) lifts out into a horizontal gauge at right (a vertical threshold line at 0.9 labelled "
                    "'threshold 0.9'), with a MUTED note 'no score found -> 0.5' beneath."},
         {"id": "b04",
          "text": "Below the threshold of zero point nine, the refiner rewrites with the feedback, for up to ten rounds. "
                  "[[accept]]At or above it, the draft is accepted. [[stages]]The complex pipeline stacks five of those "
                  "loops: technical accuracy, structure and clarity, technical depth, examples and analogies, and professional polish.",
          "visual": "Lead-in: gauge needle (ValueTracker) moves 0.55 -> 0.78 across two refine loops (illustrative scores) while a small 'iteration n' counter ticks. "
                    "At [[accept]]: needle crosses 0.9 (0.92 illustrative), gauge and chip turn PROJ 'ACCEPTED'. At [[stages]]: gauge shrinks into one of five "
                    "stage chips that build in a row across the screen: 'Technical Accuracy', 'Structure & Clarity', 'Technical Depth', "
                    "'Examples & Analogies', 'Professional Polish' (two rows ok; GRAPH outline, number badges)."},
         {"id": "b05",
          "text": "Each stage gets up to three rounds, then hands its draft to the next. [[guard]]And a guard refuses a "
                  "refiner reply that looks like a placeholder, keeping the previous draft instead. "
                  "[[calls]]At most thirty-one calls. [[motto]]Judge, rewrite, repeat.",
          "visual": "Lead-in: five stages with small loop arrows and '3x' badges, a HILITE draft marker moves stage to stage. At [[guard]]: a shield-like chip 'GUARD' "
                    "(HOT outline) catches a placeholder reply 'I'm ready ...' (Mono, HOT) between stage 3 and 4; draft marker stays. At [[calls]]: "
                    "CallMeter counts to 31 (ValueTracker) with caption '1 + 5 x 3 x 2, at most'. At [[motto]]: motto SERIF italic HILITE."},
     ]},
    {"id": "S10_Debate", "title": "Adversarial debate",
     "design": "SectionHeader('Part 2 · Conversations', 'Adversarial Debate'). Hero = two speech bubbles (PRO left in PROJ outline, CON right in HOT outline... "
               "use GRAPH/DOC if HOT is wrong semantically: PRO = ROW, CON = DOC) and a JUDGE panel centred below. Three-round strip at the end. "
               "Uses call pills.",
     "beats": [
         {"id": "b01",
          "text": "Debate turns one model into three voices. In each round, [[pro]]the pro side argues for the position, "
                  "and then [[con]]the con side reads that argument, and rebuts it.",
          "visual": "Lead-in: query chip 'question' (ROW) at top; two empty speech bubbles appear left ('PRO') and right ('CON'), plus a centred 'JUDGE' "
                    "panel below, as the first sentence is spoken. At [[pro]]: PRO bubble fills with 3 text-line placeholders + call pill. At [[con]]: "
                    "an arrow from PRO to CON ('sees the argument'), CON bubble fills."},
         {"id": "b02",
          "text": "Then a judge call must answer in a fixed format: pro score, con score, winner, and commentary, "
                  "with scores from zero to ten. [[fallback]]If a score is missing, it defaults to five. If no winner is "
                  "named, the higher score wins.",
          "visual": "Lead-in: the JUDGE panel enlarges to centre and a Mono card writes in four lines: 'PRO_SCORE: <number>' / 'CON_SCORE: <number>' / "
                    "'WINNER: <PRO or CON>' / 'COMMENTARY: <brief explanation>' (real format). At [[fallback]]: two small chips attach: "
                    "'missing score -> 5' and 'no winner -> higher score wins' (GRAPH)."},
         {"id": "b03",
          "text": "Later rounds feed everything back. [[carry]]Each side sees the previous arguments and the judge's "
                  "commentary, and is told to build on its strongest points. [[three]]Three rounds, by default.",
          "visual": "Lead-in: PRO/CON/JUDGE trio shrinks into a row labelled 'round 1' at left. At [[carry]]: arrows carry 'arguments + judge said' forward into a "
                    "'round 2' trio. At [[three]]: 'round 3' trio appears; round counter 1->3 ticks (ValueTracker)."},
         {"id": "b04",
          "text": "A final call reads every round, and writes a balanced answer. [[calls]]Three rounds of three calls, "
                  "plus one: ten calls. [[motto]]Two sides, one judge, one synthesis.",
          "visual": "Lead-in: three rounds converge into a call pill -> PROJ 'balanced answer' chip. At [[calls]]: CallMeter counts to 10 (ValueTracker), caption "
                    "'3 x 3 + 1'. At [[motto]]: motto SERIF italic HILITE."},
     ]},
    {"id": "S11_QuestionsAndAnalogies", "title": "Socratic and Analogical",
     "design": "SectionHeader('Part 2 · Conversations', 'Socratic, Analogical'). Hero 1 = a stack of Q -> A -> 'narrows to' triples; hero 2 = a "
               "four-step vertical flow with a mapping graph (target problem, abstract structure, three analog domains, one chosen). "
               "Domain names are generic placeholders. Ends with motto.",
     "beats": [
         {"id": "b01",
          "text": "The Socratic agent answers by asking. Each round, it generates one clarifying question, "
                  "[[probe]]that probes an assumption, a definition, or a sub-problem.",
          "visual": "Lead-in: query chip (ROW) at top-left; a first row 'Q1' appears with a call pill and a short question bar. At [[probe]]: three tiny "
                    "tags fly in next to the question: 'assumption', 'definition', 'sub-problem' (GRAPH)."},
         {"id": "b02",
          "text": "Then it answers its own question, and a third call states, in one sentence, what that exchange narrows "
                  "down. [[chain]]All of it goes into the context for the next question. Five rounds, then a synthesis call.",
          "visual": "Lead-in: row 1 completes as a triple of cards: 'Q' (ROW), 'A' (DOC), 'narrows to' (PROJ outline), each with a call pill; "
                    "three calls counted by a CallMeter. At [[chain]]: the triple slides up into a stack and rows 2-5 repeat compactly "
                    "(five stacked triples as thin bars), an arrow labelled 'context' loops from the stack back to the next Q; then a final "
                    "'synthesis' pill. CallMeter counts to 16 (5 x 3 + 1)."},
         {"id": "b03",
          "text": "The analogical agent works in four calls. [[structure]]First, describe the abstract structure of the problem, "
                  "without solving it. [[gen]]Second, invent three analogous problems from different domains. "
                  "[[pick]]Third, choose the best one, and transfer its solution. [[synth]]Fourth, synthesize the answer.",
          "visual": "Lead-in: stack fades; four numbered steps appear vertically at left as chips (1 identify, 2 generate, 3 transfer, 4 synthesize). Right: "
                    "mapping graph. At [[structure]]: 'target problem' node (ROW) links to an 'abstract structure' node (GRAPH). At [[gen]]: three "
                    "analog nodes 'domain A', 'domain B', 'domain C' (DOC) fan out. At [[pick]]: B lights HILITE and a mapping arrow carries "
                    "'solution' back to the target. At [[synth]]: PROJ 'answer' chip."},
         {"id": "b04",
          "text": "Both are conversations the model has with itself. The Socratic agent narrows the problem. "
                  "The analogical agent borrows a solution. [[motto]]Ask, or borrow.",
          "visual": "Lead-in: mapping graph shrinks left; on the right the Socratic stack returns in miniature; two captions 'narrows' (PROJ) and "
                    "'borrows' (DOC) label them. At [[motto]]: motto SERIF italic HILITE 'Ask, or borrow.'"},
     ]},
    # ============================================================================ PART 2: TOOLS
    {"id": "S12_ToolsAndCode", "title": "ReAct and Recursive",
     "design": "SectionHeader('Part 2 · Tools', 'ReAct, Recursive'). Hero 1 = a Thought/Action/Observation cycle with a red stop line cutting "
               "generation; three tool cards. Hero 2 = a CodeBlock the model writes plus a small 'env' panel. Raw run is a real Terminal "
               "from benchmark_output.txt. Ends with motto.",
     "beats": [
         {"id": "b01",
          "text": "ReAct lets the model act. The system prompt lists three tools: web search, calculate, and search for "
                  "definitions. [[step]]Each step, the model writes a thought and an action, with the input in square brackets.",
          "visual": "Lead-in: three tool chips appear in a row at top (Mono): 'web_search[query]', 'calculate[expression]', 'search[query]' (GRAPH outline). "
                    "At [[step]]: a Mono panel at centre writes 'Thought: I need to check current information.' / "
                    "'Action: web_search[current CEO of Google]' (README example; Action line HILITE)."},
         {"id": "b02",
          "text": "The trick is a stop sequence. [[stop]]Generation halts at the word Observation, so the model cannot "
                  "invent what a tool returned. [[tool]]The agent runs the tool itself, and appends the real result.",
          "visual": "Lead-in: text stream of Thought/Action extends to the right to 'Observation:' (the word turns HOT). At [[stop]]: a vertical HOT cut line "
                    "slams at 'Observation:' and the text after it (a ghosted invented sentence) fades away with a small label 'stop=[\"Observation:\"]'. "
                    "At [[tool]]: a GRAPH box 'agent runs tool' appends a PROJ 'Observation: ...' line (real tool result), "
                    "an arrow loops back up to the next Thought."},
         {"id": "b03",
          "text": "The tools are plain. [[calc]]Calculate never calls eval. It walks a restricted syntax tree, allows only "
                  "arithmetic and four helper functions, and caps expressions at five hundred characters. "
                  "[[web]]Web search posts to Duck Duck Go, and scrapes the top two snippets. [[wiki]]Search asks Wikipedia, "
                  "with a tiny fallback dictionary.",
          "visual": "Lead-in: the cycle shrinks to the top strip; three tool cards build in a row below (DocCard-like, flat fields), staggered: "
                    "At [[calc]]: 'calculate' card shows 'no eval · AST walk · abs round min max · 500 chars'. At [[web]]: 'web_search' card shows "
                    "'DuckDuckGo HTML · top 2 snippets'. At [[wiki]]: 'search' card shows 'Wikipedia API · fallback dict'."},
         {"id": "b04",
          "text": "Five steps at most. In the repository's raw run on the tiny model, [[one]]step one worked: the search "
                  "returned Sundar Pichai. [[two]]Steps two and three failed with: unknown tool.",
          "visual": "Lead-in: tool cards fade; Terminal(title='benchmark_output.txt') appears with real lines: '--- Step 1 ---', 'Agent: Action: web_search[current CEO of Google]', "
                    "'Running web_search...', 'Observation: [1] Sundar Pichai - Wikipedia: ...', '--- Step 2 ---', 'Observation: Unknown tool' (lines 127-146, "
                    "abbreviated with '...' only where marked). At [[one]]: step 1 lines reveal, PROJ. At [[two]]: step 2/3 lines reveal, 'Unknown tool' HOT."},
         {"id": "b05",
          "text": "The recursive agent acts with code. [[code]]The model writes Python inside a code fence. The agent runs it "
                  "with an empty builtins table, the question in a variable called input, and a helper called sub L L M. "
                  "[[final]]When the code sets final answer, the loop ends. Eight steps at most, thirty seconds per run. "
                  "[[motto]]Let the model write. Let the agent run.",
          "visual": "Lead-in: Terminal fades; CodeBlock(python, title='what the model writes') appears left: 'answer = sub_llm(INPUT)' / 'FINAL_ANSWER = answer' "
                    "(the repo's own system-prompt example, recursive.py). At [[code]]: right-hand 'env' panel with Mono lines "
                    "'__builtins__ = {}', 'INPUT = query', 'sub_llm(prompt)' (GRAPH) and an arrow from code into env. At [[final]]: FINAL_ANSWER line "
                    "highlights HILITE, a PROJ 'done' chip; chips 'max 8 steps' and '30 s' (HOT outline). At [[motto]]: motto SERIF italic HILITE."},
     ]},
    # ============================================================================ PART 3
    {"id": "S13_Router", "title": "Choosing and composing",
     "design": "Open with play_chapter_card(self, 'Part 3', 'Putting it to work'). SectionHeader('Part 3 · Choosing and composing', "
               "'MetaReasoningAgent'). Hero = the routing RowTable (category -> strategy) with a highlight row; then a three-chip chain. "
               "Uses call pills.",
     "beats": [
         {"id": "b01",
          "text": "Sixteen strategies raise a question: which one? The meta agent answers with one call. "
                  "[[classify]]It classifies the query into one of eleven categories, with a confidence and a reason.",
          "visual": "Lead-in: query chip 'your question' (ROW) -> call pill 'classify' -> a classifier box (GRAPH). At [[classify]]: eleven category chips fan "
                    "out in a ring/grid (math, logic, creative, factual, multi_step, code, debate_worthy, analogical, philosophical, planning, general); "
                    "one lights HILITE with 'confidence' and 'reason' tags (MUTED)."},
         {"id": "b02",
          "text": "Then a routing table, plain Python, maps the category to a strategy. [[table]]Math goes to chain of "
                  "thought. Logic, to tree of thoughts. Factual, to ReAct. Code, to recursive. Philosophical, to Socratic. "
                  "[[general]]Anything unrecognized falls back to general, which is chain of thought.",
          "visual": "Lead-in: category chips collapse into a RowTable(['category','strategy'], ROUTING first 8 rows: math cot, logic tot, creative reflection, factual react, "
                    "code recursive, philosophical socratic, planning least_to_most, general cot), left of centre. At [[table]]: row highlights step through math, "
                    "logic, factual, code, philosophical in time with the words (row_rect HILITE; scale with table). At [[general]]: general row lights PROJ, "
                    "and a dashed arrow from an 'unrecognized' chip (HOT) points into it."},
         {"id": "b03",
          "text": "The chosen agent runs, and its events are forwarded, so the caller sees one stream. "
                  "[[reco]]There is also a recommender that makes no model call at all: keyword patterns, scored by regular expressions.",
          "visual": "Lead-in: table shrinks left; a Terminal with two lines '--- Delegating to ToTAgent ---' (real format; agent name illustrative) and "
                    "'[Step 1/3 - Exploring branches]' appears; agent box emits a single stream arrow. At [[reco]]: a second small panel 'recommender' with Mono "
                    "'riddle|puzzle|jug' with an arrow to 'tot' (GRAPH), tag 'no LLM call' (PROJ)."},
         {"id": "b04",
          "text": "Strategies also compose. [[chain]]An agent chain pipes the output of one into the next, as previous analysis. "
                  "[[circuit]]Circuits are named templates: deep analysis is decomposed, then chain of thought, then reflection. "
                  "[[ens]]And an ensemble can vote across strategies, clustering answers by embedding similarity.",
          "visual": "Lead-in: panels fade; at [[chain]]: two chips 'decomposed' -> 'reflection' joined by a labelled arrow 'Previous analysis:' (DOC). At [[circuit]]: the "
                    "chain extends to three chips 'decomposed' -> 'cot' -> 'reflection' under the heading 'deep_analysis' (GRAPH). At [[ens]]: three answer chips cluster by "
                    "proximity into a bigger cluster with a vote count (2 of 3; illustrative) and label 'similarity 0.85'."},
     ]},
    {"id": "S14_Surfaces", "title": "Three ways in",
     "design": "SectionHeader('Part 3 · Surfaces', 'Gateway, CLI, TUI'). Hero 1 = a Terminal with the server command and curl; hero 2 = endpoint "
               "RowTable; hero 3 = menu mock; hero 4 = a 7-tile grid of TUI views and a 4x4 grid of 16 agent cells. All text from README/code.",
     "beats": [
         {"id": "b01",
          "text": "Surface one: the gateway. [[serve]]Run the server, point any Ollama client at port eighty eighty, and "
                  "put a plus and a strategy on the model name. [[curl]]A single curl call is all it takes.",
          "visual": "Lead-in: Terminal fades in. At [[serve]]: line '$ agent-reasoning-server --port 8080'. At [[curl]]: lines "
                    "'$ curl http://localhost:8080/api/generate \\\\' / '  -d '{\"model\": \"gemma3:270m+cot\",' / '       \"prompt\": \"Why is the sky blue?\"}'' "
                    "(README example; keep valid quoting; recolour continuation lines INK) and the '+cot' chars get a GRAPH highlight."},
         {"id": "b02",
          "text": "The gateway also lists its agents with descriptions, can send structured events instead of text, and "
                  "has debug endpoints for stepping. [[loop]]It binds to loopback by default, because it has no authentication, "
                  "and the recursive strategy runs model-written Python.",
          "visual": "Lead-in: Terminal slides up; RowTable(['endpoint','what'], [['/api/generate','stream text'],['/api/tags','model+strategy list'],"
                    "['/api/agents','agents + metadata'],['/api/generate_structured','stream events'],['/api/debug/*','step through calls']]) builds row by row. "
                    "At [[loop]]: a Chip '127.0.0.1' (HOT outline) and a lock-like glyph appear with Mono caption 'unauthenticated; recursive runs Python'."},
         {"id": "b03",
          "text": "Surface two: the command-line menu. Pick an agent and chat. [[metrics]]Every answer shows time to first token, "
                  "total time, and tokens per second. [[arena]]Arena mode runs every strategy on one query. [[duel]]Head-to-head puts two side by side.",
          "visual": "Lead-in: a menu panel fades in (questionary-style list, from agent_cli.py:1799-1823): 'Standard Agent - Direct generation', 'Chain of Thought (CoT) - "
                    "Step-by-step reasoning', 'Tree of Thoughts (ToT) - Branching exploration', 'ReAct (Tools + Web) - Reason + Act', '... ', 'HEAD-TO-HEAD: Compare Two Agents', "
                    "'ARENA: Run All Compare', 'BENCHMARKS: Performance Testing'; a PROJ '>' selector moves down. At [[metrics]]: a metrics bar "
                    "'TTFT · total · tokens/s' (MUTED) appears below the menu. At [[arena]]: selector rests on ARENA row (HILITE). At [[duel]]: on HEAD-TO-HEAD."},
         {"id": "b04",
          "text": "Surface three: a terminal interface in Go, built on Bubble Tea. [[views]]Seven views: chat, arena, duel, "
                  "debugger, benchmarks, sessions, and an agent guide. [[viz]]Press V, and the stream becomes a diagram: "
                  "trees for tree of thoughts, swimlanes for ReAct, vote tallies for consistency.",
          "visual": "Lead-in: menu fades; header 'Go · Bubble Tea · Lipgloss' (MUTED). At [[views]]: seven tile chips appear in two rows: Chat, Arena, Duel, "
                    "Debugger, Benchmarks, Sessions, Agent Guide (GRAPH outline). At [[viz]]: tiles shrink to the left; three mini-diagrams build at "
                    "right with labels: a mini tree 'tot', a two-lane swimlane 'react', a vote bar 'consistency'; Mono key chip 'v'."},
         {"id": "b05",
          "text": "The debugger pauses between model calls, and lets you step forward, step back, or run to the end. "
                  "[[grid]]And arena mode races all sixteen agents in a four by four grid.",
          "visual": "Lead-in: mini diagrams fade; a row of four key chips appears: 'n step', 'b back', 'c continue', 'i inspect' (Mono, GRAPH) with a call pill "
                    "pausing between two pills. At [[grid]]: a 4x4 grid of 16 cells builds (cell labels = the 16 strategy ids from AGENT_METADATA, "
                    "Mono size 20; compact) and progress bars fill at different speeds (ValueTrackers), a 'leaderboard' line at the bottom."},
     ]},
    # ============================================================================ PART 4
    {"id": "S15_TheNumbers", "title": "The accuracy table",
     "design": "Open with play_chapter_card(self, 'Part 4', 'The numbers'). SectionHeader('Part 4 · Accuracy', 'qwen3.5:9b · README.md'). "
               "Hero = _shared.HBars horizontal ranked bar chart of ACCURACY avg (script.py), a vertical dashed baseline at 81.3 (HILITE), "
               "bars above baseline PROJ, below HOT. The last beat swaps to a grouped comparison Standard vs Chain of Thought on the three "
               "datasets. Same HBars orientation as S16.",
     "beats": [
         {"id": "b01",
          "text": "The README reports one full evaluation: a nine-point-seven-billion-parameter Qwen model, "
                  "and fifty questions from each dataset. [[datasets]]G S M eight K for grade-school math, M M L U for "
                  "knowledge, and A R C Challenge for science.",
          "visual": "Lead-in: Mono chip 'qwen3.5:9b · 9.7B · Q4_K_M' (ROW) at top centre, '50 questions each' (MUTED) below. At [[datasets]]: three dataset chips "
                    "appear in a row at centre in time with the words: 'GSM8K  math', 'MMLU  knowledge', 'ARC-Challenge  science' (GRAPH)."},
         {"id": "b02",
          "text": "The baseline, standard generation, averages eighty-one point three percent. [[std]]It scores ninety-six on "
                  "math, but only sixty-six on M M L U.",
          "visual": "Lead-in: HBars frame appears (axis 0-100) and the Standard bar grows to 81.3 (ValueTracker) with a dashed HILITE baseline line at 81.3 "
                    "labelled 'baseline 81.3'. At [[std]]: three small stat chips next to the bar: 'GSM8K 96.0', 'MMLU 66.0', 'ARC-C 82.0' (the MMLU chip is HOT outline)."},
         {"id": "b03",
          "text": "Chain of thought tops the chart, at eighty-eight point seven. [[rec]]Recursive follows at eighty-seven "
                  "point three. [[tie]]Self-consistency and tree of thoughts tie at eighty-six point seven.",
          "visual": "Lead-in: stat chips fade; the bar for Chain of Thought grows above the baseline (PROJ) to 88.7 with its name in INK. At [[rec]]: Recursive bar "
                    "grows to 87.3. At [[tie]]: Self-Consistency and Tree of Thoughts bars grow together to 86.7 with a small 'tie' bracket."},
         {"id": "b04",
          "text": "Then the bars below the baseline. [[below]]Self-reflection, eighty point seven. Refinement and Socratic, "
                  "seventy-eight. Debate, seventy-two point seven. Decomposed, sixty-seven point three. And ReAct, "
                  "sixty-six point seven.",
          "visual": "Lead-in: chart shifts up slightly. At [[below]]: remaining six bars grow one after another down the chart in time with the names "
                    "(Self-Reflection 80.7, Refinement Loop 78.0, Socratic 78.0, Debate 72.7, Decomposed 67.3, ReAct 66.7), HOT colour (below baseline). "
                    "A bracket 'below the baseline' (HOT) spans them."},
         {"id": "b05",
          "text": "The README's own reading: reasoning helps most on knowledge. [[mmlu]]Chain of thought adds sixteen points on "
                  "M M L U over standard, [[arc]]and eight on A R C. [[gsm]]On math, standard already scores ninety-six. Recursive, tree of "
                  "thoughts, and self-reflection only tie it.",
          "visual": "Lead-in: ranked chart fades; a grouped chart appears: three clusters (GSM8K, MMLU, ARC-C), each with Standard (MUTED/INK outline) and "
                    "Chain of Thought (ROW) bars on a 0-100 axis, drawn as horizontal bars, six rows. "
                    "At [[mmlu]]: MMLU pair grows 66.0 -> 82.0 with a '+16' PROJ tag. At [[arc]]: ARC pair 82.0 -> 90.0 '+8'. At [[gsm]]: GSM8K pair "
                    "96.0 vs 94.0, a HILITE note '96 · tied by Recursive, ToT, Reflection'."},
     ]},
    {"id": "S16_TheCosts", "title": "The cost and the catch",
     "design": "SectionHeader('Part 4 · Cost', 'arena_report.md · benchmark_output.txt'). Hero 1 = HBars of ARENA_SECONDS (same geometry as S15); "
               "hero 2 = HBars of CALLS (derived, upper bounds drawn lighter with '≤' via Tx); hero 3 = real Terminal of the tiny-model ToT run. "
               "Last beat = three 'where the repo disagrees with itself' chips.",
     "beats": [
         {"id": "b01",
          "text": "Accuracy is only half the bill. The arena report ran nine strategies on one question, with Gemma three: "
                  "what is the meaning of life? [[fast]]Standard took nine point eight seconds. Chain of thought, ten. "
                  "[[mid]]Consistency, twenty-four. Tree of thoughts, thirty-three. [[slow]]Least-to-most, sixty-seven. "
                  "Decomposed, ninety-seven.",
          "visual": "Lead-in: header chips 'gemma3:latest' and 'What is the meaning of life?' (ROW). HBars frame (axis in seconds) appears. At [[fast]]: bars for Recursive 0.84, "
                    "Reflection 8.26, ReAct 8.54, Standard 9.75, Chain of Thought 10.21 grow (ValueTracker). At [[mid]]: Consistency 23.61 and Tree of "
                    "Thoughts 32.82. At [[slow]]: Least-to-Most 67.33 and Decomposed 97.29 (HOT)."},
         {"id": "b02",
          "text": "Why the spread? Count the calls. [[calls]]One call for standard and chain of thought. Sixteen for tree of "
                  "thoughts. Forty-one for Monte Carlo tree search. And up to thirty-one for the pipeline. "
                  "Those counts are read from the code, not reported by the repository.",
          "visual": "Lead-in: seconds chart fades; header 'LLM calls per query (derived from the code)' (HEADING-ish). At [[calls]]: HBars of CALLS grow in time with the words: "
                    "Standard 1, Chain of Thought 1, Analogical 4, Self-Consistency 5, Debate 10, Self-Reflection up to 11, Tree of Thoughts 16, Socratic 16, "
                    "Refinement Loop up to 21, Pipeline up to 31, MCTS 41. Upper-bound bars are drawn with lighter fill and a '<=' mark via Tx. "
                    "Caption 'derived, not repo-reported' (MUTED)."},
         {"id": "b03",
          "text": "Then there is what a small model does with all those calls. [[tiny]]In the raw run on the two-seventy-M "
                  "model, tree of thoughts scored every level-three path a perfect one point zero. [[wrong]]Its final answer: "
                  "five gallons in the three-gallon jug.",
          "visual": "Lead-in: calls chart fades; Terminal(title='benchmark_output.txt') appears: '[Step 3/3 - Exploring branches]', four 'Path Score: 1.0' lines, "
                    "'[Best Logic Trace selected. Generating Final Answer]', '**Final Answer:**', '1. Pour water from the 5-gallon jug into the 3-gallon jug.', "
                    "'2. You now have 5 gallons of water in the 3-gallon jug.' (benchmark_output.txt:31-40). At [[tiny]]: the four 1.0 lines reveal (INK). "
                    "At [[wrong]]: the last line reveals and turns HOT, with a small tag '3-gallon jug' (MUTED) next to it."},
         {"id": "b04",
          "text": "The README says as much. [[quote]]Its logic limitations highlight the importance of using larger models. "
                  "[[tidy]]And its example output for the same riddle is a tidier seven-step answer than the raw file shows.",
          "visual": "Lead-in: terminal shrinks left. At [[quote]]: a quote card at right in SERIF italic: 'its logic limitations highlight the importance of using "
                    "larger models' with source 'README.md' (MUTED). At [[tidy]]: two small panels compare: 'README example: 7 steps' (DOC outline) vs "
                    "'benchmark_output.txt: 2 lines' (HOT outline)."},
         {"id": "b05",
          "text": "A few more places where the files disagree. [[count]]The README says sixteen strategies, but the notebook says eleven. "
                  "[[table]]It says thirteen strategies were evaluated, but its table lists eleven. [[size]]And it says the question sets "
                  "have thirty questions, while the March data used fifty.",
          "visual": "Lead-in: panels fade; header 'where the files disagree' (HEADING). At [[count]]: chip row '16 (README, code)' vs '11 (notebook, docs page)'. "
                    "At [[table]]: chip row '13 evaluated (README text)' vs '11 in the table'. At [[size]]: '30 questions (README)' vs '50 per dataset (March JSON)'. "
                    "Each pair separated by a HILITE '!' Chip; all three pairs remain."},
     ]},
    # ============================================================================ CLOSE
    {"id": "S17_Close", "title": "Close",
     "design": "Recap strip (4 chips, as S01 but reversed), the five shape icons with cost captions, a 3-line creed revealed per mark, then the end card "
               "(repo name Mono, run command, MUTED credits). End card holds ~3 s then fades to black. No AI attribution.",
     "beats": [
         {"id": "b01",
          "text": "Here is the whole thing again. [[name]]A name with a plus sign. [[map]]A dictionary. [[gen]]A generator. "
                  "[[calls]]And calls to a local model.",
          "visual": "Lead-in: header 'The whole thing' (HEADING). Four chips appear left-to-right in time: [[name]] model_name('gemma3:270m','tot'), [[map]] 'AGENT_MAP' (GRAPH), "
                    "[[gen]] 'stream(query)' (HILITE), [[calls]] a row of call pills (DOC) with 'Ollama'. Joined by arrows."},
         {"id": "b02",
          "text": "Lines and votes cost a few calls. Trees and loops cost dozens. Debates and questions cost whole conversations. "
                  "[[table]]And the repository's own table says more structure is not always better: the simple chain led, "
                  "and several elaborate loops fell below the baseline.",
          "visual": "Lead-in: chain collapses; the five shape icons return in a row with cost captions under them: 'a few calls', 'dozens', 'dozens', "
                    "'conversations', 'a loop of steps' (MUTED). At [[table]]: two chips appear below: 'Chain of Thought 88.7' (PROJ) and "
                    "'Standard 81.3' (INK), then 'Debate 72.7', 'ReAct 66.7' (HOT)."},
         {"id": "b03",
          "text": "[[one]]Pick the shape that fits the problem. [[two]]Measure it against the baseline. [[three]]And remember: "
                  "the shape wraps the model. It does not replace it.",
          "visual": "Lead-in: previous items fade (keep blank only < 1 s: begin with the three faint line placeholders). Creed in SERIF, 3 lines, centred, "
                    "revealed one per mark: [[one]] 'Pick the shape that fits the problem.' (INK), [[two]] 'Measure it against the baseline.' (INK), "
                    "[[three]] 'The shape wraps the model. It does not replace it.' (HILITE)."},
         {"id": "b04",
          "text": "To try it, sync, pull a small model, [[card]]and run the command line. Agent Reasoning.",
          "visual": "Lead-in: creed fades; at [[card]]: end card: 'agent-reasoning' (Mono, size 44, PROJ), the command 'uv sync && ollama pull gemma3:270m && "
                    "uv run agent-reasoning' (Mono 22, INK) below, credits in MUTED ('Animation: Manim Community Edition · Narration: Kokoro-82M, open-weight TTS'). "
                    "Hold ~3 s then fade to black."},
     ]},
]
