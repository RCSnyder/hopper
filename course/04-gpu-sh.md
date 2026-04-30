# Lesson 04 — `gpu.sh`

## Why

`gpu.sh vast create` and `gpu.sh vast terminate` are commands you'll run *every working day* under the ~5hr/day shape. The design principle is "make the thing you do daily into one keystroke." A workflow that took six commands to spin up a pod would not survive contact with a real workweek.

`gpu.sh` is the single entry point. It takes a *profile* — a small env file describing what model and what GPU you want — and turns it into a running pod with vLLM serving an OpenAI-compatible endpoint over Tailscale.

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

Three facts worth carrying forward:

- **The dispatcher is name-based.** `gpu.sh vast create` calls a bash function named `vast_create` defined in `src/vendors/vast.sh`. There's no plugin system, no registry, no framework — just function names. Adding a vendor is dropping a file. Read `src/gpu.sh` end-to-end (134 lines) when you have a moment; it's the clearest tour of how the harness works.
- **Profiles are per-invocation, not machine-wide.** `gpu.sh` reads `PROFILE=<name>` from the command line to decide which file in `src/profiles/` to load. Pass it per command rather than exporting it; that way switching models is one prefix change, not an edit-and-re-source dance.
- **Pods take ~10–15 minutes to come up.** Image pulls dominate. That's the cost of cheap.

The course's profile is `src/profiles/qwen3.6-27b-4b-vast.env`. Open it once and read it — the shape is small:

```bash
POD_NAME="vllm-qwen27b-vast"           # Tailscale hostname for the pod
VLLM_MODEL="cyankiwi/Qwen3.6-27B-AWQ-INT4"
VLLM_MAX_LEN=65536                      # context window
VAST_OFFER_ID="33845176"                # which offer to rent
VAST_IMAGE="vastai/pytorch:cuda-12.8.1-auto"
VAST_DISK_GB=100
VOLUME_MOUNT_PATH=/workspace
```

These are the knobs. Everything else (Tailscale auth, vLLM port, GPU memory utilization) has sensible defaults in `setup-vllm.sh` and `gpu-common.sh`.

## How

**Pin a fresh offer ID into the profile.** Vast offers come and go — the one in the file at write-time may not exist anymore. Take the `id` you noted in lesson 03 and edit `src/profiles/qwen3.6-27b-4b-vast.env`:

```bash
# In your editor, change the line:
VAST_OFFER_ID="<paste your id from lesson 03>"
```

If you skip this and the pinned ID is stale, `gpu.sh vast create` will tell you the offer is gone — go rerun lesson 03's search and try again.

**Confirm the auth key is wired.** Lesson 02 saved your Tailscale auth key in `src/.env`. Verify:

```bash
grep TAILSCALE_AUTHKEY src/.env
```

If that line is missing or empty, go back to lesson 02. Without it the pod boots but never joins your tailnet, and you can't reach vLLM.

**Optional: auto-load `src/.env` with direnv.** If you'd rather not type `set -a; source src/.env; set +a` every shell, drop a `.envrc` into the repo root with `dotenv` plus `export PROFILE=qwen3.6-27b-4b-vast` and run `direnv allow`. Cd into the repo and the env loads automatically. Optional convenience; not required.

**Create the pod.**

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast create
```

What happens, in order:

1. The script reads the profile.
2. `vastai create instance "$VAST_OFFER_ID" --ssh ...` rents the GPU.
3. The script waits for SSH (10–15 minutes on a fresh pod — image pulls dominate).
4. It uploads `setup-vllm.sh` and runs it on the pod.
5. `setup-vllm.sh` installs vLLM, brings up Tailscale with your auth key, starts vLLM bound to the Tailscale interface on port 8000, tails the log.
6. The spend log (`~/.workflows/-/.spend-log`) records the start time and hourly rate.

Watch for these output milestones:

- `Creating on-demand instance: offer=... image=... disk=100GB` — Vast accepted the rental.
- `Waiting for SSH...` then eventually `SSH ready.`
- `Tailscale up. Hostname: vllm-qwen27b-vast` — the pod is on your tailnet.
- `vLLM server started.` — model loaded and serving.

**Check status.**

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast status
```

You should see the instance ID, its state (`running`), the Tailscale hostname, and a vLLM health probe. If the health probe fails, `setup-vllm.sh` may still be loading the model — give it a few minutes and retry.

**Look at what you spent.**

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast spend
```

Reads `~/.workflows/-/.spend-log` and prints today's accumulated cost across all pods. Should be pennies; the pod just came up.

**Terminate.** You're done with this pod for now (lesson 05 brings up a fresh one to actually use vLLM):

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast terminate
```

This calls `vastai destroy instance` (with `yes |` piped in, because Vast's CLI prompts interactively otherwise) and writes a STOP entry to the spend log so the cost stops accumulating. Verify:

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast status   # should say no instance running
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast spend    # what you actually spent
```

## References

- `src/gpu.sh` (134 lines) — the dispatcher. The cleanest tour of the harness.
- `src/lib/gpu-common.sh` — env loading, spend log, supervise loop.
- `src/vendors/vast.sh` — Vast-specific create/terminate/status logic.
- `docs/VAST_AUTOMATION_LESSONS.md` — Vast quirks with workarounds.
- `direnv` documentation — [direnv.net](https://direnv.net/).

## Checkpoint

- [ ] `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast create` ran end-to-end and produced a pod whose Tailscale hostname appeared in `tailscale status`.
- [ ] `./src/gpu.sh vast status` confirmed the pod was healthy.
- [ ] `./src/gpu.sh vast spend` printed a small number.
- [ ] `./src/gpu.sh vast terminate` cleaned up cleanly.
- [ ] **Understand:** you can explain why the dispatcher is *name-based* (e.g. `vast_create`, `runpod_create`) instead of a plugin registry — *contracts at every seam, no framework code, adding a vendor is dropping a file.*

## Next step

**Lesson 05 — vLLM.** Bring a fresh pod up and actually talk to the model from your laptop.
