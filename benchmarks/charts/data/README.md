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

- `consistency` uses 5 samples and `consistency_k20` uses 20.
- `least_to_most` is the strategy before it was repaired.
- `auto_prototype` and `least_to_most_prototype` were written for the experiment. They are not the released code.
- MCTS led a direct answer by 4.2 points in the first run (p = 0.016) and by 1.4 in the second (p = 0.23). The charts
  use the second, larger run wherever a strategy was in it.
- Intervals on accuracy are Wilson intervals. Leads compare the same questions, and `p` is an exact McNemar test.
