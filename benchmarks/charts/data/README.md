# Data behind the README charts

Two runs of Qwen3.5-4B, served by vLLM 0.32.0 with thinking off (except for `native_thinking`):

| File | What it is |
|---|---|
| `qwen3.5-4b-20261227.tsv.gz` | The December 2026 run, all strategies |
| `qwen3.5-4b-20270101.tsv.gz` | The January 2027 rerun of three strategies whose December runs were spoiled by bugs, and of the direct answer |

Each file has one row per strategy and question: the graded answer, whether it was right, the number of model calls and
the tokens. Draw the charts and print the full table with:

```bash
uv run benchmarks/charts/readme_charts.py
```

The questions come from GSM8K, MMLU, ARC-Challenge and HellaSwag, a quarter each. The `questions` column separates the sets:

| `questions` | What it is |
|---:|---|
| 400 | First set, every strategy except ReAct, Recursive, Complex Refinement, Meta-Reasoning and `auto`. The rerun uses it too |
| 1000 | Second set, questions the first one had not used (December only) |
| 200 | `auto` as released, on 200 of the 1,000 questions (December only) |

- **Do not use `tot`, `decomposed` or `least_to_most` from December.** See below.
- `consistency` uses 5 samples and `consistency_k20` uses 20.
- `auto_prototype` and `least_to_most_prototype` were written for the experiment. They are not the released code.
- MCTS led a direct answer by 4.2 points on the first set (p = 0.016) and by 1.4 on the second (p = 0.23). The charts use
  the second, larger set wherever a strategy was in it.
- Intervals on accuracy are Wilson intervals. Leads compare the same questions, and `p` is an exact McNemar test.

## Why three strategies were run again

- **Tree of Thoughts** cut replies at every "Option ", so the opening sentence or a phrase like "Analyze Option D" counted
  as an option. Of the 1,636 second options the model wrote, 952 (58%) were thrown away, in 336 of the 400 questions.
- **Decomposed** never showed the question to the calls that solve its sub-tasks. In 184 of the 400 questions, by a phrase
  search, a sub-task reply asks for the missing facts.
- **Least-to-Most** had the same fault, and never gave a final answer to the question itself. That was repaired in
  December, after the run.

Release 1.2.0 still has the first two bugs. The rerun used commit `0f6d327`, which fixes them:

| Strategy | December | January | January lead over a direct answer |
|---|---:|---:|---|
| Direct answer | 80.8% | 81.8% | |
| Decomposed | 71.2% | 81.5% | -0.2 points (-3.9 to +3.4) |
| Tree of Thoughts | 81.8% | 81.0% | -0.8 points (-4.1 to +2.6) |
| Least-to-Most | 16.8% | 78.5% | -3.2 points (-6.7 to +0.2) |

None of the three beats a direct answer on these questions. The fix gained Decomposed 10.2 points (p < 0.0001) and made no
clear difference to Tree of Thoughts (p = 0.79).

The direct answer was repeated to check the setup. Both runs sent the same number of prompt tokens for every question, and
the two accuracies do not differ clearly (p = 0.52). Each January strategy is compared with the January direct answer.

One known limit remains. When a plan is followed by a second numbered list, such as worked answers, those lines become
steps too. It happened in 18 of 400 Least-to-Most questions (79 of 1,707 steps) and 3 of 400 Decomposed questions (13 of
2,455 steps), counting plans whose numbering starts again.

## The replies

The `-replies.jsonl.gz` files have the final reply behind every row, so each run can be graded again with `check_answer` in
`src/benchmarks/accuracy.py`. The fields are `questions`, `strategy`, `question_id` and `reply`, and the first three match
the table of the same date.

Qwen3.5-4B wrote the replies. The questions come from `openai/gsm8k`, `cais/mmlu` and `allenai/ai2_arc` (test splits) and
`Rowan/hellaswag` (validation split) on Hugging Face. Intermediate calls are not included.
