# Local reproduction

- [llama.cpp release b9500](https://github.com/ggml-org/llama.cpp/releases/tag/b9500), CPU, Ubuntu x64 build; three threads and three concurrent slots per model, 6,144 total context (2,048 per slot).
- [Qwen2.5-0.5B-Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF), Q4_K_M; [SmolLM2-360M-Instruct GGUF](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF), Q8_0. Weight and executable identities in `runtime.sha256`; neither is redistributed here. Use filenames listed in the checksum file or check each digest against your own corresponding file.
- Model repository revisions: Qwen `9217f5db79a29953eb74d5343926648285ec7e67` and SmolLM2 `593b5a2e04c8f3e4ee880263f93e0bd2901ad47f`.
- Fixed prompt and JSON schema (both checked into `run_model.py`), temperature 0, seed 20261217, maximum 160 output tokens. Each call used a new one-message request with no conversation history; requests were shuffled with a fixed seed, with three concurrent requests per model. Card order was claim-specific and fixed. CPU/platform and library differences may affect exact generations.
- Each system saw exactly the same 24 claims in three conditions: closed book, TF-IDF top three, and full set of 12 evidence cards. The last is a full context pool, **not** a gold-citation oracle. Models saw neither labels nor condition names. Zero paid API calls.
- Fresh runs: start one server per model, or rerun sequentially with the same flags and use new output paths to preserve the included run. From the repository root:

```sh
llama-server -m qwen.gguf --host 127.0.0.1 --port 18151 -t 3 -tb 3 -c 6144 -np 3
# In another terminal:
python run_model.py --port 18151 --out qwen_rerun
# Repeat with smol.gguf and a separate output file.
python verify_results.py
```

`verify_results.py` reproduces the reported metrics from the frozen inputs and raw logs without weights or a server. The logs preserve format failures separately and the scorer does not extract JSON from prose. No malformed result is retried. For any new study, separate families by entire release or publisher before adapting prompts, obtain a second coder, and compare against a human source-and-denominator checklist.
