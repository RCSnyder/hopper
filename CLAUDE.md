# CLAUDE.md

Read `spec/project.yaml` for all project context — vision, architecture, contract, gotchas, and learnings.

## What this repo is

Personal GPU-rental harness. Provisions a vLLM pod on Vast.ai or RunPod, exposes it over Tailscale, kills it when the daily budget is spent. Everything else (agent harness, prompt routing, workflow tooling) lives in `~/code/orchestrator` and consumes hopper's output via Tailscale hostnames — don't reach back across the boundary.

## Approach Before Implementation

Before writing code, running destructive commands, or creating multi-file artifacts, state the approach in 3 bullets:

1. **Files**: which files will be created or modified
2. **Approach**: the specific change in one sentence — not the goal, the mechanism
3. **Not doing**: what's deliberately out of scope for this step

Skip only for trivial single-file edits under ~10 lines.

## Minimal Fixes

The repo is small and deliberate. Resist abstractions, fallbacks, and "while I'm here" cleanups. The dispatcher works because it's a name-based router with no registry, no plugin system, no framework — keep it that way. If a refactor starts feeling generic, stop and confirm.

## Root-Cause Debugging

Vendor CLIs lie often (Vast's `gpu_ram` filter silently returns zero results, `--ssh` provisions but doesn't start, `destroy` prompts interactively, hosts go offline mid-session). When something fails:

- First check whether the CLI itself is the bug — `docs/gpu-runbook.md` summarizes confirmed Vast quirks and links to the archived session notes. Don't layer guardrails on top of a vendor-CLI bug; document it and work around it explicitly.
- Don't assume a CLI flag works because it's documented. Verify with `--raw` output.
- The supervise loop is cost/hours-only by design. Don't add health recovery — that's a separate concern that was deliberately dropped.

## Vendor contract

Adding or modifying a vendor means touching `src/vendors/<name>.sh`. The contract is name-based: the dispatcher in `src/gpu.sh` calls `<vendor>_<command>` via bash function indirection. Required functions: `create`, `terminate`, `ssh`, `status`, `logs`. Optional: `tunnel`, `restart_vllm`, `health`. `supervise` and `spend` should be one-liners that delegate to the shared `supervise_loop` and `compute_spend_today` in `src/lib/gpu-common.sh`.

When you add a vendor, the dispatcher's `KNOWN_COMMANDS` regex in `src/gpu.sh` may need a new verb. The list there is the canonical command surface — keep it in sync.

## Spend log

`SPEND_LOG` (default `src/.spend-log` via `gpu-common.sh`, overrideable with the `SPEND_LOG` env var) is vendor-agnostic — `record_spend_start <rate>` accepts an explicit rate so vendors with different pricing APIs (Vast's `dph_total`, RunPod's `costPerHr`) can write to the same log without forking it. `compute_spend_today` is pod-id-keyed; mixed-vendor logs work transparently.

If you change the log format, you'll break `compute_spend_today`'s awk parser. Keep the format `<epoch> <pod_id> <rate_or_STOP>`.
