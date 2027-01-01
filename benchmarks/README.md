# Benchmarks

| Question | Where |
|---|---|
| Does a strategy give better answers? | [Results](../docs/results.md), with the [graded answers and replies](charts/data/) |
| Which model fits in 8 GB, and how fast is it? | [Which small model should I use?](SMALL_MODELS.md) |
| How fast is a cloud model next to local Ollama? | [Local and cloud speed](#local-and-cloud-speed), below |

## Measure accuracy

From a clone, with Ollama running. The questions come from Hugging Face:

```bash
uv run --with datasets --with matplotlib python benchmarks/run_accuracy.py \
  --model qwen3.5:4b --samples 50 --strategies standard,cot,auto,consistency
```

`standard` is one call with the model's own thinking off. To compare with the model's own thinking, run
`--strategies standard --think` as well. Each run gets its own folder in `results/`. What the questions look like when the model
gets them is in [Results](../docs/results.md#what-the-model-is-asked).

Draw the charts again from the saved answers:

```bash
uv run benchmarks/charts/readme_charts.py
```

## Local and cloud speed

These scripts time one plain request at a time, without strategies, on Ollama and on Oracle's OCI Generative AI service. They
report time to first token, total time, tokens per second and estimated cost.

They need an OCI account, a working `~/.oci/config`, and in [config.json](config.json) your profile name under
`oci.profile`. The same file lists the models.

```bash
uv run --with oci --with tabulate python benchmarks/run_benchmark.py                # both
uv run --with oci --with tabulate python benchmarks/run_benchmark.py --skip-oci     # Ollama only
uv run --with oci --with tabulate python benchmarks/run_benchmark.py --compare-only # compare the saved results
uv run --with oci python benchmarks/benchmark_oci.py --list-models
```

Each run replaces `ollama_results.json` and `oci_results.json`. So does `--dry-run`, with made-up numbers: undo it with
`git checkout benchmarks/`.

[BENCHMARK_REPORT.md](BENCHMARK_REPORT.md) is the report of an earlier run with older models.
