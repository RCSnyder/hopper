# Lesson 01 — tmux

## Why

The whole course depends on one trick: closing your laptop's terminal — or your phone's Termius — should not kill the agent. The conversation has to outlive the device you started it on, because lesson 08's capstone is your phone reattaching to a session your laptop began. tmux is what makes that possible.

## What you should know about this

A regular terminal: you type, processes run, you close the window, processes die.

A tmux session: you start a session, processes run *inside the session*, you close your terminal — the session keeps running. Later, from any terminal on any device that can SSH in, you "attach" to the session and you're back inside it, exactly where you left off. That's the whole idea.

Two more facts worth carrying forward:

- **The "tmux prefix" is `Ctrl-b`.** tmux listens for `Ctrl-b` followed by a command key. `Ctrl-b d` detaches; `Ctrl-b [` enters scroll mode; `Ctrl-b "` splits the pane. Most people remap the prefix to `Ctrl-a` in `~/.tmux.conf`; either is fine.
- **Why tmux and not something simpler.** `nohup` and `disown` keep a process alive past terminal close, but you can't reconnect to talk to it. `screen` does what tmux does and predates it; works fine, less common in modern guides. Just leaving the terminal open isn't a real option — macOS sleeps, terminals crash, laptops close. The agent has to outlive the device.

## How

Install came from the toolbelt on the front page (`brew install tmux`). The five commands you actually need:

```bash
# Start a new named session and attach.
tmux new -s work

# Inside tmux, run anything long-lived to feel the difference:
watch -n 1 date

# Detach (the session keeps running):
# Press Ctrl-b, then d.

# Back at your normal shell. List sessions:
tmux ls

# Reattach:
tmux attach -t work

# Done with it:
tmux kill-session -t work
```

Run that sequence end-to-end before continuing. The "aha" is detaching with `Ctrl-b d`, watching your terminal go back to a normal prompt, then `tmux attach -t work` bringing you back to the still-running `watch`.

The repo ships a thin wrapper at `src/remote-session.sh` that names sessions consistently and shrinks the command surface to four verbs (`start`, `attach`, `list`, `kill`):

```bash
cd ~/code/hopper

./src/remote-session.sh start hopper ~/code/hopper   # create
./src/remote-session.sh list                          # what's running
./src/remote-session.sh attach hopper                 # reconnect
./src/remote-session.sh kill hopper                   # done
```

Lesson 07 starts the Pi agent inside one of these sessions, not in a raw terminal. That's the choice that makes lesson 08 work.

## References

- `src/remote-session.sh` — 64 lines of plain shell, no magic. Worth reading once.
- [tmux man page](https://man.openbsd.org/tmux.1) — exhaustive but well-organized when you want a feature you don't have yet.
- [tmux quick reference (cheatsheet)](https://tmuxcheatsheet.com/) — handier than the man page for the first week.

## Checkpoint

- [ ] You can start a tmux session, run a command, detach with `Ctrl-b d`, and reattach with `tmux attach -t <name>`.
- [ ] You've used `./src/remote-session.sh start`, `attach`, `list`, `kill` at least once each.
- [ ] **Understand:** you can explain in one sentence why tmux is foundational — *"the agent runs inside tmux so the session survives independently of the terminal — that's what lets my phone reattach to the same session my laptop started."*

## Next step

**Lesson 02 — Tailscale.** Putting your laptop, phone, and (eventually) GPU pod on the same private network so they can find each other by name.
