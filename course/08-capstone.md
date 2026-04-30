# Lesson 08 — Capstone: laptop ↔ phone ↔ laptop

## Why

This is the lesson the rest of the course was building toward. You're going to start a Pi session at your laptop, walk away, pick it up on your phone, type a few prompts with your thumbs, walk back to the laptop, and continue exactly where the phone left off. Same agent, same conversation, three reattachments, one GPU you rented for the afternoon.

Every prior lesson set up one part of this; the capstone is putting them in sequence and feeling the design land.

## What you should know about this

The capstone exercises every design principle from the course README at once:

- **Separation.** Pi is the agent, vLLM is the model server, the supervisor is the budget watchdog. Three processes, each doing one thing, each survivable independently.
- **Contracts.** HTTP over Tailscale between Pi and vLLM. SSH over Tailscale between phone and laptop. tmux's attach/detach protocol between the terminal and the session. Every seam is a published interface.
- **Failure isolation.** Closing the laptop doesn't kill the agent. The phone disconnecting mid-prompt doesn't kill the agent. The model crashing doesn't kill the tmux session. Each layer fails independently.
- **Cost.** The supervisor has been running the whole time. While you were on a call or out for coffee, the GPU was billing — but the budget was always going to terminate it on schedule, with or without your attention.

Two operational facts that will save you fifteen minutes:

- **The laptop has to stay awake.** If the lid closes or the laptop sleeps, it drops off the tailnet and Termius can't reach it. Lid-open with screen-asleep is fine.
- **macOS ships with SSH disabled.** You'll enable it once below. After that, your phone can reach a shell on the laptop.

## How

### Pre-flight

Before starting the demo, confirm every piece is in place:

- [ ] `tailscale status` on the laptop shows your laptop **and** your phone.
- [ ] You have your laptop's full Tailscale hostname written down (e.g. `mymac.tail4abc12.ts.net`).
- [ ] `./src/gpu.sh vast status` shows a running pod with vLLM serving.
- [ ] `pi --provider vllm-vast --model cyankiwi/Qwen3.6-27B-AWQ-INT4 --print "hi"` from the laptop returns a reply.
- [ ] `~/.ssh/id_ed25519` exists on the laptop.

If any fail, fix it before continuing.

### Enable SSH on your laptop

System Settings → General → Sharing → **Remote Login**, ON. Verify from the laptop itself:

```bash
ssh -o StrictHostKeyChecking=accept-new $(whoami)@localhost echo ok
```

If that prints `ok`, your laptop accepts SSH. If it asks for a password, set up key auth — `ssh-copy-id $(whoami)@localhost` does it.

### Get your SSH private key onto your phone

Termius wants the private key. The cleanest path:

1. On your laptop: `pbcopy < ~/.ssh/id_ed25519` (copies the key to clipboard).
2. On your phone, in Termius: **Keychain → New Key → Paste**.
3. Optional: set a passphrase. Termius can store it in the keychain so you don't type it every connection.

If you'd rather not put your laptop's key on your phone, generate a separate key pair on the phone and add the *public* key to `~/.ssh/authorized_keys` on your laptop. Either works.

### Configure the Termius host

In Termius:

- **New Host**
- **Hostname:** your laptop's Tailscale hostname (e.g. `mymac.tail4abc12.ts.net`)
- **Username:** your macOS username (`whoami` on the laptop)
- **Key:** the one you imported above
- **Port:** 22

Tap to connect. First connection asks you to trust the host fingerprint — accept. You should land in your laptop's shell.

If the connection times out, your laptop most likely went to sleep and dropped off the tailnet. `tailscale status` from the laptop confirms.

### Act 1 — Start at your laptop

Open a fresh terminal:

```bash
cd ~/code/hopper

# Start (or attach to) a named tmux session.
./src/remote-session.sh start work ~/code/some-project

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
./src/remote-session.sh attach work
```

Pi is right there. The conversation you started on the laptop is on your phone's screen. Type a follow-up — the on-screen keyboard works, terminal mode in Termius supports `Tab` and arrow keys via the bar at the top:

```
ok now propose how to test improvement #2
```

Watch Pi work. When you're satisfied, **detach again**: in Termius, the gesture for `Ctrl-b d` is usually long-press the keyboard's `Ctrl` key, then `b`, then `d`. Termius lets you remap; check your settings.

Close Termius.

### Act 3 — Back to the laptop

```
./src/remote-session.sh attach work
```

Pi is still there. The phone's prompts are in the conversation history. Continue:

```
implement improvement #2 — write the patch
```

Same agent, same context, three devices over the lifetime of the conversation. That's the capstone.

### Wind it down

This is the back half of the ~5hr/day shape. The pod's been up since you `vast create`d it; the supervisor's been watching since then. Two equally good options:

```bash
# From inside the tmux session:
exit                              # close Pi
exit                              # close the tmux session

# From a normal shell:
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast terminate   # stop the GPU bill
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast spend       # what did today actually cost?
```

Or just let the supervisor terminate the pod when the budget hits. Either ends the same way — pod gone, billing stopped, tmux session preserved on your laptop ready for tomorrow.

## References

- `docs/setup-termius.md` — full Termius setup with key import flow, gotchas, troubleshooting.
- `course/test/SCENARIOS.md` scenario 4 — the same handoff exercised on a real coding task with a passing test suite at the end.

## Checkpoint

- [ ] You started a Pi session on your laptop, detached, reattached from your phone, typed a prompt that landed in the same conversation, and reattached again on your laptop.
- [ ] You can name what just happened in five facts:
   1. **The agent process is the persistent thing**, not the device. Pi never restarted.
   2. **tmux is what makes that possible.** Without it, closing the laptop terminal would have killed Pi.
   3. **Tailscale is what makes the phone work.** The laptop has no public IP; the phone reached it by name on a private network.
   4. **vLLM is just an OpenAI-compatible URL.** The agent didn't care which device sent the prompts.
   5. **The budget guard kept the cost predictable.** While Pi was idle, the GPU was still billing — but the supervise loop will kill it on schedule whether or not you remember to.
- [ ] **Understand:** you can name the four design principles from the course README and point to where each one shows up in this capstone — *separation* (Pi, vLLM, supervisor each doing one job), *contracts* (HTTP API to vLLM, SSH+Tailscale between devices), *isolation* (closing the laptop didn't kill the agent; the GPU dying wouldn't kill the conversation), *cost* (the supervisor was running the whole time).

If you want to prove the handoff works on real coding work — not just `pi "say hi"` — run scenario 4 in [`course/test/SCENARIOS.md`](test/SCENARIOS.md). Same laptop ↔ phone ↔ laptop loop, with a small Python TODO CLI in `course/test/sample-app/`, ending with a passing test suite.

## Next step

You now have a working personal coding agent. A few directions if you want to keep going:

- **Try a different model.** Edit `VLLM_MODEL` in your profile and re-create the pod. Update `models[].id` in `~/.pi/agent/models.json` to match. The endpoint shape doesn't change, so Pi keeps working.
- **Try a different vendor.** `PROFILE=<runpod-profile> ./src/gpu.sh runpod create` works with the runpod profiles. Same architecture, different bill.
- **Use a hosted model when the GPU is down.** Pi has built-in providers for Anthropic, OpenAI, Google, and others — drop the `--provider` flag (or pick one in `/model`) and you're talking to Claude or GPT instead. Cheaper than keeping a pod up at 2am for one quick question.
- **Read the harness.** `src/gpu.sh` and `src/lib/gpu-common.sh` together are under 600 lines of bash. The whole budget-guard math is one awk script. Worth understanding.

You built this. It's yours. It does what Claude's remote-control story does, except every layer is something you can read, change, or replace.

That's the course.
