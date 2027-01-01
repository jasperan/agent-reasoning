export interface LoggedCall {
  prompt: string;
  prompt_cut?: number;
  reply: string;
}

export interface RunEvent {
  event_type: string;
  // Shape depends on event_type; see src/agent_reasoning/visualization/models.py.
  data: Record<string, unknown>;
  is_update: boolean;
}

export interface Run {
  strategy: string;
  question: string;
  params: Record<string, number>;
  model: string;
  version: string;
  /** Set when the run used fixes made after that version. */
  commit?: string | null;
  calls: number;
  prompt_tokens: number;
  completion_tokens: number;
  answer: string;
  log: LoggedCall[];
  events: RunEvent[];
  trace: string;
}

export interface Routing {
  version: string;
  commit?: string | null;
  table: Record<string, string>;
  queries: { query: string; query_type: string; confidence: number; reasoning: string; strategy: string }[];
}

/** One block of a transcript. */
export interface Step {
  label: string;
  text: string;
  tone?: "accent" | "steel";
  note?: string;
  code?: boolean;
}

export interface Sample {
  id: number;
  answer: string;
  key: string;
  reasoning: string;
}

export interface ScoredDraft {
  stage?: string;
  score: number;
  feedback: string;
  draft: string;
}

export interface TreeNode {
  id: string;
  parent: string | null;
  depth: number;
  text: string;
  score: number | null;
  pruned?: boolean;
}

const s = (v: unknown) => (typeof v === "string" ? v : "");
const n = (v: unknown) => (typeof v === "number" ? v : 0);

/** Last state of every object of one event type, in order of first appearance. */
function finals(run: Run, type: string, key: string): Record<string, unknown>[] {
  const seen = new Map<unknown, Record<string, unknown>>();
  for (const e of run.events) {
    if (e.event_type === type) seen.set(e.data[key], e.data);
  }
  return [...seen.values()];
}

const stripAnsi = (text: string) => text.replace(/\u001b\[[0-9;]*m/g, "");

export function samples(run: Run): Sample[] {
  return finals(run, "sample", "id").map((d) => ({
    id: n(d.id),
    answer: s(d.answer),
    key: s(d.key) || s(d.answer),
    reasoning: s(d.reasoning),
  }));
}

export function verdict(run: Run): string {
  const notes = stripAnsi(run.trace).match(/^\[[^\]]+\]$/gm);
  return notes ? notes[notes.length - 1].slice(1, -1) : "";
}

export function scoredDrafts(run: Run): ScoredDraft[] {
  const type = run.strategy === "refinement" ? "refinement" : "pipeline";
  return run.events
    .filter((e) => e.event_type === type && s(e.data.critique))
    .map((e) => ({
      stage: s(e.data.stage_name) || undefined,
      score: n(e.data.score),
      feedback: s(e.data.feedback),
      draft: s(e.data.draft),
    }));
}

/** Tree of Thoughts nodes, or MCTS nodes in the order they were added. */
export function treeNodes(run: Run): TreeNode[] {
  if (run.strategy === "tot") {
    const root: TreeNode = { id: "root", parent: null, depth: 0, text: run.question, score: null };
    return [
      root,
      ...finals(run, "node", "id").map((d) => ({
        id: s(d.id),
        parent: s(d.parent_id) || "root",
        depth: n(d.depth),
        text: s(d.content),
        score: n(d.score),
        pruned: d.is_pruned === true,
      })),
    ];
  }
  return finals(run, "mcts_node", "id").map((d) => ({
    id: s(d.id),
    parent: s(d.parent_id) || null,
    depth: n(d.depth),
    text: s(d.content),
    score: typeof d.score === "number" ? d.score : null,
  }));
}

export interface DebateRound {
  pro: string;
  con: string;
  proScore: number;
  conScore: number;
  winner: string;
  comment: string;
}

export function debateRounds(run: Run): DebateRound[] {
  return finals(run, "debate_round", "round_num").map((d) => ({
    pro: s(d.pro_argument),
    con: s(d.con_argument),
    proScore: n(d.judge_score_pro),
    conScore: n(d.judge_score_con),
    winner: s(d.winner),
    comment: s(d.judge_commentary),
  }));
}

function reactSteps(run: Run): Step[] {
  const steps: Step[] = [];
  for (const d of finals(run, "react_step", "step")) {
    const tool = s(d.action);
    const said = s(d.thought).trim();
    if (said) steps.push({ label: `Step ${n(d.step)}, model`, text: said });
    if (tool) {
      steps.push({
        label: "Tool result",
        note: `${tool}[${s(d.action_input)}]`,
        text: s(d.observation),
        tone: "steel",
        code: true,
      });
    }
  }
  return steps;
}

function recursiveSteps(run: Run): Step[] {
  const outputs = [...stripAnsi(run.trace).matchAll(/\nObservation:\n([\s\S]*?)(?=\n\n--- Step|\nFINAL ANSWER|\nMax steps|$)/g)];
  const steps: Step[] = [];
  let ran = 0;
  run.log.forEach((call, i) => {
    steps.push({ label: `Step ${i + 1}, model`, text: call.reply });
    if (/```[\s\S]*?```/.test(call.reply)) {
      const out = outputs[ran++]?.[1].trim();
      steps.push({ label: "Code output", text: out || "(nothing printed)", tone: "steel", code: true });
    }
  });
  return steps;
}

function reflectionSteps(run: Run): Step[] {
  const turns = finals(run, "iteration", "iteration");
  const steps: Step[] = turns.length > 0 ? [{ label: "Draft", text: s(turns[0].draft) }] : [];
  turns.forEach((d, i) => {
    if (s(d.critique)) {
      steps.push({ label: `Critique ${i + 1}`, text: s(d.critique), tone: "steel" });
    }
    if (s(d.improvement)) steps.push({ label: `Rewrite ${i + 1}`, text: s(d.improvement) });
  });
  return steps;
}

function plannedSteps(run: Run, part: string): Step[] {
  const [plan, ...rest] = run.log;
  const solved = rest.slice(0, -1);
  const tasks = finals(run, "task", "id");
  return [
    { label: "Plan", text: plan.reply },
    ...solved.map((call, i) => ({
      label: `${part} ${i + 1} of ${solved.length}`,
      note: s(tasks[i]?.description),
      text: call.reply,
    })),
  ];
}

/** The run as a list of blocks, without the final answer. */
export function transcript(run: Run): Step[] {
  switch (run.strategy) {
    case "react":
      return reactSteps(run);
    case "recursive":
      return recursiveSteps(run);
    case "reflection":
      return reflectionSteps(run);
    case "decomposed":
      return plannedSteps(run, "Sub-task");
    case "least_to_most":
      return plannedSteps(run, "Sub-question");
    case "analogical":
      return ["Structure of the problem", "Three analogies", "Best match, carried back"].map(
        (label, i) => ({ label, text: run.log[i].reply }),
      );
    case "socratic":
      return finals(run, "socratic", "question_num")
        .filter((d) => d.is_final_synthesis !== true)
        .flatMap((d) => [
          { label: `Question ${n(d.question_num)}`, text: s(d.question), tone: "accent" as const },
          { label: "Answer", text: s(d.answer) },
          { label: "Narrows to", text: s(d.narrows_to), tone: "steel" as const },
        ]);
    default:
      return [];
  }
}
