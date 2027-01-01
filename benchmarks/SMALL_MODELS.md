# Which small model should I use?

Eight models that run through Ollama in 8 GB of VRAM or less, tested with this project's strategies on an NVIDIA A10 on
31 December 2026: 3,420 questions asked, with every reply saved.

| You want | Use |
|---|---|
| A good default | `qwen3.5:4b` with `+auto`, or `+consistency` when cost matters less |
| The smallest or a faster 4B model | `nemotron-3-nano:4b` with `+cot` |
| Speed with solid answers | `gemma4:e4b` with `+cot` |
| Best answers that still fit 8 GB | `qwen3.5:9b` with `+cot`, or `ornith-1.5:9b` with `think=True` |
| To avoid | `gemma3:270m` for anything that needs a correct answer; `lfm2.5:8b` with strategies |

`+auto` comes from [1,000 questions](../docs/results.md#1000-questions) on `qwen3.5:4b`. The other rows say `+cot` because that is the
strategy each of those models ran on 50 questions per set.

The samples here are small. At 50 questions a score carries roughly ±13 points of uncertainty at 95%, and at 15 it is
wider still, so treat close scores as ties. For a 1,000-question comparison of strategies on Qwen3.5-4B, see
[Results](../docs/results.md).

## Accuracy by model

GSM8K is grade-school maths; MMLU is multiple-choice knowledge across 57 subjects. Every model got the same questions.
"Direct" is one call with the model's own thinking off. The GSM8K prompt asks for the steps and the MMLU prompt only for a
letter, which is why `+cot` changes one and not the other. Both are in [Results](../docs/results.md#what-the-model-is-asked).

| Model | GSM8K direct | GSM8K `+cot` | MMLU direct | MMLU `+cot` | GSM8K direct, thinking | MMLU direct, thinking |
|---|--:|--:|--:|--:|--:|--:|
| `qwen3.5:4b` | 46/50 | 46/50 | 31/50 | 35/50 | 47/50 | 36/50 |
| `nemotron-3-nano:4b` | 47/50 | 47/50 | 24/50 | 33/50 | - | 35/50 |
| `gemma4:e4b` | 46/50 | 47/50 | 29/50 | 36/50 | - | 35/50 |
| `ornith-1.5:9b` | 48/50 | 44/50 | 22/50 | 37/50 | - | 40/50 |
| `qwen3.5:9b` | 47/50 | 47/50 | 32/50 | 40/50 | - | 38/50 |
| `lfm2.5:8b` | 46/50 | 45/50 | 35/50 | 35/50 | - | 35/50 |
| `gemma3:latest` | 48/50 | 45/50 | 24/50 | 25/50 | - | - |
| `gemma3:270m` | 2/50 | 4/50 | 9/50 | 3/50 | - | - |

"-" means not run; the Gemma 3 models have no thinking mode.

- **`+cot` scored higher on MMLU for the five recommended models, by 4 to 15 questions.** It did not help on GSM8K, where
  models already work step by step.
- **`ornith-1.5:9b` scores low on direct MMLU partly because of format:** 14 of its 50 replies contained no answer letter
  that could be graded. `+cot` or thinking fixes that.
- **`lfm2.5:8b` cannot stop thinking.** With thinking off, its `<think>` text lands in the answer and in the short score
  replies that Tree of Thoughts and MCTS depend on.

## Speed and memory

| Model | VRAM, 16K context | Tokens/s, GPU mostly idle | Tokens/s, GPU busy |
|---|--:|--:|--:|
| `qwen3.5:4b` | 4.4 GB | 104-106 | 56-93 |
| `nemotron-3-nano:4b` | 3.3 GB | 131-132 | not measured |
| `gemma4:e4b` | 5.0 GB | 210-219 | not measured |
| `ornith-1.5:9b` | 7.0 GB | 72 | 33-40 |
| `qwen3.5:9b` | 7.0 GB | 66-67 | 31-32 |
| `lfm2.5:8b` | 5.5 GB | 226-229 | 126-132 |
| `gemma3:latest` | not measured | 115-118 | 60-69 |
| `gemma3:270m` | not measured | not measured | 142-215 |

Speeds come from one short prompt at an 8K context. "Mostly idle" means other processes held GPU memory but used little
compute; "busy" means another job was using most of the GPU. VRAM is what `nvidia-smi` reported for the model's process.

## What thinking costs

Average tokens generated per MMLU question, and answers that came back empty because thinking used the whole
8,192-token limit.

| Model | `+cot` tokens | `+cot` empty | Thinking tokens | Thinking empty |
|---|--:|--:|--:|--:|
| `qwen3.5:4b` | 644 | 0 | 3,105 | 2 |
| `nemotron-3-nano:4b` | 418 | 0 | 237 | 0 |
| `gemma4:e4b` | 511 | 0 | 565 | 0 |
| `ornith-1.5:9b` | 406 | 0 | 1,044 | 0 |
| `qwen3.5:9b` | 699 | 0 | 2,782 | 5 |
| `lfm2.5:8b` | 1,182 | 0 | 1,247 | 0 |
| `gemma3:latest` | 388 | 0 | - | - |
| `gemma3:270m` | 186 | 0 | - | - |

Thinking is cheap on `nemotron-3-nano:4b` and expensive on the Qwen models. Strategies leave it off by default.

## All 16 strategies and the direct answer

15 GSM8K and 15 MMLU questions per strategy, thinking off. Calls and tokens are averages per question for `qwen3.5:4b`.
All rows were measured with the code of 31 December 2026, and 30 questions are too few to rank strategies.

| Strategy | Qwen3.5-4B GSM8K | Qwen3.5-4B MMLU | Nemotron 4B GSM8K | Nemotron 4B MMLU | Calls | Tokens |
|---|--:|--:|--:|--:|--:|--:|
| `consistency` | 14/15 | 13/15 | 14/15 | 10/15 | 5.0 | 2,408 |
| `refinement` | 14/15 | 12/15 | 13/15 | 8/15 | 3.1 | 790 |
| `cot` | 13/15 | 12/15 | 13/15 | 12/15 | 1.0 | 563 |
| `auto` | 13/15 | 12/15 | 14/15 | 9/15 | 2.5 | 1,254 |
| `recursive` | 13/15 | 12/15 | 14/15 | 8/15 | 1.3 | 528 |
| `analogy` | 14/15 | 11/15 | 12/15 | 9/15 | 4.0 | 2,548 |
| `tot` \* | 12/15 | 13/15 | 13/15 | 8/15 | 14.4 | 2,228 |
| `meta` | 13/15 | 12/15 | 12/15 | 8/15 | 4.1 | 648 |
| `least_to_most` \* | 12/15 | 12/15 | 9/15 | 10/15 | 7.7 | 1,137 |
| `reflection` | 14/15 | 10/15 | 12/15 | 5/15 | 3.3 | 671 |
| `socratic` | 12/15 | 12/15 | 10/15 | 11/15 | 16.0 | 1,837 |
| `mcts` | 13/15 | 11/15 | 14/15 | 11/15 | 41.0 | 1,710 |
| `complex_refinement` | 12/15 | 11/15 | 12/15 | 6/15 | 22.6 | 13,946 |
| `debate` | 10/15 | 12/15 | 11/15 | 10/15 | 10.0 | 3,586 |
| `standard` (direct) | 11/15 | 10/15 | 13/15 | 7/15 | 1.0 | 152 |
| `react` † | 8/15 | 13/15 | 11/15 | 6/15 | 4.7 | 847 |
| `decomposed` \* | 10/15 | 9/15 | 11/15 | 9/15 | 8.2 | 2,344 |
| **Total** | 208/255 | 197/255 | 208/255 | 147/255 | | |

\* Measured with the old code, before [the fixes](../CHANGELOG.md#130---2027-01-01) to these three strategies, so the row does not
describe how they work now. Scores after the fixes, on 400 questions, are in
[Results](../docs/results.md#the-same-400-questions-after-the-fixes).

† Measured with older code. Wikipedia searches failed then, and a run that used up its steps returned only its last reply. Both
are fixed, so the row is probably too low. `react` has not been measured with the new code.

`qwen3.5:4b` got 405 of 510 right and `nemotron-3-nano:4b` 355, which is why Qwen is the default. The Qwen run used a 16K context and the Nemotron run used Ollama's default, so the two are not perfectly matched.
These are short-answer questions: they say little about strategies built for writing, planning or tool use.

### Why strategies use a 16K context

An earlier `qwen3.5:4b` run at Ollama's default context was stopped after 450 questions. 16 had failed, with errors
saying the prompt was longer than the context. On the same 450 questions, the 16K run had 0 failures and got 359 right
instead of 345.

## Tried and not usable

NVIDIA Nemotron Labs Dory 2.0 4B did not load in Ollama 0.40.26 (`unknown model architecture: 'dory2'`).

## Method

- Ollama 0.40.26, one request at a time, flash attention on. Questions are sampled from Hugging Face with seed 42.
- Thinking off: 2,048-token limit. Thinking on: 8,192-token limit and a 16K context.
- Other jobs shared the GPU for part of the runs, so do not compare the latencies in the result files between models.

| Model | Parameters | Quantization | Ollama digest |
|---|--:|---|---|
| `qwen3.5:4b` | 4.2B | Q4_K_M | `d8b0f5e9760c` |
| `nemotron-3-nano:4b` | 4.0B | Q4_K_M | `d94b6dfae26d` |
| `gemma4:e4b` | 7.5B | Q4_K_M | `dc35e8d9c606` |
| `ornith-1.5:9b` | 9.0B | Q4_K_M | `e5df7dcdd8a2` |
| `qwen3.5:9b` | 9.0B | Q4_K_M | `56671c2ab938` |
| `lfm2.5:8b` | 8.5B | Q4_K_M | `9cf756159fc2` |
| `gemma3:latest` | 3.9B | Q4_K_M | `68ceab7e468a` |
| `gemma3:270m` | 268.10M | Q8_0 | `e7d36fb2c3b3` |

Reproduce a row:

```bash
uv run --with datasets --with matplotlib python benchmarks/run_accuracy.py --model qwen3.5:4b \
  --samples 50 --datasets gsm8k,mmlu --strategies standard,cot --no-charts

# With the model's own thinking
uv run --with datasets --with matplotlib python benchmarks/run_accuracy.py --model ornith-1.5:9b \
  --samples 50 --datasets mmlu --strategies standard --think --option num_predict=8192 --no-charts
```

The script now always sends a 16K context. Add `--option num_ctx=4096` to approximate the runs marked "server default".

## Data

Everything is in [`results/small_models_20261231/`](results/small_models_20261231/):

- `summary.tsv`: one line per run, dataset and strategy, with settings, errors, calls, latency and tokens.
- `speed.tsv`: every speed and memory measurement, including the model that failed to load.
- `raw/*.json.gz`: each question ID, full reply, graded answer and token count. `all-qwen3.5_4b-ctx4096` is the
  stopped run described above.
