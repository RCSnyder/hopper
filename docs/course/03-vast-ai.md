# Lesson 03 - Vast.ai

| [← Previous: Lesson 02 — Tailscale](02-tailscale.md) |     | **[Lesson 04 — `gpu.sh` →](04-gpu-sh.md)** |
| :--------------------------------------------------- | :-: | -----------------------------------------: |

## Why

This course only makes sense if the GPU can come and go cheaply. On Vast.ai, a verified A100 SXM4 80GB on a recent driver (CUDA 12.6+) is around $1/hr — sometimes a bit less, sometimes more depending on the day and what's available. H100 SXM5 is typically $2–3/hr. Five hours on either is still a personal-project number, not a cloud-budget number. Managed clouds like Lambda, AWS, GCP, and Azure are cleaner in some ways, but the GPU-hour price and minimums are a poor fit for this daily on/off workflow.

The course assumes a daily envelope of roughly **5 hours of GPU time** — enough for a real coding session, small enough that a forgotten pod won't blow past $10. [Lesson 04](04-gpu-sh.md) enforces that with a budget cap (`DAILY_HOURS=5`, `DAILY_BUDGET=5`) and an automatic kill switch.

Vast is a marketplace: datacenters and individuals list spare GPUs. That is why it is cheap, and also why `verified=true` matters. The cheap unverified host is not a bargain if the pod never comes up cleanly.

## What you should know about this

- **Per-second billing + on-demand provisioning.** These two together make "rent for an hour, terminate, rent again tomorrow" realistic. You will do this often, so the workflow has to be boring.
- **Offers come and go.** A specific listing on the marketplace is identified by an offer ID. Today's cheapest A100 may not exist tomorrow — that's normal, just rerun the search.
- **The 80GB VRAM floor is essential.** Many "A100 SXM4" listings are 40GB cards; a 27B model with 65K context will not fit. Vast's raw CLI `gpu_ram>=N` filter has returned false zero-result searches in practice, so use the repo's `gpu.sh vast search` wrapper. It asks Vast for a broader raw list, then filters `gpu_ram` locally.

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
# → expected: "no pod yet — run: ./src/gpu.sh create" — no auth error.

# Direct CLI path (reads VAST_API_KEY from your shell env):
vastai show instances-v1
# → expected: an empty instance table (no pods yet) — proves your API key is valid.
```

### Sizing the GPU for your model

The course's default model is Qwen3.6-27B at AWQ-INT4 quantization, served at 65K context. Rough math:

- **Weights.** 27B parameters × ~0.5 bytes/weight (4-bit) ≈ 14GB.
- **KV cache.** Scales with context length and batch. At 65K tokens this model's KV cache lands around 10–15GB before you add concurrent requests.
- **Activations + framework overhead.** A few GB more.

That's why the harness keeps an 80GB VRAM floor. A 40GB A100 fits the weights but not the context; a 24GB consumer card doesn't fit either. 80GB gives comfortable headroom for batching and longer KV growth. If you swap to a smaller model or shorter context later, you can drop the floor — but for the course's default, 80GB is the right minimum. (vLLM's [memory-tuning docs](https://docs.vllm.ai/en/latest/serving/engine_args.html) cover the `--gpu-memory-utilization` knob if you want to push closer to the edge.)

### Search the marketplace

The course rents a single verified A100 SXM4 80GB at the lowest hourly price. Three ways to do it, easiest first.

**1. Let an agent do it (preferred).** If you already have a coding agent or shell-capable helper, paste this prompt and let it search, pick, and patch:

```
Find me the cheapest verified Vast offer with an A100 SXM4,
at least 80GB VRAM, ≥100GB disk, on-demand (not interruptible).
Use `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast search`,
pick the winner, and patch its OFFER_ID into VAST_OFFER_ID in
src/profiles/qwen3.6-27b-4b-vast.env.
```

The agent will run the wrapper, parse the table, and patch the profile in one step.

**2. Run the harness yourself.** If you'd rather drive it manually:

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast search
```

`gpu.sh vast search` calls Vast under the hood, pushes the GPU-name filter to the API, and applies the VRAM filter locally (Vast's `gpu_ram>=N` server-side filter silently drops valid offers). You'll get a table with `OFFER_ID`, `$/hr`, `GPU`, `VRAM`, CUDA, and location. Pick a verified offer with 80GB VRAM and a price you're comfortable paying, then paste it into the profile (next section).

**3. Browse the marketplace directly.** If both above fail or you want to compare what the wrapper returned against the full marketplace, use [the Vast.ai console](https://cloud.vast.ai/create/) — sort by `$/hr`, filter to A100 SXM4 + 80GB VRAM + verified. Don't write a hand-rolled `vastai search offers ... gpu_ram>=80000` query; that filter is the one we already know is broken.

If the wrapper returns no offers, do not immediately lower the VRAM floor. Check the [GPU runbook](../gpu-runbook.md) first, then rerun the search later; Vast marketplace inventory moves throughout the day.

### Pin the offer into the profile

Take the `OFFER_ID` value from the search table and paste it into `src/profiles/qwen3.6-27b-4b-vast.env`:

```bash
VAST_OFFER_ID="<paste the OFFER_ID from the search table>"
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
- [GPU runbook](../gpu-runbook.md) — confirmed Vast quirks with workarounds. Worth skimming before your first failure.

## Checkpoint

- [ ] `VAST_API_KEY` is set in `src/.env` and `vastai show user` prints your account and credit balance.
- [ ] `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast search` prints at least one 80GB A100 SXM4 offer.
- [ ] `vastai show ssh-keys` includes your laptop's public key.
- [ ] `VAST_OFFER_ID` in `src/profiles/qwen3.6-27b-4b-vast.env` is set to a fresh offer `id`.
- [ ] **Takeaway:** by-the-second billing on a marketplace is the design choice that makes the ~5-hour/day shape economically possible (enforced by lesson 04's budget cap)

## Next step

**[Lesson 04 — `gpu.sh`](04-gpu-sh.md).** One command turns the offer into a running pod with vLLM and Tailscale on it.

---

| [← Previous: Lesson 02 — Tailscale](02-tailscale.md) |     | **[Lesson 04 — `gpu.sh` →](04-gpu-sh.md)** |
| :--------------------------------------------------- | :-: | -----------------------------------------: |
