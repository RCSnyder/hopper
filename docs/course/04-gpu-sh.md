# Lesson 04 - `gpu.sh`: provision, serve, supervise

[← Previous: Lesson 03 — Vast.ai](03-vast-ai.md) · **Next: [Lesson 05 — Pi →](05-pi.md)**

This is where the rented GPU turns into an LLM API you can actually call. `gpu.sh` is the wrapper around the messy parts: rent the pod, run the setup script, bring it onto Tailscale, start vLLM, and keep an eye on the bill.

At the end of the lesson, you should have a pod running, a `/v1/models` response from vLLM, and a basic feel for how the harness is stitched together.

## Why

[Lesson 03](03-vast-ai.md) ended with a pinned offer ID and a verified API key which is more like a recipe, not a running machine. Turning that recipe into a callable model server by hand is six error-prone steps: `vastai create`, wait for SSH, copy the setup script, install vLLM, join the tailnet, start the server. Running that loop every morning is the fastest way to abandon the workflow.

`gpu.sh` collapses those steps into one command and adds the one piece you can't safely skip: a budget watchdog that terminates the pod when your daily cap is hit. The harness exists so the daily on/off rhythm stays boring and so a forgotten pod can't quietly burn $144 over a long weekend.

## What you should know about this

The harness has five moving parts:

```
src/
├── gpu.sh              # the dispatcher — routes <vendor> <command>
├── lib/
│   └── gpu-common.sh   # shared bits: env loading, spend log, supervise loop
├── vendors/
│   ├── vast.sh         # Vast.ai create/terminate/status/...
│   └── runpod.sh       # RunPod equivalent
├── profiles/
│   └── *.env           # what model + what GPU
└── setup-vllm.sh       # runs ON THE POD — installs vLLM, joins tailnet

```

Two operational facts:

- **Profiles are per invocation, not machine-wide.** `gpu.sh` reads `PROFILE=<name>` from the command line to decide which file in `src/profiles/` to load. Switching models is one prefix change rather than exporting it.
- **Pods take ~10–15 minutes to come up.** Network volumes can reduce model download time, but this course keeps the first setup simple: create a pod, install vLLM, confirm it responds, then optimize later.

## Setup

1. **Set the budget cap**

`src/.env` already has these:

```bash
grep -E "DAILY_(BUDGET|HOURS)|SUPERVISOR_" src/.env
```

You should see the following:

```
DAILY_BUDGET=5
DAILY_HOURS=5
SUPERVISOR_POLL_SECS=30
SUPERVISOR_GRACE_SECS=60
```

Caps live in `src/.env`, not profiles, because budget is shared across profiles on this machine.

2. **Create the pod**

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast create
```

Watch for these milestones:

- `Creating on-demand instance: offer=...` — Vast accepted the rental
- `SSH ready.` — the pod is reachable
- `Tailscale up. Hostname: vllm-qwen27b-vast` — the pod is on your tailnet
- `vLLM server started.` — model loaded and serving

If provisioning stalls or fails, check the failure point before retrying:

- **Image pull delay.** Fresh Vast hosts can spend 10–15 minutes pulling the CUDA/PyTorch image before SSH is ready. The create command prints status while it waits; do not cancel just because the first few minutes are quiet.
- **SSH not ready.** If the instance exists but SSH never becomes reachable, run `vastai show instances --raw | jq '.[0] | {id, actual_status, status_msg, ssh_host, ssh_port}'` and check whether Vast is still loading or has reported a host-side error.
- **Missing SSH key.** If you see permission errors, confirm `vastai show ssh-keys` includes your laptop's public key from [lesson 03](03-vast-ai.md), then terminate the failed pod and create a fresh one.
- **Bad or stale offer ID.** If Vast rejects the offer or creates the wrong shape of machine, rerun `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast search` and update `VAST_OFFER_ID`.
- **Tailscale auth failure.** If SSH works but the pod never appears in `tailscale status`, check that `TAILSCALE_AUTHKEY` in `src/.env` is non-empty, unexpired, reusable, ephemeral, and pre-approved.
- **vLLM still loading.** If Tailscale is up but `/v1/models` hangs, run `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast logs`. Model download and load can take several more minutes on a fresh pod.

3. **The supervisor is already running**

`gpu.sh vast create` ends by spawning the supervisor in a detached tmux session called `guard` so it survives the terminal that ran `create`. You don't need a second terminal. To watch the heartbeat:

```bash
tmux attach -t guard      # see the loop polling every 30s; Ctrl-b d to leave it running
```

`gpu.sh vast terminate` stops the `guard` session as part of teardown — no zombie supervisor against a dead pod.

> ⚠️ **The supervisor still depends on the host being awake.** If your laptop sleeps, the tmux session pauses and the GPU keeps billing. Keep the laptop lid open while a pod is up.
>
> If you don't want the auto-launched tmux session — running headless, scripting against the harness, want a different session name — set `AUTO_SUPERVISE=0` on the `create` line. The pod still comes up; you're just on the hook for terminating it manually before the daily cap.

1. **Confirm the endpoint answers**

```bash
curl -s http://vllm-qwen27b-vast:8000/v1/models | jq
```

You should see the same model that you set from your profile.

If the request hangs, check these:

- `tailscale status` (does the pod's hostname appear?)
- `./src/gpu.sh vast logs` (vLLM might still be loading weights).

At this point, the pod is serving and the supervisor is watching the bill. The rest of this lesson is about what happened under the hood.

## How it works

### 1. Dispatcher

`gpu.sh vast create` calls a bash function named `vast_create` defined in `src/vendors/vast.sh`. Adding a vendor means adding a file in `src/vendors/` and implementing the same function names for that vendor.

Read `src/gpu.sh` end-to-end when you have a moment. It is short, and it explains the harness better than a diagram. Every vendor file exposes functions such as `<vendor>_create`, `<vendor>_terminate`, and `<vendor>_status`. The dispatcher builds the function name and calls it.

### 2. API Contract

vLLM speaks the OpenAI HTTP API. Same endpoints (`/v1/models`, `/v1/chat/completions`), same JSON shape. Anything that can talk to OpenAI talks to your pod by changing the base URL.

Pi ([lesson 05](05-pi.md)), `curl`, the OpenAI Python SDK, and Cline can all use this API. The client only needs a different `baseUrl` when the pod hostname changes. The request and response shape stays stable, so model swaps, pod changes, and even a different OpenAI-compatible server do not force client rewrites.

### 3. Guard

The expensive mistake is not a failed setup; it is forgetting to turn the pod off. A $2/hr pod left running for a long weekend is $144. The budget guard exists to make that mistake harder.

The guard itself is a small bash loop in `src/lib/gpu-common.sh` called `supervise_loop`. It polls the spend log, compares the running total to your cap, and terminates the pod when the cap is hit, with a 60-second grace countdown so you can cancel if you are still using it. No daemons, no cron, no cloud functions.

You started it during setup in a separate terminal or tmux pane. It does _one_ job and stays out of your way until the budget hits.

Two facts about the supervisor's narrowness:

- **Spend log.** By default, `gpu.sh` writes spend records to `src/.spend-log` unless you override `SPEND_LOG`. The file is append-only, with records shaped like `<epoch> <pod_id> <rate_or_STOP>`. The supervisor reads this file; deleting it erases today's tally.
- **It does not auto-recover.** Spot interruptions, vLLM crashes, network blips — the supervisor ignores all of them. Health recovery is a separate concern that was deliberately dropped.

**Note:** You can still terminate manually; the supervisor is the automatic backstop.

## References

- `src/gpu.sh` (134 lines) — the dispatcher. The cleanest tour of the harness.
- `src/lib/gpu-common.sh` — env loading, spend log, supervise loop. `compute_spend_today` is around line 271 — forty lines of awk paired with the while-true. Worth reading; this is the math your money depends on.
- `src/vendors/vast.sh` — Vast-specific create/terminate/status logic.
- `src/setup-vllm.sh` — what runs on the pod after SSH is up.
- [GPU runbook](../gpu-runbook.md) — Vast quirks with workarounds.
- [vLLM docs](https://docs.vllm.ai/) and the [OpenAI Chat Completions API](https://platform.openai.com/docs/api-reference/chat) — the contract vLLM implements.

## Checkpoint

- [ ] `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast create` ran end-to-end and the pod's Tailscale hostname appeared in `tailscale status`.
- [ ] `curl http://<pod>:8000/v1/models | jq` returned a model.
- [ ] `tmux attach -t guard` shows the auto-launched supervisor printing a heartbeat every 30 seconds.
- [ ] `./src/gpu.sh vast terminate` cleaned up cleanly and `./src/gpu.sh vast spend` printed a small number.
- [ ] You can name what each of the three ideas (dispatcher, contract, guard) gives you and where it lives in the code.

## Next step

**[Lesson 05 — Pi](05-pi.md).** The CLI coding agent that lives inside tmux and points at your vLLM pod through the contract you just confirmed.

---

[← Previous: Lesson 03 — Vast.ai](03-vast-ai.md) · **Next: [Lesson 05 — Pi →](05-pi.md)**
