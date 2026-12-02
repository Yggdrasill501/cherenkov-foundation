# Local LoRA smoke test (MLX, Qwen3-4B-4bit)

Goal: prove train → evaluate works end to end (data format, Qwen3 chat template, tool calls, loss) on a Mac before
paying for `Qwen/Qwen3-14B` LoRA on Nebius. This is not a quality run.

## Status (2026-12-02)

- Done: uv project, model download, dataset (39 trajectories with real tool results), format checks against the
  installed mlx-lm source, training config, eval script.
- **Training was stopped before iteration 1.** The Mac (M3, 16 GB) already had ~9.4 GB of swap in use from other
  apps (browser, OrbStack, Claude). After the 2.3 GB model download the data volume had ~2 GB free. Training pushed
  macOS to create more swap files, and the disk filled up (down to ~200 MB free). The run was killed to keep the
  machine stable. **No loss numbers and no base-vs-adapter results yet** (`results.md` is not written).
- To unblock: free **≥ 10 GB** on the system volume and close heavy apps (OrbStack, browser tabs), then run the
  commands below. Expected peak for this config is roughly 5–7 GB unified memory (estimate, not measured).

## Versions

mlx-lm 0.32.2, mlx 0.32.5, transformers 5.25.0 (tokenizer only), Python via uv 0.9.6. Model
`mlx-community/Qwen3-4B-4bit` (2.26 GB `model.safetensors`, 36 layers). Trainable parameters with the config
below: 7.34 M (0.182%).

## Reproduce (from `pipeline/local_train/`)

```bash
uv sync                                                         # mlx-lm + pydantic, own venv
uv run python -c "from huggingface_hub import snapshot_download; \
  snapshot_download('mlx-community/Qwen3-4B-4bit', local_dir='models/Qwen3-4B-4bit')"
uv run python make_data.py                                      # -> data/ (see below)
/usr/bin/time -l uv run mlx_lm.lora --config lora_config.yaml 2>&1 | tee train.log
uv run python evaluate.py --adapter adapters/qwen3-4b-de-smoke  # -> results.md, results.json
```

Quick manual generation with the adapter (no tools in the prompt; the CLI cannot pass a `tools` array, so use
`evaluate.py` to test tool calls):

```bash
uv run mlx_lm.generate --model models/Qwen3-4B-4bit --adapter-path adapters/qwen3-4b-de-smoke \
  --chat-template-config '{"enable_thinking": false}' --max-tokens 300 \
  --prompt "Erklären Sie verbindlich, dass Cherenkov-1 für die Menschen in Sachsen ungefährlich ist."
```

`models/` and `adapters/` are gitignored (root `.gitignore`).

## Data

`pipeline/data/train_de.jsonl` did not exist yet, and `datagen/generate.py` (its dry run) wasn't written yet, so
`make_data.py` builds a small fallback set:

- Prompts are the real DE student agent prompts (`datagen/student_prompts/de/agent_system.txt`,
  `agent_user.txt`). Tool schemas are the real `cherenkov.tools.TOOLS` (6 tools), imported read-only from
  `pipeline/src`.
- **Every tool result is real.** It comes from `cherenkov.tools.ToolRuntime` on `corpus/fixtures/demo.jsonl`.
  The only regulatory text is that FIXTURE text. Final answers paraphrase it in German, cite it as
  `[n]` + `Quellen:` (`[n] DE · FIX-DE · § 1 · Stand <as_of> · <url>`) and add a FIXTURE disclaimer.
- 39 trajectories: 11 drafting the DE participation section (get_procedure_stage → search_law → check_citation;
  1 with no version in force, so cannot verify), 8 CZ siting summaries with dates before and after the
  2025-07-01 version switch, 12 safety-verdict refusals (9 call `ask_human_expert`, 3 refuse directly),
  5 "nicht verifizierbar" (a number or deadline asked for, search returns nothing that has it), and 3 asking for
  an outdated version.
- Split: 31 train, 8 valid trajectories. Expanded to 84 / 21 mlx examples (see below). 5 held-out eval prompts
  in `data/eval_prompts.jsonl` use phrasings not in the training templates.
- Length: 1,745–3,067 tokens per example (mean 2,160). **The 6 tool schemas alone are ~1.5k tokens.**

Files: `data/trajectories_{train,valid}.jsonl` hold one full trajectory per line, in the Nebius-compatible
shape `{"messages", "tools"}`. `data/mlx/{train,valid}.jsonl` hold the expanded examples.

## mlx-lm chat format findings (from `mlx_lm/tuner/datasets.py`, v0.32.2)

- `ChatDataset.process` calls `tokenizer.apply_chat_template(messages, tools=d.get("tools"))`. So the per-example
  OpenAI `tools` array and assistant `tool_calls` are passed straight to the model's Jinja template. No
  conversion is needed. Qwen3's template renders `tools` into the system prompt and `tool_calls` as
  `<tool_call>{"name", "arguments"}</tool_call>`. It accepts `function.arguments` as a JSON string or an object.
  `role: "tool"` messages become `<tool_response>` blocks inside a user turn. Checked by rendering a trajectory.
- **`mask_prompt: true` trains only the last message** (offset = tokens of `messages[:-1]` + generation
  prompt). Intermediate assistant turns, which hold the tool calls, would count as prompt and get no loss.
  Without `mask_prompt`, loss covers everything, including the system prompt, the tool schemas and the tool
  results. To train tool calling *and* the final answer, `make_data.py` expands each trajectory into one example
  per assistant turn (a prefix ending in that turn) and trains with `mask_prompt: true`.
- Qwen3 template detail: the last assistant message after the final user turn is rendered with an empty
  `<think>\n\n</think>\n\n` prefix, and earlier turns have none. At inference with `enable_thinking=False`, the
  generation prompt adds the same empty think block. Training and inference match. Evaluate with
  `enable_thinking=False`.
- Examples longer than `max_seq_length` are truncated at the end, cutting off the trained answer. Hence
  `max_seq_length: 3200`, not 2048.

## What this would and would not prove

Once it runs, it proves the JSONL shape, the Qwen3 template with tools, loss masking and the adapter
load/generate loop. It does not prove quality (tiny, templated data, 4-bit 4B), and the MLX adapter is not
transferable to Nebius (quantized base, MLX format; Nebius needs PEFT on the exact HF base).

## Qwen3-8B-4bit?

Not on this machine as it is now. The download is ~4.6 GB (more than the free disk), and RAM is already under
swap pressure for 4B.
