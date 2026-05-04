# Lesson 03 — Vast.ai

## Why

This course only makes sense if the GPU can come and go cheaply. On Vast.ai, an A100 80GB is often under $1/hour, and an H100 SXM5 is usually around $2-3/hour. Five hours on either is still a personal-project number, not a cloud-budget number. Managed clouds like Lambda, AWS, GCP, and Azure are cleaner in some ways, but the GPU-hour price and minimums are a poor fit for this daily on/off workflow.

Vast is a marketplace: datacenters and individuals list spare GPUs. That is why it is cheap, and also why `verified=true` matters. The cheap unverified host is not a bargain if the pod never comes up cleanly.

## What you should know about this

- **Per-second billing + on-demand provisioning.** These two together make "rent for an hour, terminate, rent again tomorrow" realistic. You will do this often, so the workflow has to be boring.
- **Offers come and go.** A specific listing on the marketplace is identified by an offer ID. Today's cheapest A100 may not exist tomorrow — that's normal, just rerun the search.
- **The `gpu_ram>=N` filter is essential.** Many "A100 SXM4" listings are 40GB cards; a 27B model with 65K context will not fit. Always filter `gpu_ram>=80000` (in MB).

## How

### Sign up

- [vast.ai](https://vast.ai) → Google sign-in works
- Add **$5** of credit on the billing page

### Get your API key

1. [vast.ai/account](https://cloud.vast.ai/account/) → **API Key** section. Copy it.
2. Open `src/.env` (created in [lesson 02](02-tailscale.md)) and paste:

```
VAST_API_KEY=<paste your key here>
```

The harness reads this directly. The standalone `vastai` CLI also honors `VAST_API_KEY` as an env var, so as long as the variable is exported in your shell, both tools authenticate from the same secret.

### Make `vastai` see the key in your shell

`gpu.sh` sources `src/.env` automatically, but your interactive shell doesn't. Export the variables once per shell session:

```bash
cd ~/code/hopper
set -a; source src/.env; set +a
```

`set -a` tells bash to export every variable assigned until you turn it off — exactly what `source src/.env` does. After this, `vastai` and any other tool in your shell sees `VAST_API_KEY`.

If you'd rather not retype that, [`direnv`](https://direnv.net/) auto-loads `src/.env` whenever you `cd` into the repo (mentioned again in [lesson 04](04-gpu-sh.md)).

### Verify both paths

```bash
# Harness path (reads src/.env directly):
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast status
# → expected: "no instance running" (no pod yet) — but no auth error.

# Direct CLI path (reads VAST_API_KEY from your shell env):
vastai show user
# → expected: your account email and credit balance.
```

If `vastai show user` complains about authentication, you opened a new shell — rerun the `set -a; source src/.env; set +a` line.

### Sizing the GPU for your model

The course's default model is Qwen3.6-27B at AWQ-INT4 quantization, served at 65K context. Rough math:

- **Weights.** 27B parameters × ~0.5 bytes/weight (4-bit) ≈ 14GB.
- **KV cache.** Scales with context length and batch. At 65K tokens this model's KV cache lands around 10–15GB before you add concurrent requests.
- **Activations + framework overhead.** A few GB more.

That's why the search filter is `gpu_ram>=80000` (MB). A 40GB A100 fits the weights but not the context; a 24GB consumer card doesn't fit either. 80GB gives comfortable headroom for batching and longer KV growth. If you swap to a smaller model or shorter context later, you can drop the floor — but for the course's default, 80GB is the right minimum. (vLLM's [memory-tuning docs](https://docs.vllm.ai/en/latest/serving/engine_args.html) cover the `--gpu-memory-utilization` knob if you want to push closer to the edge.)

### Search the marketplace (agent-first)

The course rents a single A100 SXM4 80GB at the lowest hourly price. If you have access to a coding agent or an automated helper with shell access, prefer that first — it can run the search and patch the profile for you automatically. Drop this prompt into your agent (Claude Code, Codex, etc.):

```
Find me the cheapest verified Vast offer with an A100 SXM4,
at least 80GB VRAM, ≥100GB disk, on-demand (not interruptible).
Use `vastai search offers` with the right filters, pick the winner,
and patch its `id` into VAST_OFFER_ID in
src/profiles/qwen3.6-27b-4b-vast.env.
```

If you would rather do it by hand, use the CLI search directly:

```bash
vastai search offers \
  'gpu_name=A100_SXM4 num_gpus=1 verified=true rentable=true gpu_ram>=80000' \
  --order 'dph_total' --raw | jq '.[0]'
```

You'll get a JSON blob with fields like `id` (the offer ID), `dph_total` (dollars per hour), `gpu_name`, `gpu_ram` (MB).

### Pin the offer into the profile

Take the `id` field and paste it into `src/profiles/qwen3.6-27b-4b-vast.env`:

```bash
VAST_OFFER_ID="<paste the id from the JSON above>"
```

That file is the input to `gpu.sh` in [lesson 04](04-gpu-sh.md). By pinning the offer now, [lesson 04](04-gpu-sh.md) is one command (`gpu.sh vast create`) instead of two steps.

### Register your SSH key with Vast

Vast pods are accessed via SSH, and Vast doesn't auto-attach existing keys to new instances — you have to register the key with your account first.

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
- [ ] `VAST_OFFER_ID` in `src/profiles/qwen3.6-27b-4b-vast.env` is set to a fresh offer `id`.
- [ ] **Takeaway:** by-the-second billing on a marketplace is the design choice that makes the ~5-hour/day shape economically possible; a managed cloud with hourly-or-larger minimums wouldn't.

## Next step

**[Lesson 04 — `gpu.sh`](04-gpu-sh.md).** One command turns the offer into a running pod with vLLM and Tailscale on it.
