# Data behind the README charts

Qwen3.5-4B, served by vLLM 0.32.0 with thinking off (except for `native_thinking` and `native_thinking_16k`):

| File | What it is |
|---|---|
| `qwen3.5-4b-20261227.tsv.gz` | The December 2026 run, all strategies |
| `qwen3.5-4b-20270101.tsv.gz` | The January 2027 runs: three strategies whose December runs were spoiled by bugs, `auto` as it is today, the model's own thinking with more room, and the direct answer |

Each file has one row per strategy and question: the graded answer, whether it was right, the number of model calls and
the tokens. Draw the charts and print the full table with:

```bash
uv run benchmarks/charts/readme_charts.py
```

The questions come from GSM8K, MMLU, ARC-Challenge and HellaSwag, a quarter each. The `questions` column separates the sets:

| `questions` | What it is |
|---:|---|
| 400 | First set, every strategy except ReAct, Recursive, Complex Refinement, Meta-Reasoning and `auto`. The January rerun of three strategies uses it too |
| 1000 | Second set, questions the first one had not used. In January: `auto`, `native_thinking_16k` and `standard` |
| 200 | `auto` on 200 of the 1,000 questions (December only). The January run on all 1,000 replaces it |

- **Do not use `tot`, `decomposed` or `least_to_most` from December.** See below.
- `consistency` uses 5 samples and `consistency_k20` uses 20.
- `auto_prototype` and `least_to_most_prototype` were written for the experiment. They are not the released code.
- MCTS led a direct answer by 4.2 points on the first set (p = 0.016) and by 1.4 on the second (p = 0.23). The charts use
  the second, larger set wherever a strategy was in it.
- Intervals on accuracy are Wilson intervals. Leads compare the same questions, and `p` is an exact McNemar test.

## The two prompts

The direct answer is not a bare question. Every method gets one of these prompts, from `format_question_prompt` in
`src/benchmarks/accuracy.py`:

- MMLU, ARC-Challenge and HellaSwag: "Answer the following question by selecting the correct option (A, B, C, or D). State your
  answer as a single letter."
- GSM8K: "Solve the following math problem step by step. At the end, state the final numerical answer after '####'."

So on multiple choice the direct answer is usually just a letter, and on maths it already works step by step.

## `auto` against the model's own thinking

The same 1,000 questions, commit `d407acc`, 1 January 2027. The comparisons were fixed before the run.

| Method | Accuracy | 95% interval | Calls | Tokens |
|---|---:|---|---:|---:|
| `auto` | 88.0% | 85.8-89.9 | 2.3 | 1,239 |
| Own thinking, up to 15,900 tokens (`native_thinking_16k`) | 87.2% | 85.0-89.1 | 1 | 2,353 |
| Own thinking, up to 8,192 tokens (`native_thinking`, December) | 87.3% | 85.1-89.2 | 1 | 2,113 |
| Direct answer, December | 83.0% | 80.5-85.2 | 1 | 248 |
| Direct answer, January | 82.5% | 80.0-84.7 | 1 | 255 |

- `auto` is as good as the model's own thinking, +0.8 points (-0.9 to +2.5), with 47% fewer tokens. "As good as" was defined
  as an interval that includes 0 and does not go below -3 points.
- `auto` beats a direct answer by 5.0 points (+2.9 to +7.1, p < 0.0001).
- **Thinking loses points when it does not finish.** In December 36 replies hit the limit, and with almost twice the room 23
  still did. They have no answer and count as wrong. On the questions where thinking did finish, `auto` is behind it: by 1.7
  points in December (-3.0 to -0.3) and by 1.1 in January (-2.6 to +0.3). There it used 41% fewer tokens
  in January (1,207 against 2,031). Those questions leave out some that are hard.
- The January direct answer checks the setup: same prompt tokens on all 1,000 questions, accuracy level with December
  (p = 0.61), output 7% longer. The charts compare with the December direct answer, and show the thinking run with more room.
- `auto` was changed after this run to return only its stated answer. Grading that instead gives the same mark on all 1,000
  questions.

## Why three strategies were run again

- **Tree of Thoughts** cut replies at every "Option ", so the opening sentence or a phrase like "Analyze Option D" counted
  as an option. Of the 1,636 second options the model wrote, 952 (58%) were thrown away, in 336 of the 400 questions.
- **Decomposition** never showed the question to the calls that solve its sub-tasks. In 184 of the 400 questions, by a phrase
  search, a sub-task reply asks for the missing facts.
- **Least-to-Most** had the same fault, and never gave a final answer to the question itself. That was repaired in
  December, after the run.

Release 1.2.0 still has the first two bugs. The rerun used commit `0f6d327`, which fixes them:

| Strategy | December | January | January lead over a direct answer |
|---|---:|---:|---|
| Direct answer | 80.8% | 81.8% | |
| Decomposition | 71.2% | 81.5% | -0.2 points (-3.9 to +3.4) |
| Tree of Thoughts | 81.8% | 81.0% | -0.8 points (-4.1 to +2.6) |
| Least-to-Most | 16.8% | 78.5% | -3.2 points (-6.7 to +0.2) |

None of the three beats a direct answer on these questions. The fix gained Decomposition 10.2 points (p < 0.0001) and made no
clear difference to Tree of Thoughts (p = 0.79).

The direct answer was repeated on these 400 questions to check the setup. Both runs sent the same number of prompt tokens for every question, and
the two accuracies do not differ clearly (p = 0.52). Each of the three is compared with the January direct answer.

One known limit remains. When a plan is followed by a second numbered list, such as worked answers, those lines become
steps too. It happened in 18 of 400 Least-to-Most questions (79 of 1,707 steps) and 3 of 400 Decomposition questions (13 of
2,455 steps), counting plans whose numbering starts again.

## The replies

The `-replies.jsonl.gz` files have the final reply behind every row, so each run can be graded again with `check_answer` in
`src/benchmarks/accuracy.py`. The fields are `questions`, `strategy`, `question_id` and `reply`, and the first three match
the table of the same date.

Qwen3.5-4B wrote the replies. The questions come from `openai/gsm8k`, `cais/mmlu` and `allenai/ai2_arc` (test splits) and
`Rowan/hellaswag` (validation split) on Hugging Face. Intermediate calls and the
thinking itself are not included.
