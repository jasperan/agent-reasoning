# Data behind the README charts

`qwen3.5-4b-20261227.tsv.gz` has one row per strategy and question from the December 2026 run of Qwen3.5-4B
(vLLM, thinking off except for `native_thinking`). Each row holds the graded answer, whether it was right, the
number of model calls and the tokens. Draw the charts and print the full table with:

```bash
uv run benchmarks/charts/readme_charts.py
```

The `questions` column separates three runs on GSM8K, MMLU, ARC-Challenge and HellaSwag, a quarter each:

| `questions` | What it is |
|---:|---|
| 400 | First run, every strategy except ReAct, Recursive, Complex Refinement, Meta-Reasoning and `auto` |
| 1000 | Second run, on questions the first one had not used |
| 200 | `auto` as released, on 200 of the 1,000 questions |

- **Do not use `tot` or `decomposed`.** Bugs spoiled their runs, see below.
- `consistency` uses 5 samples and `consistency_k20` uses 20.
- `least_to_most` is the strategy before it was repaired.
- `auto_prototype` and `least_to_most_prototype` were written for the experiment. They are not the released code.
- MCTS led a direct answer by 4.2 points in the first run (p = 0.016) and by 1.4 in the second (p = 0.23). The charts
  use the second, larger run wherever a strategy was in it.
- Intervals on accuracy are Wilson intervals. Leads compare the same questions, and `p` is an exact McNemar test.

## Tree of Thoughts was not measured properly

`tot` scored 81.8% on the 400 questions, but that number does not measure Tree of Thoughts as intended. The strategy
asks the model for "Option 1" and "Option 2", cuts the reply wherever "Option " appears and keeps the first two
pieces. The saved model calls show two ways this went wrong:

| Replies that should branch the tree | Count |
|---|---:|
| All | 1,885 |
| The model wrote an Option 2 | 1,636 |
| Option 2 lost, because the opening sentence counted as the first option | 694 |
| Option 2 lost, because an option's own text mentioned another one ("Analyze Option D ...") | 258 |

So 952 of 1,636 second options (58%) were thrown away, in 336 of the 400 questions. Release 1.2.0 has the same code. The
rows stay in the data, and the charts leave the strategy out until it is fixed and run again.

## Decomposed was not measured properly either

`decomposed` scored 71.2%. It splits the question into sub-tasks and solves each in a call of its own, but those calls
never contained the question, only the sub-task and the results so far. In 184 of the 400 questions, by a search for
such phrases, a sub-task reply asks for the missing facts ("I need the old price and the new price per tomato"). Only
the last call saw the question again. Release 1.2.0 has the same code, so the charts leave it out too. `least_to_most`
had the same fault before it was repaired.

## The replies

`qwen3.5-4b-20261227-replies.jsonl.gz` has the final reply behind every row, so the run can be graded again with
`check_answer` in `src/benchmarks/accuracy.py`. The fields are `questions`, `strategy`, `question_id` and `reply`, and
the first three match the table.

Qwen3.5-4B wrote the replies on 27 December 2026, served by vLLM. The questions come from `openai/gsm8k`, `cais/mmlu` and
`allenai/ai2_arc` (test splits) and `Rowan/hellaswag` (validation split) on Hugging Face. Intermediate calls are not
included.
