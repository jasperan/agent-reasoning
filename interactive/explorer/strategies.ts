import registry from "@/data/strategies.json";

/** One recorded run: data/runs/<strategy>--<slug>.json, with a short tab label. */
export interface RunRef {
  slug: string;
  label: string;
  /** Our comment on the recording. Shown apart from the model's words. */
  note?: string;
}

export interface Strategy {
  id: string;
  name: string;
  /** What the code does, in one or two sentences. */
  what: string;
  /** When it is worth a try. */
  use: string;
  /** What the measurements or the code say against it. */
  limit: string;
  calls: string;
  paper?: { label: string; url: string };
  runs: RunRef[];
}

const CATALOG: Strategy[] = [
  {
    id: "auto",
    name: "Auto",
    what: "Answers directly, then checks with one step-by-step attempt. If the two agree, it stops. If not, more attempts vote until one answer leads by two.",
    use: "You want one default for questions with a short, definite answer.",
    limit: "Not for open-ended requests. They have no short answer to compare, and a closing line can come back in place of the text you asked for.",
    calls: "usually 2, at most 11",
    paper: { label: "Aggarwal et al., 2023", url: "https://arxiv.org/abs/2305.11860" },
    runs: [
      { slug: "mul-easy", label: "Agrees", note: "The direct answer was already right. The check cost most of the tokens." },
      {
        slug: "gateway",
        label: "Disagrees",
        note: "The right answer is yawetag. No two of the eleven attempts agreed, so the vote ran to its limit and Auto returned the first step-by-step answer, which is wrong.",
      },
      {
        slug: "open",
        label: "Open-ended",
        note: "This went wrong. We asked for three paragraphs, and after eleven attempts Auto returned only a closing line. The paragraphs are in the steps.",
      },
    ],
  },
  {
    id: "consistency",
    name: "Self-Consistency",
    what: "Asks the same question several times at temperature 0.7, reads the final answer of each attempt, and returns the most common one.",
    use: "The answer is short and checkable, and five calls are acceptable.",
    limit: "A model that is wrong the same way every time wins its own vote. On 1,000 short questions Auto scored level with it for 61% fewer tokens.",
    calls: "5 by default",
    paper: { label: "Wang et al., 2022", url: "https://arxiv.org/abs/2203.11171" },
    runs: [
      {
        slug: "gateway",
        label: "Spelling",
        note: "Set to ten attempts; the default is five. The right answer is yawetag. Drag the slider: the first attempt alone gets it wrong, three are enough to fix it.",
      },
      {
        slug: "clock",
        label: "Clock hands",
        note: "Set to ten attempts; the default is five. All ten say 7.5 degrees. The count keeps units apart, so 7.5, 7.5° and 7.5 degrees vote separately.",
      },
    ],
  },
  {
    id: "cot",
    name: "Chain of Thought",
    what: "Adds one instruction to your question: think step by step and number each step. One call, and the working is there to read.",
    use: "You want to see how the model got there.",
    limit: "Its 2.2-point lead over a direct answer on 1,000 questions is too small to call, and so are the 2.0 points between it and the model's own thinking.",
    calls: "1",
    paper: { label: "Wei et al., 2022", url: "https://arxiv.org/abs/2201.11903" },
    runs: [
      { slug: "mul-easy", label: "347 × 86", note: "Right. The direct answer was right too, in 6 tokens." },
      { slug: "deploy", label: "Deploy time", note: "Right, and so was the direct answer." },
    ],
  },
  {
    id: "tot",
    name: "Tree of Thoughts",
    what: "Proposes two next steps, has the model score each path from 0 to 1, keeps the best two and goes again, three levels deep. The best path then writes the answer.",
    use: "A puzzle has several ways in and you want to see them compared.",
    limit: "The scores are the model's own opinion. On 400 short questions it showed no gain over a direct answer, at 28 times the tokens.",
    calls: "up to 16",
    paper: { label: "Yao et al., 2023", url: "https://arxiv.org/abs/2305.10601" },
    runs: [
      {
        slug: "jugs",
        label: "Water jugs",
        note: "The answer is right, although it came by way of a first step that the model scored only 0.20.",
      },
      {
        slug: "game24",
        label: "Make 24",
        note: "The answer is right: (7 - 8 ÷ 8) × 4 = 24. The very first branch had already found it.",
      },
    ],
  },
  {
    id: "mcts",
    name: "Monte Carlo Tree Search",
    what: "Runs 20 rounds. Each picks a branch with the UCB1 formula, adds one reasoning step, scores it from 0 to 1 and passes the score up the tree.",
    use: "You are studying tree search and can wait.",
    limit: "41 calls and about 18,000 tokens per question, prompts included, for a lead over a direct answer that is too small to call.",
    calls: "41",
    paper: { label: "Browne et al., 2012", url: "https://doi.org/10.1109/TCIAIG.2012.2186810" },
    runs: [
      { slug: "game24", label: "Make 24", note: "The answer is right: (7 - 8 ÷ 8) × 4 = 24. Drag the round back to watch the tree grow." },
      {
        slug: "jugs",
        label: "Water jugs",
        note: "Right in the end. The answer first pours 4 gallons out of a 3-gallon jug, notices, and corrects itself.",
      },
    ],
  },
  {
    id: "react",
    name: "ReAct",
    what: "Lets the model call a tool, read the result and continue, for up to five steps. The tools are a calculator, a web search and a Wikipedia search.",
    use: "The answer needs a fact from outside the model, or exact arithmetic.",
    limit: "Searches go out to the internet. DuckDuckGo refuses programs that search often; Wikipedia is then searched instead. In a small check of 15 maths questions it got 8, the fewest of all.",
    calls: "up to 5",
    paper: { label: "Yao et al., 2022", url: "https://arxiv.org/abs/2210.03629" },
    runs: [
      { slug: "fuji", label: "Look up, convert" },
      {
        slug: "mul-hard",
        label: "Calculator",
        note: "The calculator does the sum, and the model passes its result on.",
      },
    ],
  },
  {
    id: "recursive",
    name: "Recursive",
    what: "The model writes Python, the agent runs it in a separate process and returns the output, until the code sets FINAL_ANSWER. The code can call the model again.",
    use: "Counting, parsing or arithmetic that code does better than prose.",
    limit: "It runs code written by the model. Keep the gateway on your own machine.",
    calls: "1 to 8, plus calls made by the code",
    paper: { label: "Zhang et al., 2025", url: "https://arxiv.org/abs/2512.24601" },
    runs: [
      { slug: "digits", label: "Count digits" },
      { slug: "gateway", label: "Spelling" },
    ],
  },
  {
    id: "reflection",
    name: "Self-Reflection",
    what: "Writes a draft, asks the model to list its errors, and rewrites. It stops when the critique is only the word CORRECT, or after five turns.",
    use: "A first draft is rarely good enough, such as a short text.",
    limit: "The critic is the same model, so it can approve a wrong answer.",
    calls: "2 to 11",
    paper: { label: "Shinn et al., 2023", url: "https://arxiv.org/abs/2303.11366" },
    runs: [
      {
        slug: "recursion",
        label: "One sentence",
        note: "The first critique praised the draft at length. Only the bare word CORRECT stops the loop, so it went round again and changed nothing.",
      },
      { slug: "mul-hard", label: "4,817 × 36", note: "The right answer is 173,412. The critic passed a wrong one." },
    ],
  },
  {
    id: "refinement",
    name: "Refinement Loop",
    what: "A critic gives the draft a score from 0 to 1 with feedback, and the draft is rewritten until the score reaches 0.9 or ten rounds have passed.",
    use: "Writing, where you want a stopping rule you can tune.",
    limit: "The model grades itself, so a high score means it is satisfied and nothing more.",
    calls: "2 to 21",
    paper: { label: "Madaan et al., 2023", url: "https://arxiv.org/abs/2303.17651" },
    runs: [
      {
        slug: "commit",
        label: "Commit message",
        note: "When the critic asked for more context, the model made up an S3 client. The next scores fell and rose again, and the invented detail is still in the final text.",
      },
      { slug: "dns", label: "Explain DNS", note: "The first draft scored 0.95, so the loop stopped without a rewrite." },
    ],
  },
  {
    id: "complex_refinement",
    name: "Refinement Pipeline",
    what: "The same loop in five stages with a critic each: accuracy, structure, depth, examples and polish. Each stage gets up to three rounds.",
    use: "A longer article, where you want each quality checked on its own.",
    limit: "The most expensive way to write here, and later stages can undo earlier ones.",
    calls: "6 to 31",
    runs: [
      {
        slug: "btree",
        label: "B-tree index",
        note: "Fifteen critiques and 30 calls later, the critic's score is where it began: 0.85.",
      },
    ],
  },
  {
    id: "debate",
    name: "Debate",
    what: "One side argues for, the other against, and a judge scores both from 0 to 10. After three rounds a last call writes a balanced answer.",
    use: "A decision with two defensible sides.",
    limit: "On 400 short questions it scored 4.5 points below a direct answer (p = 0.05), at 37 times the tokens.",
    calls: "10",
    paper: { label: "Irving et al., 2018", url: "https://arxiv.org/abs/1805.00899" },
    runs: [
      {
        slug: "monorepo",
        label: "One repository?",
        note: "The judge gave the same 7 to 9 in all three rounds, and the final answer takes neither side.",
      },
    ],
  },
  {
    id: "socratic",
    name: "Socratic",
    what: "Asks itself a clarifying question, answers it and notes what that narrows down. After five questions it writes the answer.",
    use: "A vague question where the assumptions matter.",
    limit: "16 calls. Short questions showed no gain.",
    calls: "16",
    runs: [
      {
        slug: "tests",
        label: "Skipping tests",
        note: "The model answers its own questions; nobody else is asked. Some lines stop mid-sentence because the agent limits their length.",
      },
    ],
  },
  {
    id: "analogical",
    name: "Analogical",
    what: "Describes the structure of the problem, invents three similar problems from other fields, picks the best match and carries its solution back.",
    use: "You want ideas from outside the field.",
    limit: "A poor analogy leads the answer astray.",
    calls: "4",
    paper: { label: "Gentner, 1983", url: "https://doi.org/10.1207/s15516709cog0702_3" },
    runs: [
      {
        slug: "retries",
        label: "Retry storm",
        note: "It asks for problems from other fields, but the one it picked, network routing, is a near neighbour of the question.",
      },
    ],
  },
  {
    id: "decomposed",
    name: "Decomposition",
    what: "Lists sub-tasks, solves them in order with the earlier results in view, and combines them into one answer.",
    use: "A plan or a multi-part request.",
    limit: "A long answer to a short question. On 400 of them it showed no gain over a direct answer, at 14 times the tokens.",
    calls: "sub-tasks + 2",
    paper: { label: "Khot et al., 2022", url: "https://arxiv.org/abs/2210.02406" },
    runs: [
      {
        slug: "blog",
        label: "Move a blog",
        note: "Ten sub-tasks for a personal blog, including an automated pipeline and an announcement nobody asked for. We did not check the tools it recommends.",
      },
      {
        slug: "deploy",
        label: "Deploy time",
        note: "Right. In the last sub-task the model accuses the one before of an error, then finds there was none.",
      },
    ],
  },
  {
    id: "least_to_most",
    name: "Least-to-Most",
    what: "Lists sub-questions from easiest to hardest, answers them in that order, and uses the answers to solve the original.",
    use: "A problem that builds on simpler facts.",
    limit: "It depends on the model ordering the sub-questions well. On 400 short questions it showed no gain over a direct answer, at 11 times the tokens.",
    calls: "sub-questions + 2",
    paper: { label: "Zhou et al., 2022", url: "https://arxiv.org/abs/2205.10625" },
    runs: [
      {
        slug: "deploy",
        label: "Deploy time",
        note: "Right: 00:46, from six one-line answers.",
      },
    ],
  },
  {
    id: "meta",
    name: "Meta-Reasoning",
    what: "Sorts the question into one of eleven categories with one call, then hands it to the strategy listed for that category.",
    use: "You want to try strategies without choosing one.",
    limit: "The routing table is fixed by hand. It has not been measured against always using one strategy.",
    calls: "1 + the chosen strategy",
    runs: [{ slug: "routing", label: "Routing" }],
  },
  {
    id: "standard",
    name: "Direct answer",
    what: "Sends the question once with the model's own thinking turned off. Without the suffix, qwen3.5:4b thinks before it answers, which Ollama turns on by default.",
    use: "You want the shortest and cheapest reply, or a baseline to compare strategies with.",
    limit: "No thinking and no check. On 1,000 short questions it scored 4.2 points below the model's own thinking.",
    calls: "1",
    runs: [
      { slug: "mul-easy", label: "347 × 86" },
      { slug: "deploy", label: "Deploy time" },
    ],
  },
];

/** The code decides what exists: an entry missing on either side fails the build. */
const ids = new Set(registry.map((r) => r.id));
const described = new Set(CATALOG.map((s) => s.id));
const mismatch = [...ids].filter((id) => !described.has(id)).concat([...described].filter((id) => !ids.has(id)));
if (mismatch.length > 0) {
  throw new Error(`Catalog and AGENT_MAP disagree about: ${mismatch.join(", ")}`);
}

export const STRATEGIES = CATALOG;
export const STRATEGY_COUNT = CATALOG.length - 1; // without the direct-answer baseline

/** Every accepted suffix, mapped to the strategy it runs. */
export const SUFFIXES: Record<string, string> = Object.fromEntries(
  registry.flatMap((r) => [r.id, ...r.aliases].map((name) => [name, r.id])),
);
