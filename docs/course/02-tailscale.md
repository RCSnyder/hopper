# Lesson 02 - Tailscale

| [← Previous: Lesson 01 — tmux](01-tmux.md) |  | **[Lesson 03 — Vast.ai →](03-vast-ai.md)** |
| :--- | :---: | ---: |

## Why

Three machines need to talk to each other in this course: your laptop, your phone, and the GPU pod you'll rent. None of them should be exposed to the public internet. Tailscale gives every device on your private network a stable name (`mymac.tail4abc12.ts.net`) that other devices on the network can reach, regardless of where any of them are. No port forwarding, no dynamic-DNS, no public IPs.

## What you should know about this

A few terms doing real work here:

- **Tailnet.** Your private virtual network. Every device you sign into Tailscale joins it.
- **MagicDNS.** Tailscale's name resolver. Type `vllm-qwen27b-vast` from any tailnet device and it resolves to the right Tailscale IP.
- **Auth key.** A token that lets a _headless_ device — a GPU pod that can't open a browser — join the tailnet without a login flow. Reusable, ephemeral, generated in the Tailscale admin console.

The alternative to Tailscale is plain SSH with port forwards on each pod. You'd manage public IPs, firewall rules, an SSH key per pod, and a separate tunnel for vLLM's port 8000. Tailscale collapses all of that into "stable hostname on a private network." Cost is one app install per device.

## How

**Sign up.** Go to [tailscale.com](https://tailscale.com), sign in with Google/GitHub/Microsoft. The free Personal plan covers 100 devices.

**Bring up the laptop client** (`brew install --cask tailscale` came from the toolbelt):

```bash
brew install --cask tailscale # Standalone Tailscale app
open -a Tailscale
```

Click the menu-bar icon → "Log in" → finish the browser flow.

**Enable the CLI from the app.** The Standalone macOS client ships its own `tailscale` CLI — no separate brew install. Requires macOS Ventura 13.0+.

1. In the Tailscale menu-bar app, open **Settings**.
2. Find the **CLI integration** section, click **Show me how**.
3. Click **Install Now** and enter your macOS admin password.

This puts a `tailscale` launcher at `/usr/local/bin/tailscale` so you can run it from Terminal without the full app-bundle path. Verify:

```bash
tailscale status
```

You should see exactly one device (your laptop) with a `100.x.y.z` IP and your tailnet suffix.

**Find your laptop's full hostname.** Plain `tailscale status` truncates the name; pull it from JSON:

```bash
tailscale status --json | jq -r '.Self.DNSName' | sed 's/\.$//'
```

You'll get something like `mymac.tail4abc12.ts.net`. [Lesson 05](05-pi.md) needs this for the Termius config — write it down.

**Install Tailscale on your phone.** App Store / Play Store, sign in with the same account. Now `tailscale status` on the laptop shows two devices.

**Generate an auth key for the GPU pod.** The pod can't log in through a browser, so it needs a pre-issued token:

1. Go to [login.tailscale.com/admin/settings/keys](https://login.tailscale.com/admin/settings/keys).
2. Click **Generate auth key**.
3. Settings: **Reusable** ON (you'll create new pods every day), **Ephemeral** ON (old pods auto-disappear from your tailnet when destroyed), **Pre-approved** ON. Tags optional. Expiration 90 days.
4. Click **Generate** and copy the key (starts with `tskey-auth-`).

**Save the key in `src/.env`.** This is also where [lesson 03](03-vast-ai.md)'s Vast API key and [lesson 04](04-gpu-sh.md)'s budget caps will live, so create the file now from the template:

```bash
cd ~/code/hopper
cp src/.env.example src/.env
```

Open `src/.env` in your editor and paste your auth key:

```
TAILSCALE_AUTHKEY=tskey-auth-xxxxxxxxxxxxx
```

`src/.env` is gitignored. `gpu.sh` loads it automatically before every command.

## References

- [Tailscale: how it works](https://tailscale.com/blog/how-tailscale-works) — the WireGuard mesh model in 2,000 words.
- [`tailscale status --json` schema](https://tailscale.com/kb/1080/cli) — the full set of fields you can pull from `jq`.
- [Auth keys reference](https://tailscale.com/kb/1085/auth-keys) — tags, ACLs, and the difference between reusable and ephemeral.

## Checkpoint

- [ ] `tailscale status` on your laptop shows your laptop **and** your phone.
- [ ] You have your laptop's full Tailscale hostname written down (e.g. `mymac.tail4abc12.ts.net`).
- [ ] An auth key is generated and saved in `src/.env` (not committed). Verify with `grep TAILSCALE_AUTHKEY src/.env` — the line should be present and non-empty.
- [ ] **Takeaway:** _"Tailscale gives every device a stable name on a private network, so the GPU pod, my laptop, and my phone can talk to each other without any public ports."_

## Next step

**[Lesson 03 — Vast.ai](03-vast-ai.md).** Sign up, add credit, and prove the CLI can see GPU offers.

---

| [← Previous: Lesson 01 — tmux](01-tmux.md) |  | **[Lesson 03 — Vast.ai →](03-vast-ai.md)** |
| :--- | :---: | ---: |
