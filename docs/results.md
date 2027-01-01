# Results

Accuracy on short-answer questions, for one model. They say nothing about writing, planning or research with tools.

12 of the 16 strategies are measured here. Over all questions, two clearly beat a direct answer, `+auto` and `+consistency`. Ten
do not. None clearly beats the model's own thinking. `+auto` is as accurate as that thinking, with 47% fewer tokens. ReAct,
Recursive, the Refinement Pipeline and Meta-Reasoning were not part of these runs.

"Direct answer" means one call with the model's own thinking off, which is `+standard`. It is not what the plain name
`qwen3.5:4b` gives you in Ollama: there the model thinks by default. Strategies run with thinking off as well.

## What the model is asked

Every method gets the same text. Three of the four sets are multiple choice, 750 of the 1,000 questions, and ask for the letter
alone:

```text
Answer the following question by selecting the correct option (A, B, C, or D). State your answer as a single letter.

Question: ...

  A) ...
  B) ...
  C) ...
  D) ...

Answer:
```

The maths questions (GSM8K) ask for the working:

```text
Solve the following math problem step by step. At the end, state the final numerical answer after '####'.

Question: ...

Solution:
```

So a direct answer to multiple choice is usually just the letter, and a direct answer to a maths question already works step
by step. That explains much of where the strategies gain and where they do not.

## 1,000 questions

Qwen3.5-4B, thinking off unless stated. 250 questions each from GSM8K, MMLU, ARC-Challenge and HellaSwag, served by vLLM. Only
the final answer is graded. Tokens are prompt plus completion, per question. `+auto` and the model's own thinking ran on
1 January 2027, the others on 27 December 2026.

| Method | Accuracy | 95% interval | Lead over direct | p | Calls | Tokens |
|---|--:|--:|--:|--:|--:|--:|
| Auto, `+auto` | 88.0% | 85.8-89.9 | +5.0 | <0.0001 | 2.3 | 1,239 |
| Self-Consistency, `+consistency` | 87.5% | 85.3-89.4 | +4.5 | 0.0001 | 5 | 3,140 |
| The model's own thinking, no strategy | 87.2% | 85.0-89.1 | +4.2 | 0.0006 | 1 | 2,353 |
| Chain of Thought, `+cot` | 85.2% | 82.9-87.3 | +2.2 | 0.07 | 1 | 690 |
| Monte Carlo Tree Search, `+mcts` | 84.4% | 82.0-86.5 | +1.4 | 0.23 | 41 | 18,057 |
| Direct answer | 83.0% | 80.5-85.2 | | | 1 | 248 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../benchmarks/charts/accuracy-vs-tokens-dark.svg">
  <img src="../benchmarks/charts/accuracy-vs-tokens-light.svg" width="830" alt="Accuracy against tokens per question, the numbers of the table above">
</picture>

- Over all questions, `+auto`, `+consistency` and thinking clearly beat a direct answer. Chain of Thought and MCTS may not.
- Against the model's own thinking: `+auto` +0.8 points (-0.9 to +2.5, p = 0.41), `+consistency` +0.3 (p = 0.82), Chain of Thought
  -2.0 (p = 0.06), MCTS -2.8 (p = 0.01).
- `+auto` is level with `+consistency` (+0.5, p = 0.52) for 61% fewer tokens. It settled 853 of the 1,000 questions in two calls
  and needed the most, eleven, on six.
- **Thinking does not always finish.** Here it could write up to 15,900 tokens. 23 replies still ended without an answer and
  count as wrong. They also make up part of the 47%: on the other 977 questions `+auto` used 41% fewer tokens (1,207
  against 2,031) and is 1.1 points behind (-2.6 to +0.3, p = 0.17).
- **A lower limit on thinking did as well.** In an earlier run with at most 8,192 tokens, 36 replies did not finish. That
  run scored 87.3% at 2,113 tokens, and where it did finish, `+auto` was 1.7 points behind (-3.0 to -0.3).
- The December direct answer is the baseline here. Repeated in January it scored 82.5%, which is no clear difference (p = 0.61).

### By question set

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../benchmarks/charts/lead-by-question-set-dark.svg">
  <img src="../benchmarks/charts/lead-by-question-set-light.svg" width="830" alt="Lead over a direct answer on each question set, with 95% intervals and the two prompts. The numbers are in the table below.">
</picture>

250 questions each. Under each score: points ahead of a direct answer, and p. Bold where p is under 0.05.

| Method | MMLU, knowledge | ARC-Challenge, science | GSM8K, maths | HellaSwag, common sense |
|---|--:|--:|--:|--:|
| `+auto` | 82.4%<br>**+12.0, p < 0.0001** | 94.0%<br>**+6.0, p = 0.0007** | 94.4%<br>+1.6, p = 0.29 | 81.2%<br>+0.4, p = 1.00 |
| `+consistency` | 81.6%<br>**+11.2, p = 0.0002** | 93.6%<br>**+5.6, p = 0.003** | 94.4%<br>+1.6, p = 0.39 | 80.4%<br>-0.4, p = 1.00 |
| The model's own thinking | 81.6%<br>**+11.2, p = 0.0003** | 92.4%<br>**+4.4, p = 0.04** | 93.2%<br>+0.4, p = 1.00 | 81.6%<br>+0.8, p = 0.88 |
| `+cot` | 78.8%<br>**+8.4, p = 0.008** | 93.2%<br>**+5.2, p = 0.007** | 90.8%<br>-2.0, p = 0.30 | 78.0%<br>-2.8, p = 0.36 |
| `+mcts` | 78.0%<br>**+7.6, p = 0.007** | 90.8%<br>+2.8, p = 0.19 | 89.2%<br>-3.6, p = 0.08 | 79.6%<br>-1.2, p = 0.71 |
| Direct answer | 70.4% | 88.0% | 92.8% | 80.8% |

These are 20 comparisons, and p is not corrected for that. On no set does a strategy clearly beat the model's own thinking.

## 400 other questions

An earlier December 2026 run with more strategies. Differences under about five points are noise here.

| Method | Accuracy | 95% interval | Lead over direct | p | Calls | Tokens |
|---|--:|--:|--:|--:|--:|--:|
| Direct answer | 80.8% | 76.6-84.3 | | | 1 | 243 |
| Refinement Loop, `+refinement` | 80.2% | 76.1-83.9 | -0.5 | 0.89 | 4.7 | 2,952 |
| Analogical, `+analogical` | 80.2% | 76.1-83.9 | -0.5 | 0.90 | 4 | 4,912 |
| Self-Reflection, `+reflection` | 80.0% | 75.8-83.6 | -0.8 | 0.75 | 2.3 | 746 |
| Socratic, `+socratic` | 78.2% | 73.9-82.0 | -2.5 | 0.28 | 16 | 11,324 |
| Debate, `+debate` | 76.2% | 71.8-80.2 | -4.5 | 0.05 | 10 | 8,996 |

MCTS scored 85.0% in this run, 4.2 points ahead of a direct answer (p = 0.016). The larger run above did not confirm it.

Tree of Thoughts, Decomposition and Least-to-Most were in this run too, but bugs spoiled their results. Their scores after the
fixes are in the next table.

## The same 400 questions after the fixes

Run again on 1 January 2027 with commit `0f6d327`. **These rows need a version newer than 1.2.0**, which still has the bugs.

| Method | Accuracy | 95% interval | Lead over direct | p | Calls | Tokens |
|---|--:|--:|--:|--:|--:|--:|
| Direct answer, January | 81.8% | 77.7-85.2 | | | 1 | 244 |
| Decomposition, `+decomposed` | 81.5% | 77.4-85.0 | -0.2 | 1.00 | 8.1 | 3,373 |
| Tree of Thoughts, `+tot` | 81.0% | 76.9-84.5 | -0.8 | 0.77 | 13.9 | 6,722 |
| Least-to-Most, `+least_to_most` | 78.5% | 74.2-82.2 | -3.2 | 0.09 | 6.3 | 2,596 |

None of the three clearly beats a direct answer. Compare them with the January direct answer, not with the 80.8% above: the
two runs differ by chance (p = 0.52). The fix took Decomposition from 71.2% to 81.5% and made no clear difference to Tree of
Thoughts. What the bugs did is in [the notes on the data](../benchmarks/charts/data/README.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../benchmarks/charts/gain-over-direct-dark.svg">
  <img src="../benchmarks/charts/gain-over-direct-light.svg" width="830" alt="Accuracy lead over a direct answer for the methods in the tables above, with 95% intervals and token cost">
</picture>

## All strategies, 30 questions each

A quick check of every strategy with two small models through Ollama, along with speed, memory and the cost of thinking, is in
[Which small model should I use?](../benchmarks/SMALL_MODELS.md)

## Check it

Every graded answer is in [`benchmarks/charts/data/`](../benchmarks/charts/data/), with the reply behind it. This prints the
tables above and draws the charts again:

```bash
uv run benchmarks/charts/readme_charts.py
```

The intervals are Wilson intervals. `p` comes from an exact McNemar test on the same questions.

## Run it on your model

From a clone, with Ollama running. The questions come from Hugging Face:

```bash
uv run --with datasets --with matplotlib python benchmarks/run_accuracy.py \
  --model qwen3.5:4b --samples 50 --strategies standard,cot,auto,consistency
```

`--quick` uses a small built-in set of questions and needs no download. `--think` turns on the model's own thinking. Results go
to a new folder in `benchmarks/results/`. `uv run python agent_cli.py --accuracy` does the same from a menu.

From Python, started in the root folder of a clone:

```python
from src.benchmarks.accuracy import AccuracyBenchmarkRunner

runner = AccuracyBenchmarkRunner(model="qwen3.5:4b")
for result in runner.run_dataset("gsm8k", strategies=["standard", "cot"], max_questions=5):
    print(result.strategy, result.question_id, result.correct)
```

## Older results

The March 2026 run of `qwen3.5:9b` graded the first answer-looking text in a trace instead of the final answer. That misjudged
strategies with several steps, and too little of each reply was saved to grade it again. Its files are still in
`benchmarks/results/`; do not quote them.
