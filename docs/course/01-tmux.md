# Lesson 01 - tmux

| [← Back to README](README.md) |     | **[Lesson 02 — Tailscale →](02-tailscale.md)** |
| :---------------------------- | :-: | ---------------------------------------------: |

## Why

Closing your laptop's terminal or your phone's Termius should not kill the agent. The conversation needs to outlive whichever screen you used to start it. [Lesson 06](06-capstone.md)'s capstone is your phone reattaching to a session your laptop began.

A tmux session runs processes _inside the session_, on the host where tmux is running. Close the SSH connection or the terminal window and the session keeps running on that host. Later, from any device that can SSH back in, you attach and land where you left off. If the host itself reboots, the session is gone; tmux survives terminal close, not machine restart.

## How

Install came from the front page (`brew install tmux`). This is the flow to practice:

1. Start a new tmux session

```bash
tmux new -s work          # start a named session — you're now inside it

# Press Ctrl-b, then d, to detach
```

2. Check active tmux sessions and attach to existing one

```bash
tmux ls                   # list sessions
tmux attach -t work       # reattach
```

3. Terminate existing tmux session

```bash
tmux kill-session -t work       # terminate session
```

Run that end-to-end. The "aha" is detaching with `Ctrl-b d`, watching your terminal return to a normal prompt, then reattaching to the same shell — same working directory, same history, like you never left.

[Lesson 05](05-pi.md) starts the Pi agent inside one of these sessions. That's the choice that makes [Lesson 06](06-capstone.md) work.

## References

- `src/remote-session.sh`: 64 lines of plain shell. Worth reading once.
- [tmux man page](https://man.openbsd.org/tmux.1)
- [cheatsheet](https://tmuxreference.com).

### Next things you can try

- [**tmuxinator**](https://github.com/tmuxinator/tmuxinator): YAML-configured session layouts. Worth it once you're rebuilding the same window and pane setup by hand.

## Checkpoint

- [ ] Start a session, detach with `Ctrl-b d`, reattach with `tmux attach -t <name>`.
- [ ] Used `remote-session start`, `attach`, `list`, `kill` at least once each (the shortcut from the [Toolbelt](README.md#clone-the-repo-and-add-a-shortcut), or `./src/remote-session.sh ...` if you skipped the symlink).
- [ ] **Takeaway:** _"the agent runs inside tmux so the session survives the terminal — that's what lets my phone reattach to a session my laptop started."_
- [ ] **Takeaway:** _"the agent runs inside tmux so the session survives the terminal and that's what lets my phone reattach to a session my laptop started."_

## Next step

**[Lesson 02 — Tailscale](02-tailscale.md).** Put your laptop, phone, and GPU pod on the same private network so they can find each other by name.

---

| [← Back to README](README.md) |     | **[Lesson 02 — Tailscale →](02-tailscale.md)** |
| :---------------------------- | :-: | ---------------------------------------------: |
