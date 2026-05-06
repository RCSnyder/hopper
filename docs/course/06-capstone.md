# Lesson 06 - Capstone: laptop ↔ phone ↔ laptop

| [← Previous: Lesson 05 — Pi](05-pi.md) |  |
| :--- | ---: |

## Why

This is the demo the rest of the course was building toward. Start Pi on your laptop, detach, pick it up from your phone, then come back to the laptop and continue in the same conversation. Same agent, same context, one GPU rented for the afternoon.

Every earlier lesson set up one part of that loop. This lesson just puts the pieces in order.

## What you should know about this

The capstone exercises the four design rules from the course README:

- **Separation.** Pi is the agent, vLLM is the model server, the supervisor is the budget watchdog. Three processes, each doing one thing, each survivable independently.
- **Contracts.** HTTP over Tailscale between Pi and vLLM. SSH over Tailscale between phone and laptop. tmux's attach/detach protocol between the terminal and the session. Each connection is something you can name and test.
- **Failure isolation.** Closing the laptop doesn't kill the agent. The phone disconnecting mid-prompt doesn't kill the agent. The model crashing doesn't kill the tmux session. Each layer fails independently.
- **Cost.** The supervisor has been running the whole time. While you were away, the GPU was still billing, but the budget cap was still in force.

Two operational facts that will save you fifteen minutes:

- **The laptop has to stay awake.** If the lid closes or the laptop sleeps, it drops off the tailnet and Termius can't reach it. Lid-open with screen-asleep is fine.
- **macOS ships with SSH disabled.** You'll enable it once below. After that, your phone can reach a shell on the laptop.

## How

### Pre-flight

Before starting the demo, confirm every piece is in place:

- [ ] `tailscale status` on the laptop shows your laptop **and** your phone
- [ ] You have your laptop's full Tailscale hostname written down (e.g. `mymac.tail4abc12.ts.net`)
- [ ] `./src/gpu.sh vast status` shows a running pod with vLLM serving
- [ ] `pi --provider vllm-vast --model cyankiwi/Qwen3.6-27B-AWQ-INT4 --print "hi"` from the laptop returns a reply
- [ ] Your phone's Termius public key is in `~/.ssh/authorized_keys` on the laptop

If any fail, fix it before continuing.

### Act 1 — Start at your laptop

Open a fresh terminal:

```bash
cd ~/code/hopper

# Start (or attach to) a named tmux session.
remote-session start work ~/code/some-project

# Inside tmux, drop into Pi:
pi --provider vllm-vast --model cyankiwi/Qwen3.6-27B-AWQ-INT4
```

Give Pi a real task:

```
read README.md and propose three concrete improvements
```

While Pi is working, **detach**: `Ctrl-b d`. Your terminal returns to a normal prompt. Pi keeps thinking inside the tmux session.

You can close your laptop's lid here if you want — but the laptop will sleep and Termius won't reach it. Better: leave the lid open, screen-asleep is fine, walk away.

### Act 2 — Pick up on your phone

Open Termius. Tap your laptop host. You're at your laptop's shell, on your phone:

```
cd ~/code/hopper
remote-session attach work
```

Pi is right there. The conversation you started on the laptop is on your phone's screen. Type a follow-up — the on-screen keyboard works, terminal mode in Termius supports `Tab` and arrow keys via the bar at the top:

```
ok now propose how to test improvement #2
```

Watch Pi work. When you're satisfied, **detach again** with `Ctrl-b d`. Sending `Ctrl` from a phone keyboard varies — figure out your device's path once, then make it one tap: in Termius, Settings → Snippets → New Snippet, body `\x02d` (the literal byte for `Ctrl-b` followed by `d`), bind it to the action bar.

Worst case, just close Termius — tmux keeps the session running on the laptop and you reattach normally next time.

Close Termius.

### Act 3 — Back to the laptop

```
remote-session attach work
```

Pi is still there. The phone's prompts are in the conversation history. Continue:

```
implement improvement #2 — write the patch
```

Same agent, same context, two screens over the lifetime of the conversation. That is the point of the capstone.

### Act 4 — Run the required self-test

The handoff above proves the terminal session survives. Now prove the setup can do real coding work across the same laptop → phone → laptop loop.

Run scenario 4 in [`docs/course/test/SCENARIOS.md`](test/SCENARIOS.md). It asks Pi to add a `clear` subcommand to the sample TODO app on the laptop, then write the test from the phone, then finish back on the laptop. If you skipped scenarios 1-3 earlier, run those first; scenario 4 assumes the bug fix and priority feature are already done.

After scenario 4's phone handoff, run the test suite from your laptop:

```bash
cd ~/code/hopper/docs/course/test
./run-tests.sh
```

You should see all 8 tests pass. That is the practical proof: same Pi session, two devices, real code changes, passing tests.

### Wind it down

The pod has been up since `vast create`, and the supervisor has been watching since then. You can shut things down yourself or let the budget guard do it.

```bash
# From inside the tmux session:
/quit                              # close Pi and return to the tmux shell
# Press Ctrl-b, then d, if you want to keep the tmux session for tomorrow.
# Or run `exit` once more if you want to close the tmux session too.

# From a normal shell:
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast terminate   # stop the GPU bill
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast spend       # what did today actually cost?
```

The goal is pod gone and billing stopped. The tmux session is optional: detach it if you want the shell workspace waiting tomorrow, or exit it if you are done.

## References

- [Lesson 05 — phone setup](05-pi.md) — Termius + Tailscale wiring, set up before you got here.
- `docs/course/test/SCENARIOS.md` scenario 4 — the same handoff exercised on a real coding task with a passing test suite at the end.

## Checkpoint

- [ ] You started a Pi session on your laptop, detached, reattached from your phone, typed a prompt that landed in the same conversation, and reattached again on your laptop.
- [ ] You ran scenario 4 in `docs/course/test/SCENARIOS.md` and `./run-tests.sh` ended with all 8 tests passing.
- [ ] You can name what just happened in five facts:
  1.  **The agent process is the persistent thing**, not the device. Pi never restarted.
  2.  **tmux is what makes that possible.** Without it, closing the laptop terminal would have killed Pi.
  3.  **Tailscale is what makes the phone work.** The laptop has no public IP; the phone reached it by name on a private network.
  4.  **vLLM is just an OpenAI-compatible URL.** The agent didn't care which device sent the prompts.
  5.  **The budget guard kept the cost predictable.** While Pi was idle, the GPU was still billing — but the supervise loop will kill it on schedule whether or not you remember to.
- [ ] **Takeaway:** the four design principles from the course README all show up in this capstone — _separation_ (Pi, vLLM, supervisor each doing one job), _contracts_ (HTTP API to vLLM, SSH+Tailscale between devices), _isolation_ (closing the laptop didn't kill the agent; the GPU dying wouldn't kill the conversation), _cost_ (the supervisor was running the whole time).

## Next steps

You now have the basic personal coding-agent loop working. Natural next experiments:

- **Try a different model.** Edit `VLLM_MODEL` in your profile and re-create the pod. Update `models[].id` in `~/.pi/agent/models.json` to match. The endpoint shape doesn't change, so Pi keeps working.
- **Try a different vendor.** `PROFILE=<runpod-profile> ./src/gpu.sh runpod create` works with the runpod profiles. Same architecture, different bill.
- **Use a hosted model when the GPU is down.** Pi has built-in providers for Anthropic, OpenAI, Google, and others — drop the `--provider` flag (or pick one in `/model`) and you're talking to Claude or GPT instead. Cheaper than keeping a pod up at 2am for one quick question.
- **Read the harness.** `src/gpu.sh` and `src/lib/gpu-common.sh` together are under 600 lines of bash. The whole budget-guard math is one awk script. Worth understanding.

The starting question was whether Claude-style remote control can be built on infrastructure you control. The answer is yes, if each layer keeps a clear job and talks to the next one through a simple contract.

That's all for this course and thank you for your time.

---

| [← Previous: Lesson 05 — Pi](05-pi.md) |  |
| :--- | ---: |
