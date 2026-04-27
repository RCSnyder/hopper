# Cline setup (VS Code extension)

Point [Cline](https://cline.bot) at a vLLM pod served by hopper. Cline talks to any OpenAI-compatible endpoint, so this is a settings-only change — no plugins, no proxies.

## Prereqs

- A running vLLM pod (`gpu.sh vast create` or `gpu.sh runpod create`).
- The pod is reachable from your laptop via Tailscale — `curl http://vllm-qwen27b-vast:8000/v1/models` returns the model list.
- VS Code with the Cline extension installed.

## Configure Cline

In VS Code: open Cline's settings (gear icon in the Cline panel) and set:

| Field | Value |
|---|---|
| API Provider | OpenAI Compatible |
| Base URL | `http://vllm-qwen27b-vast:8000/v1` |
| API Key | anything non-empty (vLLM doesn't validate; Cline just requires the field) |
| Model ID | `cyankiwi/Qwen3.6-27B-AWQ-INT4` (or whatever `VLLM_MODEL` is set to in your active profile) |

The Tailscale hostname (`vllm-qwen27b-vast`) comes from your hopper profile's `TAILSCALE_HOSTNAME`. If you used a different profile, swap accordingly — `gpu.sh <vendor> status` prints the active hostname.

## Verify

Open Cline, send a one-line message like "say hi". You should see a response within a second or two. If it hangs:

- Check the pod is up: `gpu.sh vast status`
- Check vLLM is serving: `curl http://vllm-qwen27b-vast:8000/v1/models`
- Check Tailscale on your laptop is connected and resolving the hostname.

## Tuning

The defaults work, but a couple of knobs are worth knowing about:

- **Context window**: Cline auto-detects the model's max context. If you're hitting truncation, the pod's `VLLM_MAX_LEN` (set in the profile, default 65536) is the real ceiling.
- **Tool calls**: Cline uses native OpenAI-style function calling. The Qwen3.6 profile sets `VLLM_TOOL_PARSER="qwen3_coder"` which handles this correctly. If tool calls fail silently, check `gpu.sh vast logs` for parser errors.
- **System prompts**: Cline ships its own system prompt; the pod doesn't need any extra config to receive it. Don't override unless you know why.

## Switching models

Each hopper profile maps to a different vLLM model. To switch:

1. `gpu.sh <vendor> terminate` (or wait for the supervisor to do it)
2. Set `PROFILE=<new-profile>` and `gpu.sh <vendor> create`
3. In Cline settings, update the **Model ID** field to match the new profile's `VLLM_MODEL`.

The Tailscale hostname can stay the same across profiles if you want — set `TAILSCALE_HOSTNAME=vllm-coder` in each profile so Cline never has to be reconfigured.

## Gotchas

- **Cline caches the model list** on first connect. After switching models, click "Refresh Models" in the Cline settings or it'll send the old `model` ID and vLLM will reject it.
- **No streaming on slow tailnets.** If you're on a flaky mobile connection, streaming responses can stall mid-token. Disable streaming in Cline settings as a workaround.
- **API key field can't be blank** even though vLLM doesn't validate. Type literally anything (`x`, `none`, your name).
