# Lesson 06 — Budget guard

## Why

The single most expensive failure mode of GPU rental is forgetting to turn it off. A $2/hr pod left running for a long weekend is $144. Left running for a month, it's $1,440. The budget guard makes that arithmetic impossible.

The mechanism is a small bash loop in `src/lib/gpu-common.sh` called `supervise_loop`. It polls the spend log, compares the running total to a budget, and terminates the pod when the budget is hit (with a configurable grace countdown so you can cancel if you're still using it). No daemons, no cron, no cloud functions. A while-true that watches a number.

## What you should know about this

- **The supervisor enforces the ~5hr/day shape.** It's not a safety rail, it's the *shape of the workday*. You spin up in the morning, work, the supervisor kills the pod when budget hits.
- **The spend log is `~/.workflows/-/.spend-log`.** Append-only text file with one line per pod start and stop. Format: `<epoch> <pod_id> <rate_or_STOP>`. The supervisor reads this; deleting it would erase today's tally.
- **The supervisor does *one* job.** It does **not** auto-recreate spot-interrupted pods. It does **not** restart vLLM if it crashes. Health recovery is a separate concern that was deliberately dropped — the supervisor's narrowness is what makes it trustworthy.
- **Caps live in `src/.env`, not in profiles.** A budget cap is machine-wide ("never spend more than $5/day on this laptop"), not model-specific. That's why it's in `src/.env` alongside auth keys.

A typical day:

```
09:00  ./src/gpu.sh vast create        # pod boots, vLLM starts
09:00  ./src/gpu.sh vast supervise &   # budget guard runs in background tmux pane
09:05  start working                   # Pi, curl, Python — whatever
14:00  the supervise loop hits $5      # 5 hours × $1/hr A100 SXM4
14:00  60-second grace countdown       # Ctrl-C to extend
14:01  pod terminated                  # billing stops
```

You don't babysit the pod; the loop does. If you're still mid-flow at 14:00 you'll see the grace countdown and can cancel — but the *default* is "terminate." You opt in to spending more, not out.

## How

**Set the cap.** The template you copied in lesson 02 already has these:

```bash
grep -E "DAILY_(BUDGET|HOURS)|SUPERVISOR_" src/.env
```

You should see:

```
DAILY_BUDGET=5
DAILY_HOURS=5
SUPERVISOR_POLL_SECS=30
SUPERVISOR_GRACE_SECS=60
```

Adjust if you want a tighter or looser cap. Either cap (whichever fires first) terminates the pod. `DAILY_HOURS` is optional belt-and-suspenders; many people just use the dollar cap.

**Run the supervisor** (with a pod up from lesson 05):

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast supervise
```

You'll see:

```
Pod supervisor starting (poll=30s budget=$5/day hours=5/day grace=60s).
Ctrl+C to stop. Logs: ~/.workflows/-/.supervisor.log
```

It loops forever, polling every 30 seconds, writing OK lines to the log. Leave it in a separate terminal window or — better — a separate tmux pane (`Ctrl-b "` to split horizontally).

**Force a budget hit (so you can see it work).** You don't want to wait five hours. Drop the budget temporarily:

```bash
# Kill the running supervisor (Ctrl-C in its terminal), then:
DAILY_BUDGET=0.10 PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast supervise
```

The inline `DAILY_BUDGET=0.10` overrides the value from `src/.env` for that one command. Within 30 seconds the loop notices you've spent more than $0.10:

```
[14:00:00] BUDGET HIT ($0.42 >= $0.10) — terminating in 60s. Ctrl+C to cancel.
[14:00:30] BUDGET HIT ($0.42 >= $0.10) — terminating in 30s. Ctrl+C to cancel.
[14:01:00] BUDGET HIT ($0.42 >= $0.10) — calling vast_terminate
```

Watch `./src/gpu.sh vast status` from another terminal — once the loop calls `vast_terminate`, the instance disappears.

**Confirm the spend log captured it.**

```bash
tail ~/.workflows/-/.spend-log
```

Format is `<epoch> <pod_id> <rate_or_STOP>`. You'll see a start line and a STOP line for the pod that was just killed.

**Re-create your pod** for the next lesson:

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast create
```

## References

- `src/lib/gpu-common.sh` — `compute_spend_today` is around line 271. Forty lines of awk paired with the while-true. Worth reading; this is the math your money depends on.
- `~/.workflows/-/.spend-log` — the source of truth for spend.
- `~/.workflows/-/.supervisor.log` — the supervisor's heartbeat log.
- `spec/project.yaml` `gotchas:` — explicitly notes that supervise is cost/hours-only by design.

## Checkpoint

- [ ] You ran `./src/gpu.sh vast supervise` and saw it polling.
- [ ] You forced a budget hit with `DAILY_BUDGET=0.10` and watched the supervisor terminate the pod.
- [ ] You looked at `~/.workflows/-/.spend-log` and recognized the format.
- [ ] You can describe what the supervisor doesn't do (no health recovery).
- [ ] **Understand:** you can explain why "cost is a first-class concern" is more than a slogan here — automatic termination is the *only* mechanism preventing forgotten-pod disasters, and the supervisor's narrowness (one job, no recovery scope creep) is what makes it trustworthy.

## Next step

**Lesson 07 — Pi.** The CLI coding agent that lives inside tmux and points at your vLLM.
