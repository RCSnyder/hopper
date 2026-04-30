# Lesson 02 — Tailscale

## Why

Three machines need to talk to each other in this course: your laptop, your phone, and the GPU pod you'll rent. None of them should be exposed to the public internet. Tailscale gives every device on your private network a stable name (`mymac.tail4abc12.ts.net`) that other devices on the network can reach, regardless of where any of them are. No port forwarding, no dynamic-DNS, no public IPs.

## What you should know about this

A few terms doing real work here:

- **Tailnet.** Your private virtual network. Every device you sign into Tailscale joins it.
- **MagicDNS.** Tailscale's name resolver. Type `vllm-qwen27b-vast` from any tailnet device and it resolves to the right Tailscale IP.
- **Auth key.** A token that lets a *headless* device — a GPU pod that can't open a browser — join the tailnet without a login flow. Reusable, ephemeral, generated in the Tailscale admin console.

The alternative to Tailscale is plain SSH with port forwards on each pod. People do it; it's miserable. You'd manage public IPs, firewall rules, an SSH key per pod, and a separate tunnel for vLLM's port 8000. Tailscale collapses all of that into "stable hostname on a private network." Cost is one app install per device.

## How

**Sign up.** Go to [tailscale.com](https://tailscale.com), sign in with Google/GitHub/Microsoft. The free Personal plan covers 100 devices.

**Bring up the laptop client** (`brew install --cask tailscale` came from the toolbelt):

```bash
open -a Tailscale
```

Click the menu-bar icon → "Log in" → finish the browser flow. Verify:

```bash
tailscale status
```

You should see exactly one device (your laptop) with a `100.x.y.z` IP and your tailnet suffix.

**Find your laptop's full hostname.** Plain `tailscale status` truncates the name; pull it from JSON:

```bash
tailscale status --json | jq -r '.Self.DNSName' | sed 's/\.$//'
```

You'll get something like `mymac.tail4abc12.ts.net`. Lesson 08 needs this for the Termius config — write it down.

**Install Tailscale on your phone.** App Store / Play Store, sign in with the same account. Now `tailscale status` on the laptop shows two devices.

**Generate an auth key for the GPU pod.** The pod can't log in through a browser, so it needs a pre-issued token:

1. Go to [login.tailscale.com/admin/settings/keys](https://login.tailscale.com/admin/settings/keys).
2. Click **Generate auth key**.
3. Settings: **Reusable** ON (you'll create new pods every day), **Ephemeral** ON (old pods auto-disappear from your tailnet when destroyed), **Pre-approved** ON. Tags optional. Expiration 90 days.
4. Click **Generate** and copy the key (starts with `tskey-auth-`).

**Save the key in `src/.env`.** This is also where lesson 03's Vast API key and lesson 06's budget caps will live, so create the file now from the template:

```bash
cd ~/code/hopper
cp src/.env.example src/.env
```

Open `src/.env` in your editor and paste your auth key:

```
TAILSCALE_AUTHKEY=tskey-auth-xxxxxxxxxxxxx
```

`src/.env` is gitignored. `gpu.sh` loads it automatically before every command, so this gets set once and forgotten. The other blanks (`VAST_API_KEY`, `DAILY_BUDGET`, `DAILY_HOURS`) get filled in over the next few lessons; leave them at their defaults for now.

Don't put `PROFILE` in `src/.env`. Profiles are per-invocation — lesson 04 explains why.

## References

- [Tailscale: how it works](https://tailscale.com/blog/how-tailscale-works) — the WireGuard mesh model in 2,000 words.
- [`tailscale status --json` schema](https://tailscale.com/kb/1080/cli) — the full set of fields you can pull from `jq`.
- [Auth keys reference](https://tailscale.com/kb/1085/auth-keys) — tags, ACLs, and the difference between reusable and ephemeral.

## Checkpoint

- [ ] `tailscale status` on your laptop shows your laptop **and** your phone.
- [ ] You have your laptop's full Tailscale hostname written down (e.g. `mymac.tail4abc12.ts.net`).
- [ ] An auth key is generated and saved in `src/.env` (not committed).
- [ ] **Understand:** you can explain in one sentence why Tailscale is in the slot table — *"it gives every device a stable name on a private network, so the GPU pod, my laptop, and my phone can talk to each other without any public ports."*

## Next step

**Lesson 03 — Vast.ai.** Sign up, add credit, and prove the CLI can see GPU offers.
