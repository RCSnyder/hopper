# Termius mobile setup

Use Termius on Android to attach to long-running tmux workspaces on the Mac over Tailscale. Lets you supervise the GPU pod, tail logs, and drop into a coding-agent session from your phone.

## Architecture

Phone → Tailscale → Mac's classic sshd (port 22) → tmux workspace → coding agent.

Tailscale SSH is **not** used here. The Mac runs the App Store (sandboxed) Tailscale GUI build, which can't run a Tailscale SSH server. Classic sshd over the tailnet provides equivalent security since port 22 is only reachable from the tailnet interface.

## Prereqs on the Mac

1. **Tailscale running.** Mac visible on tailnet at `maheshs-macbook-pro.tail4397c5.ts.net` (or your equivalent — `tailscale status` shows yours).
2. **Remote Login on.** System Settings → General → Sharing → Remote Login → enabled.
3. **Phone pubkey authorized.** Generate on phone (see below), then append the public key to `~/.ssh/authorized_keys` on the Mac.
4. **Workspace launcher symlinked.** From this repo:
   ```bash
   ln -s ~/code/hopper/src/remote-session.sh ~/.local/bin/remote-session
   ```
   Verify with `which remote-session`.

## On the phone (Android)

1. **Install Tailscale** from the Play Store. Sign in to the same tailnet as the Mac.
2. **Install Termius** from the Play Store.
3. **Generate an SSH key inside Termius.** Keychain → New Key → Ed25519 (or RSA if you prefer). Copy the public key — Termius has a "Share" button on the key.
4. **Append the pubkey to the Mac's `authorized_keys`.** Easiest path is to share the key from Termius to yourself (Gmail/Signal/whatever), open it on the Mac, and append:
   ```bash
   echo "<paste pubkey here>" >> ~/.ssh/authorized_keys
   chmod 600 ~/.ssh/authorized_keys
   ```
5. **Add the host in Termius.** New Host:
   - Address: `maheshs-macbook-pro.tail4397c5.ts.net` (your Mac's MagicDNS name)
   - Port: 22
   - Username: your Mac username
   - Key: the Ed25519 key from step 3
6. **Connect.** First connect should land you in a fresh shell on the Mac.

## Workspace flow

The `remote-session` helper manages named tmux sessions ("workspaces") so you can detach from your phone, the session keeps running on the Mac, and you can re-attach later from anywhere on the tailnet.

```bash
# Start a workspace named "hopper" with cwd ~/code/hopper
remote-session start hopper

# Inside the tmux session: launch your agent
pi                          # or claude, codex, qwen — whatever you're using

# Detach (Ctrl+b then d) — the workspace keeps running

# Later, from any device:
remote-session attach hopper

# List, kill
remote-session list
remote-session kill hopper
```

If you don't pass a path, `remote-session start <name>` defaults the cwd to `~/code/<name>`.

## Gotchas

- **Mac sleep kills sessions.** Full sleep stops tmux. Mitigation deferred — just keep the Mac plugged in and on for now, or use `caffeinate` for known long sessions.
- **Android battery optimization can drop Tailscale.** If Termius can't reach the Mac, check the Tailscale app — Android's battery optimizer sometimes kills it in the background. In Android Settings → Apps → Tailscale → Battery, set to "Unrestricted" to keep the tunnel up.
- **MagicDNS suffix is per-tailnet** — yours will differ from `tail4397c5.ts.net`. Use `tailscale status` on the Mac to find it, or use the raw `100.x.y.z` IP if you don't want to type the long name.
- **Don't use Tailscale SSH** even if Termius offers it. The sandboxed Tailscale build on the Mac can't host the SSH server, so it just won't work.
