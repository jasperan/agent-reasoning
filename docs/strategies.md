# Strategies

Sixteen strategies, plus the direct answer. The suffix goes behind the model name: `qwen3.5:4b+cot`. Calls are model calls per
question with the default settings. What they do for accuracy is in [results.md](results.md). Recorded runs of each one are on
the [project page](https://jasperan.github.io/agent-reasoning/).

## Short, definite answers

| Suffix | What happens | Calls | Paper |
|---|---|---|---|
| `+auto` | Answers directly, then checks with one step-by-step attempt. If the two agree, it stops. If not, more attempts vote until one answer leads by two. | usually 2, at most 11 | [Aggarwal et al., 2023](https://arxiv.org/abs/2305.11860) |
| `+consistency` | Asks the same question several times at temperature 0.7 and returns the most common answer. | 5 | [Wang et al., 2022](https://arxiv.org/abs/2203.11171) |
| `+cot` | Chain of Thought. Tells the model to think step by step and number the steps. | 1 | [Wei et al., 2022](https://arxiv.org/abs/2201.11903) |

A model that is wrong in the same way every time wins its own vote.

Use `+auto` for questions that have an answer, which is what we measured, and `+cot` for an email, an article or other writing.
`+auto` compares answers, and two texts rarely match, so it can take all 11 calls.

Now and then a strategy returns only a closing line of a text. The full text is then in the steps. The other way round, a whole
reply can include the reasoning, or a leftover "Final Answer" line from `+auto`, `+cot` and `+consistency`. `+react` can return more
than one version.

## Tools and code

| Suffix | What happens | Calls | Paper |
|---|---|---|---|
| `+react` | The model calls a tool, reads the result and goes on. It can use a calculator, search the web through DuckDuckGo and search Wikipedia. | up to 5 | [Yao et al., 2022](https://arxiv.org/abs/2210.03629) |
| `+recursive` | The model writes Python, the agent runs it in a separate process and returns the output. The code can call the model again. | 1 to 8, plus calls made by the code | [Zhang et al., 2025](https://arxiv.org/abs/2512.24601) |

`+react` is for questions that need a lookup; it can also use a calculator. Check its steps: it can add facts that its search did
not return. For an email, an article or other writing, use `+cot`.
Maths word problems suit it less: in [a small check](../benchmarks/SMALL_MODELS.md#all-16-strategies-and-the-direct-answer) it got
8 of 15 right, the fewest of all. That was measured with older code. Use `+auto` for those.

DuckDuckGo refuses programs that search often. When it does, the trace says so and Wikipedia is searched instead.

`+react` sends its search terms to the internet, and `+recursive` runs code the model wrote. Keep the gateway on your own machine.

## Writing

| Suffix | What happens | Calls | Paper |
|---|---|---|---|
| `+reflection` | Self-Reflection. Writes a draft, lists its errors and rewrites, until the critique is only the word CORRECT. | 2 to 11 | [Shinn et al., 2023](https://arxiv.org/abs/2303.11366) |
| `+refinement` | A critic scores the draft from 0 to 1 with feedback. The draft is rewritten until it scores 0.9. | 2 to 21 | after [Madaan et al., 2023](https://arxiv.org/abs/2303.17651) |
| `+complex_refinement` | The same loop in five stages: accuracy, structure, depth, examples, polish. | 6 to 31 | |

`+complex_refinement` turns every request into a long technical article, even an email. It took 12 to 18 minutes per request on our
shared GPU, so it is not for everyday use.

The critic is the same model, so a high score means that it is satisfied and nothing more.

## Plans and questions with parts

| Suffix | What happens | Calls | Paper |
|---|---|---|---|
| `+decomposed` | Lists sub-tasks, solves them in order with the earlier results in view, and combines them. | sub-tasks + 2 | [Khot et al., 2022](https://arxiv.org/abs/2210.02406) |
| `+least_to_most` | Lists sub-questions from easiest to hardest, answers them in that order, and uses them for the original. | sub-questions + 2 | [Zhou et al., 2022](https://arxiv.org/abs/2205.10625) |

## Search

| Suffix | What happens | Calls | Paper |
|---|---|---|---|
| `+tot` | Tree of Thoughts. Proposes two next steps, scores each path from 0 to 1, keeps the best two, three levels deep. | up to 16 | [Yao et al., 2023](https://arxiv.org/abs/2305.10601) |
| `+mcts` | Monte Carlo Tree Search. In 20 rounds it picks a branch with the UCB1 formula, adds a step, scores it and passes the score up. | 41 | [Browne et al., 2012](https://doi.org/10.1109/TCIAIG.2012.2186810) |

## Other ways in

| Suffix | What happens | Calls | Paper |
|---|---|---|---|
| `+debate` | One side argues for, the other against, and a judge scores both. After three rounds it writes a balanced answer. | 10 | [Irving et al., 2018](https://arxiv.org/abs/1805.00899) |
| `+socratic` | Asks itself five clarifying questions, answers them, then answers yours. | 16 | [the Socratic method](https://www.criticalthinking.org/) |
| `+analogical` | Describes the structure of the problem, invents three similar ones from other fields, and carries the best solution back. | 4 | [Gentner, 1983](https://doi.org/10.1207/s15516709cog0702_3) |
| `+meta` | Sorts the question into one of eleven categories and hands it to the strategy listed for that category. | 1 + the chosen strategy | |
| `+standard` | The direct answer: one call with the model's own thinking off. This is the baseline in our results. The plain name, without a suffix, goes to Ollama unchanged, where `qwen3.5:4b` thinks by default. | 1 | |

`+debate` argues about a request and may not deliver the finished code or text.

## Settings

Pass them as `parameters` in a [gateway request](gateway.md#strategy-settings), as keyword arguments in
[Python](python.md#strategies-directly), or press `p` in the [terminal UI](terminal.md).

| Strategy | Setting | Default |
|---|---|--:|
| `auto` | `max_samples`, `lead` | 10, 2 |
| `consistency` | `samples` | 5 |
| `tot` | `width`, `depth` | 2, 3 |
| `mcts` | `max_simulations`, `exploration_constant` | 20, 1.414 |
| `react` | `max_steps` | 5 |
| `analogical` | `num_analogies` | 3 |
| `reflection` | `max_turns` | 5 |
| `refinement` | `score_threshold`, `max_iterations` | 0.9, 10 |
| `complex_refinement` | `score_threshold`, `max_iterations_per_stage` | 0.9, 3 |
| `debate` | `rounds` | 3 |
| `socratic` | `max_questions` | 5 |
| all | `max_calls` | no limit |

Some strategies also answer to a longer name, such as `+self_consistency`, `+tree_of_thoughts` or `+ltm`.
