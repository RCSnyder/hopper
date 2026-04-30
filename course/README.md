# Build Your Own Personal Coding Agent

A course for people who already use coding agents and want to run one they own — on a GPU they rent by the hour, reachable from their laptop and their phone, with a kill switch that keeps it inexpensive.

## What you'll have at the end

A coding agent session you can start at your desk, walk away from, pick up on your phone when you're away from the keyboard, and walk back to without losing context. The model runs on a GPU you rented for a few dollars. The agent process lives in a `tmux` session on your laptop. Your phone is a second window into that same session.

Roughly the shape of Claude's remote-control story — start on one device, continue on another — except the model, the GPU, the network, and the agent are all yours.

## What you're building

```
  ┌─────────────────────── your laptop ─────────────────────────┐
  │                                                             │
  │   you ──prompts──▶  ┌── tmux session ──┐                    │
  │                     │                  │                    │
  │   you ◀─output──    │  Pi (the agent)  │ ──HTTP──┐          │
  │                     │                  │ ◀──JSON─┤          │
  │                     │  (reads + edits  │         │          │
  │                     │   files in your  │         │          │
  │                     │   code repo)     │         │          │
  │                     └──────────────────┘         │          │
  │                            ▲                     │          │
  │                            │ SSH attach          │          │
  └────────────────────────────┼─────────────────────┼──────────┘
                               │                     │
                          Tailscale                Tailscale
                               │                     │
                               │                     ▼
                ┌─── your phone ───┐    ┌── GPU pod (Vast.ai) ──┐
                │                  │    │                       │
                │  Termius (SSH    │    │  vLLM serving the     │
                │  client) ──▶ tmux│    │  Qwen3.6-27B model    │
                │                  │    │  on an A100/H100      │
                └──────────────────┘    └───────────────────────┘
```

**Three machines, two paths.**

The first path is _prompts going down, tokens coming back_ — that's the agent loop. You type a prompt to Pi (running inside tmux on your laptop). Pi sends an OpenAI-compatible HTTP request to vLLM on the GPU pod. vLLM runs the model, decides on a tool call (read this file, edit that line, run this command), and streams tokens back. Pi executes the tool call locally — reading or editing files in _your_ repo on _your_ laptop — and continues the loop.

The second path is _the device handoff_, your phone reattaching to the same tmux session over Tailscale. The phone never talks to the GPU directly; it talks to your laptop, which is already talking to the GPU. The phone is just a second window into the same Pi process.

That's the whole architecture. Three components, two flows: agent ↔ model, and laptop ↔ phone.

## The slot table

Every box in the diagram is a _slot_. The course fills each slot with one specific tool, but the seams between them are real.

| Slot          | Default     | Why                                                    |
| ------------- | ----------- | ------------------------------------------------------ |
| Network       | Tailscale   | Easiest mesh VPN — no port forwarding, no public IPs   |
| Agent host    | Your laptop | Mac you're already coding on                           |
| GPU vendor    | Vast.ai     | Cheapest verified H100 / A100 supply                   |
| Model server  | vLLM        | Fastest OpenAI-compatible OSS server                   |
| Coding agent  | Pi          | CLI-native, runs inside tmux                           |
| Mobile client | Termius     | SSH client that handles keys gracefully on iOS/Android |

Different choices are possible: WireGuard for network, RunPod for GPU, Ollama for model server, aider for agent. The code in this repo only implements the defaults shown above. Treat the slots as a way to _understand_ the system, not as a menu to mix and match while learning.

## Design principles

The slot table is what the system _is_. These four principles are _why it looks that way_. Every lesson is, underneath, an instance of one of them.

**Separation of concerns.** Each component does exactly one thing. Pi is an agent — it doesn't run models, it asks something else to. vLLM is a model server — it doesn't manage GPUs, it just serves. The supervisor is a budget watchdog — it doesn't restart vLLM, it doesn't recover spot interruptions, it just watches a number. Decomposition this aggressive sounds dogmatic, but it's why each piece is small enough to read in one sitting.

**Open contracts at every seam.** The agent talks to the model over the OpenAI HTTP API — a published spec, not a private protocol. The dispatcher talks to vendors via name-based bash function calls — `vast_create`, `runpod_create` — a contract any new vendor can satisfy. The pod joins your tailnet via a standard Tailscale auth key. No glue code anywhere. Every seam is something a different implementation could plug into without changing its neighbors.

**Failure isolation.** Closing your laptop doesn't lose the agent (tmux). Losing the GPU doesn't lose the session (Pi keeps your conversation). The model crashing doesn't terminate your pod. The supervisor terminating your pod doesn't lose your tmux session. Each layer fails independently of the others, so recovery is always local.

**Cost as a first-class concern.** The budget guard isn't a feature; it's the thesis. The whole reason this architecture works at $15/day is that the GPU is up only when you're using it, and termination is automatic, not manual. Notice how every other choice serves this — by-the-second billing (Vast), one-command provisioning (`gpu.sh`), tmux keeping the session alive across pod death (so you can re-create cheaply). Cost shapes the whole design.

If you want a one-line check on any decision in this course, ask: _which of the four does this serve?_ The answers are usually obvious — and when they're not, that's where the interesting design discussion happens.

## The shape of the day

This setup is built around **roughly 5 hours of GPU time per day**. Long enough for a real day of agent-assisted work. Cheap enough — typically under $15/day on an H100 — to be sustainable as a personal setup. The budget guard in lesson 06 enforces this: when you stop working, the GPU stops billing.

The laptop and phone parts are free. Tailscale is free for personal use. The cost is entirely the GPU pod, billed by the second. When the GPU is down, your `tmux` session and Pi are still alive on your laptop — they just can't generate completions until you bring a pod back up. That's the rhythm: spin up in the morning, work, let the budget guard kill it in the evening.

## Prerequisites

- **A Mac.** This course is written for macOS. Every install command assumes Homebrew. The same architecture applies on Linux or Windows — Tailscale, Vast.ai, vLLM, tmux, and Pi all run elsewhere — but you'll need to translate the install steps yourself. That translation is out of scope.
- **Comfortable in a shell.** You've used `cd`, `ls`, `ssh`, edited a file in a terminal editor.
- **You've used a coding agent before.** Cline, Cursor, Claude Code, aider — doesn't matter which. The course assumes you know what an agent feels like; it just teaches you to run one you own.
- **A credit card with ~$20 on it.** That'll cover Vast.ai for the course with room to spare.

## Toolbelt

Install everything before lesson 01. Each command should print a version when you're done.

```bash
# Homebrew (skip if you have it).
which brew || /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Shell tools.
brew install tmux jq git

# Tailscale — the network.
brew install --cask tailscale

# Vast.ai CLI.
brew install vast

# Pi — the coding agent.
brew install pi-coding-agent
```

Verify:

```bash
tmux -V && jq --version && git --version && tailscale version && vastai --version && pi --version
```

If any of those fail, fix it before starting the course.

## Lessons

1. **[tmux](01-tmux.md).** Sessions that outlive the terminal you started them in. _This is what makes the device handoff possible._
2. **[Tailscale](02-tailscale.md).** A private network connecting your laptop, your phone, and your GPU pod. _No public ports anywhere._
3. **[Vast.ai](03-vast-ai.md).** Account, credit, CLI, API key. _H100s by the hour instead of by the year._
4. **[`gpu.sh`](04-gpu-sh.md).** One command to provision a pod from a profile. _You'll do this dozens of times; it has to be boring._
5. **[vLLM](05-vllm.md).** An OpenAI-compatible endpoint over Tailscale. _Your agent's brain, reachable by any client that speaks the OpenAI API._
6. **[Budget guard](06-budget-guard.md).** The supervise loop, `compute_spend_today`, the ~5hr/day cap. _When you stop working, the GPU stops billing._
7. **[Pi](07-pi.md).** Register your vLLM pod with Pi via `~/.pi/agent/models.json`, run it inside tmux. _CLI-native, which is what makes the handoff work._
8. **[Capstone: laptop ↔ phone ↔ laptop](08-capstone.md).** The handoff demo.

## The capstone

You're at your laptop. You open a terminal, start a tmux session, run Pi. You ask it to refactor a function in some repo. It starts working, talking to vLLM on your Vast pod over Tailscale.

You step away from the desk — coffee, a walk, a meeting in another room. Your laptop stays open and on.

You pull out your phone. Termius is already configured for your laptop's Tailscale hostname. You connect, `tmux attach`, and Pi is sitting there, the conversation still on screen. You type the next prompt with your thumbs. It works.

You come back, sit down, the laptop's terminal still shows the same session. Same agent, same context, two devices, one GPU you rented for the afternoon.

That's the course.

## Self-test

Once you've finished the lessons, [`test/`](test/) has a small Python TODO CLI with a known bug and missing feature. Hand it to your Pi agent and confirm your end-to-end setup actually does real work — including a phone-handoff scenario for the capstone.

## Reference

- **[Glossary](GLOSSARY.md)** — every term doing real work in this course (tailnet, pod, profile, dispatcher, supervisor, base URL, tool call, ...) defined in one place. Useful when you come back to this in two months and forget what "the spend log" means.
