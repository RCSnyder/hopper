# hopper

Multi-vendor GPU rental harness. Provisions a vLLM pod on Vast.ai or RunPod, exposes it over Tailscale, kills it when the daily budget is spent.

## Quickstart

```bash
# 1. Pick a profile and a vendor
export PROFILE=qwen3.6-27b-4b-vast
export VAST_OFFER_ID=<id from gpu.sh vast search>

# 2. Create the pod (provisions, installs vLLM, brings up Tailscale)
./src/gpu.sh vast create

# 3. In another terminal, watch the budget
DAILY_BUDGET=5 DAILY_HOURS=4 ./src/gpu.sh vast supervise

# 4. Use it (Tailscale handles routing — no port-forward)
curl http://vllm-qwen27b-vast:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"cyankiwi/Qwen3.6-27B-AWQ-INT4","messages":[{"role":"user","content":"hi"}]}'

# 5. Tear it down
./src/gpu.sh vast terminate
```

## Layout

| Path | Purpose |
|---|---|
| `src/gpu.sh` | Vendor dispatcher. `gpu.sh <vendor> <command>` → `<vendor>_<command>`. |
| `src/lib/gpu-common.sh` | Shared: env loading, spend log, supervise loop, tunnel mgmt. |
| `src/vendors/runpod.sh` | RunPod implementation. |
| `src/vendors/vast.sh` | Vast.ai implementation. |
| `src/profiles/*.env` | Per-model + per-GPU configs. Loaded via `PROFILE=name`. |
| `src/setup-vllm.sh` | Runs on the pod; installs vLLM, joins Tailscale, serves the model. |
| `src/remote-session.sh` | Mac-side tmux helper for mobile sessions over Tailscale. |
| `docs/` | Vendor-specific runbooks (Vast bugs, H100/A100 vLLM quirks). |

## Commands

```
gpu.sh <vendor> create         # provision pod, install vLLM, bring up Tailscale
gpu.sh <vendor> ssh            # interactive shell on pod
gpu.sh <vendor> tunnel         # SSH tunnel localhost:8000 -> pod:8000 (fallback if Tailscale absent)
gpu.sh <vendor> status         # pod state + tunnel + vLLM health
gpu.sh <vendor> logs           # tail vLLM log on the pod
gpu.sh <vendor> spend          # today's accumulated spend + hours
gpu.sh <vendor> supervise      # cost/hours watchdog, terminates on cap with grace countdown
gpu.sh <vendor> terminate      # destroy the pod (network volume survives if used)
gpu.sh vast search             # list affordable Vast offers (works around broken CLI filter)
```

Vendors: `runpod`, `vast`. Default vendor controlled by `DEFAULT_GPU_VENDOR` (fallback: `vast`).

## Supervisor

The supervisor is a cost/hours watchdog — not a health-recovery agent. On budget or hours cap hit it notifies, counts down `SUPERVISOR_GRACE_SECS` (default 60s) so you can finish what you're doing or Ctrl+C to abort, then terminates.

```
DAILY_BUDGET=5              # $/day before terminate
DAILY_HOURS=4               # optional uptime cap; empty = no hours cap
SUPERVISOR_POLL_SECS=30     # check interval
SUPERVISOR_GRACE_SECS=60    # countdown before terminate
```

## Adding a vendor

1. Drop `src/vendors/<name>.sh`.
2. Implement `<name>_create`, `<name>_terminate`, `<name>_ssh`, `<name>_status`, `<name>_logs`. Optionally `<name>_tunnel`.
3. `<name>_supervise` and `<name>_spend` can be one-liners that call the shared `supervise_loop` and `compute_spend_today`.

## End-to-end setup guides

- [Termius mobile setup](docs/setup-termius.md) — Android phone → Tailscale → Mac → tmux workspaces. Supervise the pod and drop into your agent from your phone.
- [Cline setup](docs/setup-cline.md) — VS Code extension pointed at the vLLM endpoint. Settings-only, works out of the box.
- [Cost analysis: $100/month with 27B](docs/cost-analysis.md) — how to size the budget, why these GPU/model choices, when self-hosted stops winning.

The Pi coding agent (https://shittycodingagent.ai) is configured at `~/.pi/agent/models.json` to point at the same Tailscale endpoint Cline uses. A standalone blog post covers the end-to-end Pi setup (tracked separately).

## Known gotchas

See `spec/project.yaml` `gotchas:` for the full list, and `docs/VAST_AUTOMATION_LESSONS.md` / `docs/H100_A100_FIXES.md` for vendor-specific war stories.
