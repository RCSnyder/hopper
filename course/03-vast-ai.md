# Lesson 03 — Vast.ai

## Why

The course's economics depend on by-the-second GPU rental on a marketplace. An A100 80GB on Vast.ai is typically under $1/hour; an H100 SXM5 is $2–3. Five hours a day on either lands under $15/day — sustainable as a personal setup. Managed clouds (Lambda, AWS, GCP) charge an order of magnitude more per GPU-hour and often have hourly-or-larger minimums; bad fit for the ~5hr/day shape.

Vast is a peer-to-peer marketplace — random datacenters and individuals listing spare GPUs. That's why it's cheap, and why filtering for `verified=true` matters; unverified hosts are unreliable.

## What you should know about this

- **Per-second billing + on-demand provisioning.** These two together are what make a "rent for an hour, terminate, rent again tomorrow" workflow economical. You'll do this every working day.
- **Offers come and go.** A specific listing on the marketplace is identified by an offer ID. Today's cheapest A100 may not exist tomorrow — that's normal, just rerun the search.
- **The `gpu_ram>=N` filter is essential.** Many "A100 SXM4" listings are 40GB cards; a 27B model with 65K context will not fit. Always filter `gpu_ram>=80000` (in MB).
- **Vast quirks are real.** The `gpu_ram` filter has historically been buggy, the `--ssh` flag provisions but doesn't *start* an instance, `vastai destroy` prompts interactively. The harness works around these; `docs/VAST_AUTOMATION_LESSONS.md` catalogs 13 confirmed quirks if you ever hit one.
- **Why Vast and not RunPod or Lambda.** RunPod is the closest competitor (the second vendor this repo supports) — comparable prices, slightly more polished CLI, more uniform reliability. Either works. Lambda Labs is a managed cloud — clean API, but minimums are typically hours-not-seconds and prices are higher. AWS/GCP/Azure are an order of magnitude more expensive per GPU-hour.

## How

**Sign up.** [vast.ai](https://vast.ai) → Google sign-in works. Add **$10–20** of credit on the billing page. The course will spend $5–$15 end to end.

**Get your API key.**

1. [vast.ai/account](https://cloud.vast.ai/account/) → **API Key** section. Copy it.
2. Open `src/.env` (created in lesson 02) and paste:

```
VAST_API_KEY=<paste your key here>
```

The harness reads this directly. The standalone `vastai` CLI also honors `VAST_API_KEY` as an env var, so as long as the variable is exported in your shell, both tools authenticate from the same secret.

**Make `vastai` see the key in your shell.** `gpu.sh` sources `src/.env` automatically, but your interactive shell doesn't. Export the variables once per shell session:

```bash
cd ~/code/hopper
set -a; source src/.env; set +a
```

`set -a` tells bash to export every variable assigned until you turn it off — exactly what `source src/.env` does. After this, `vastai` and any other tool in your shell sees `VAST_API_KEY`.

If you'd rather not retype that, [`direnv`](https://direnv.net/) auto-loads `src/.env` whenever you `cd` into the repo (mentioned again in lesson 04).

**Verify both paths.**

```bash
# Harness path (reads src/.env directly):
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast status
# → expected: "no instance running" (no pod yet) — but no auth error.

# Direct CLI path (reads VAST_API_KEY from your shell env):
vastai show user
# → expected: your account email and credit balance.
```

If `vastai show user` complains about authentication, you opened a new shell — rerun the `set -a; source src/.env; set +a` line.

**Search the marketplace.** The course rents a single A100 SXM4 80GB at the lowest hourly price (lesson 04 explains how that choice is captured in code). Reproduce the search now to confirm offers exist:

```bash
vastai search offers \
  'gpu_name=A100_SXM4 num_gpus=1 verified=true rentable=true gpu_ram>=80000' \
  --order 'dph_total' --raw | jq '.[0]'
```

You'll get a JSON blob with fields like `id` (the offer ID), `dph_total` (dollars per hour), `gpu_name`, `gpu_ram` (MB).

**Note the offer ID.** Copy the `id` field somewhere you can find again. Lesson 04 will paste it into a config file. (You can also rerun the search then — fresh offers are usually the right pick anyway.)

**Register your SSH key with Vast.** Vast pods are accessed via SSH, and Vast doesn't auto-attach existing keys to new instances — you have to register the key with your account first.

If you don't already have one:

```bash
ls ~/.ssh/id_ed25519.pub || ssh-keygen -t ed25519 -C "$(whoami)@$(hostname -s)"
```

Register the public key:

```bash
vastai create ssh-key "$(cat ~/.ssh/id_ed25519.pub)"
vastai show ssh-keys
```

You should see your key listed. From now on, `vastai create instance --ssh` will attach it to new pods.

## References

- [Vast.ai CLI docs](https://vast.ai/docs/cli/commands) — `search`, `create instance`, `destroy instance`, the full surface.
- [Vast offer search syntax](https://vast.ai/docs/cli/commands#search-offers) — every filter you can put in the query string.
- `docs/VAST_AUTOMATION_LESSONS.md` — 13 confirmed Vast quirks with workarounds. Worth skimming before your first failure.

## Checkpoint

- [ ] `VAST_API_KEY` is set in `src/.env` and `vastai show user` prints your account and credit balance.
- [ ] `vastai search offers '... gpu_ram>=80000' --order 'dph_total' --raw | jq '.[0].dph_total'` prints a number.
- [ ] `vastai show ssh-keys` includes your laptop's public key.
- [ ] You have an offer `id` noted down (or you'll rerun the search in lesson 04).
- [ ] **Understand:** you can explain why "by-the-second billing on a marketplace" is the design choice that makes the ~5hr/day shape economically possible — and why a managed cloud with hourly-or-larger minimums wouldn't.

## Next step

**Lesson 04 — `gpu.sh`.** One command turns the offer into a running pod with vLLM and Tailscale on it.
