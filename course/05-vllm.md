# Lesson 05 — vLLM

## Why

A GPU only becomes useful when something is serving a model on it. vLLM is that something — a fast inference server that exposes any HuggingFace model behind an OpenAI-compatible REST API. Same endpoints (`/v1/models`, `/v1/chat/completions`), same JSON shape. Anything that talks to OpenAI talks to vLLM.

The OpenAI-compatible API is the *contract* that makes the rest of the course work. Pi, Cline, raw `curl`, the OpenAI Python SDK — all of them plug into the same hole by changing one string (the base URL).

## What you should know about this

- **vLLM runs on the pod, not your laptop.** `setup-vllm.sh` already installed and started it during lesson 04. This lesson is about *using* it from your laptop.
- **The pod is reachable by Tailscale hostname.** Default: `vllm-qwen27b-vast` on port 8000. No port forwarding, no `localhost`, no SSH tunnel. Just an HTTP URL on your tailnet.
- **The OpenAI HTTP API is the seam, not vLLM specifically.** Any OpenAI-compatible server (Ollama, TGI, llama.cpp's server, Together, OpenAI itself) plugs into the same hole. Lesson 07's Pi config is one JSON file pointing at a `baseUrl`.
- **Why vLLM and not Ollama, TGI, or llama.cpp.** All four serve open-weight models behind an HTTP API; the differences are about hardware fit. vLLM is built for GPU serving with paged attention and continuous batching — that's the throughput trick that gets 60+ tokens/second on a 27B model on an A100. Ollama is laptop-convenience-first and underutilizes paid GPU time. TGI is in vLLM's lane (comparable throughput, less common). llama.cpp is CPU-first with optional GPU offload — the wrong tool for 27B at full precision. vLLM is the current best fit for paid datacenter GPUs.

## How

**Bring a pod up** (skip if one is still running from lesson 04):

```bash
cd ~/code/hopper
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast create
```

Wait for `vLLM server started.` Then verify:

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast status
```

The status line includes the Tailscale hostname (default: `vllm-qwen27b-vast`). That's the address of your model.

**Smoke test 1: list models.**

```bash
curl -s http://vllm-qwen27b-vast:8000/v1/models | jq
```

You should see a JSON response listing one model — the `VLLM_MODEL` from your profile. If the request hangs:

- `tailscale status` — does the pod's hostname appear?
- `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast logs` — what does vLLM say? It might still be loading weights.
- `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast status` — is the pod actually running?

**Smoke test 2: a chat completion.**

```bash
curl -s http://vllm-qwen27b-vast:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "cyankiwi/Qwen3.6-27B-AWQ-INT4",
    "messages": [{"role": "user", "content": "In one sentence: what does tmux do?"}],
    "max_tokens": 100
  }' | jq -r '.choices[0].message.content'
```

You should get a coherent one-sentence answer. If you do, **the model is working**. From here on every client in the course (Pi, Cline, curl) is just a different way to call this same endpoint.

If the response is gibberish or the model name in the error is different from your profile's `VLLM_MODEL`, double-check the profile and recreate the pod.

**Watch the logs.** In another terminal:

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast logs
```

This tails `/workspace/vllm-vllm-qwen27b-vast.log` over SSH. Send another chat completion from the first terminal and you'll see vLLM log the request, the prompt token count, and the generation throughput. Those numbers are why the GPU is worth renting.

**Smoke test 3 (optional): the Python SDK.** vLLM is OpenAI-compatible, so the SDK works with no changes other than the base URL:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://vllm-qwen27b-vast:8000/v1",
    api_key="not-used",   # vLLM doesn't check; pass anything non-empty
)

resp = client.chat.completions.create(
    model="cyankiwi/Qwen3.6-27B-AWQ-INT4",
    messages=[{"role": "user", "content": "Hi"}],
)
print(resp.choices[0].message.content)
```

Save as `smoke.py`, run it. If it prints a reply, every Python tool that uses the OpenAI SDK can now point at your pod by changing one line.

**Leave the pod running for lesson 06.** The supervise loop wants a live pod to demonstrate against. If you do need to step away for hours, terminate now and re-create at the start of lesson 06; the spend log keeps adding up correctly across the gap.

## References

- [vLLM docs](https://docs.vllm.ai/) — install, supported models, performance tuning.
- [OpenAI Chat Completions API](https://platform.openai.com/docs/api-reference/chat) — the contract vLLM implements.
- `src/setup-vllm.sh` — the script running on the pod. Worth a read once.
- `docs/H100_A100_FIXES.md` — vLLM quirks specific to Hopper/Ampere GPUs.

## Checkpoint

- [ ] `curl http://<pod>:8000/v1/models | jq` returned a model.
- [ ] A chat completion came back coherent.
- [ ] `./src/gpu.sh vast logs` showed your requests being processed.
- [ ] You've internalized one fact: *the pod is just an OpenAI-compatible URL on my tailnet.*
- [ ] **Understand:** you can explain why the OpenAI HTTP API matters as a *contract* — every client (Pi, Cline, curl, the OpenAI SDK) plugs into the same hole, so swapping the model server, the model, or the GPU vendor doesn't break clients.

## Next step

**Lesson 06 — Budget guard.** The supervise loop that ensures forgetting to terminate doesn't cost $200.
