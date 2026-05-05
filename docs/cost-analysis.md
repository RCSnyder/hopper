# Cost analysis: $100/month with Qwen3.6-27B

A worked example of staying under $100/month for personal coding-agent inference using Qwen3.6-27B-AWQ-INT4 on rented GPUs. Numbers below reflect Vast.ai marketplace prices observed in **April 2026**. Re-do the math when you're reading this; Vast prices drift weekly.

## The bottom line

**~5 hours/day of active GPU time on Vast.ai A100 SXM4 80GB at ~$0.60/hr = $90/month.**

That's the budget. Everything below is how to hit it.

## Assumptions

| Variable     | Value                | Source                                                           |
| ------------ | -------------------- | ---------------------------------------------------------------- |
| Model        | Qwen3.6-27B-AWQ-INT4 | Best 27B coding model as of April 2026 (vendor 77.2% SWE-bench)  |
| GPU          | A100 SXM4 80GB       | Cheapest GPU that fits the model + 65k context without thrashing |
| Vendor       | Vast.ai              | Marketplace pricing beats RunPod by ~30% for A100 SXM4           |
| Price        | $0.55–0.70/hr        | Vast offers vary; verified in scripts spike sessions             |
| Active hours | 5/day                | Personal coding sessions, not 24/7 inference                     |
| Days/month   | 30                   | Round number                                                     |

**Total**: 5 × 30 × $0.60 = **$90/month**, leaving ~$10/month buffer for spikes (longer sessions, occasional H100 use, accidental over-runs).

## Why these choices

### Why 27B (not 7B, not 70B)

- **7B** is too weak for non-trivial coding. Tool calls work, but the model can't hold multi-file context coherently.
- **70B** is 2-3x more expensive (needs 2x A100 or H100), and the quality jump is incremental for coding tasks. Diminishing returns.
- **27B AWQ-INT4** fits in a single A100 80GB with room for 65k context, runs at 80+ tok/s, and the AWQ quant has minimal quality loss (vendor 77.2% SWE-bench, indistinguishable from FP16 in side-by-side coding tests).

### Why A100 SXM4 80GB (not A40, not H100)

- **A40 48GB** is cheaper (~$0.40/hr) but the 27B model + 65k context just barely fits, and prefill is slower. Workable for short sessions, painful for long ones.
- **H100 80GB** is faster (~150 tok/s) but $1.50–3.00/hr. Worth it for batch jobs or when you're paying by the request, not by the hour.
- **A100 SXM4 80GB** hits the right tradeoff: 8× A40's cost for ~2× the speed isn't worth it, but A100's 1.5× cost for 1.3× speed _plus_ the 80GB headroom means long context stops being a concern.

### Why Vast.ai (not RunPod)

- **RunPod** is reliable and predictable at ~$0.69/hr for equivalent A100. Better for production-style use.
- **Vast.ai** is a marketplace: same hardware can be 30% cheaper, but the platform has rough edges (see `gpu-runbook.md` for the current runbook and archived bug catalog). For personal use where you can absorb the occasional "host got reclaimed" moment, the 30% stacks up fast.

If you spend less than 3 hours/day, RunPod's reliability is probably worth the 30% premium. Above that, Vast wins on cost even with the friction.

## How to stay under budget

The supervisor enforces this automatically. Set the caps in `src/.env` (or inline on the `create` line) and the supervisor that `gpu.sh vast create` auto-launches in the `guard` tmux session will terminate the pod when either cap fires:

```bash
DAILY_BUDGET=3 DAILY_HOURS=5 ./src/gpu.sh vast create
```

- `DAILY_BUDGET=3` caps spend at $3/day = $90/month.
- `DAILY_HOURS=5` is a belt-and-suspenders cap. Even if Vast's price goes up, you won't run more than 5 hours.
- `SUPERVISOR_GRACE_SECS=60` (default) gives you a one-minute warning before terminate.

Both caps are checked every `SUPERVISOR_POLL_SECS` (default 30s). The first cap to trip wins.

## What can blow the budget

- **Forgetting to terminate.** A pod left running overnight at $0.60/hr = $14.40 → 16% of monthly budget gone in one mistake. The supervisor prevents this _if_ you remember to start it. Run it in a tmux pane any time you create a pod.
- **H100 spikes.** If you switch to H100 for benchmarks ($1.50+/hr), 5 hours/day is suddenly $225/month. Either reduce hours or switch back to A100 after the benchmark.
- **Spot interruption + recreate.** When a Vast spot host gets reclaimed, the recreate cycle does a fresh image pull (~15 minutes of paid time before the model loads). At $0.60/hr that's $0.15 per interruption — negligible unless it happens five times a day.
- **Multiple pods at once.** The spend log tracks all pods concurrently. Two pods running 5 hours each = 10 hours of spend, not 5. Easy to forget when you're testing on RunPod and Vast simultaneously.
- **Storage costs.** If you use a network volume (`vastai create network-volume`) it bills 24/7 even when no instance is attached. ~$0.10–0.30/day depending on size — adds $3–9/month.

## Scaling the math

If $100/month is your hard limit:

| Active hrs/day | Max $/hr | Reasonable GPU                                                 |
| -------------- | -------- | -------------------------------------------------------------- |
| 3              | $1.10    | H100 80GB on Vast (occasional) or A100 on RunPod               |
| 5              | $0.66    | A100 SXM4 80GB on Vast (the worked example above)              |
| 8              | $0.42    | A40 48GB on Vast (smaller context, slower prefill)             |
| 12             | $0.28    | Hard to hit at this quality tier — consider 7B model on T4/RTX |

If you can absorb a higher budget (say $200/month), the easiest upgrade is going to H100 for the same 5 hours/day — speed nearly doubles, total cost lands around $150–180/month.

## Re-doing this analysis

Vast prices drift. To re-derive these numbers:

```bash
# Find current A100 SXM4 80GB offers
VAST_GPU_NAME=A100_SXM4 VAST_MIN_VRAM_MB=80000 ./src/gpu.sh vast search

# Sort the output by dph_total — that's your $/hr.
# Take the median, not the cheapest (cheapest is often a bait offer or unverified host).
```

Then plug the median into `5 hours × 30 days × <price>` and adjust your `DAILY_BUDGET`.

## When this stops being worth it

If you're using the agent enough that 5 hours/day isn't enough, and going to 8+ hours/day pushes you toward A40 (slower) or higher monthly cost, it's worth comparing against API rates:

- **Anthropic Claude Sonnet 4.x**: ~$3/M input, ~$15/M output. 5 hours of coding-agent use ≈ 2-5M output tokens/day = $30-75/day = $900-2250/month. So self-hosted wins by 10-25× at this usage tier.
- **OpenAI GPT-4o**: similar order of magnitude.
- **Together AI / Fireworks (hosted Qwen3.6-27B)**: ~$0.20/M output. 5M tokens/day = $30/month. _Cheaper than self-hosted_ if your usage fits API-style request/response patterns.

The break-even is roughly: if you're doing high-throughput, latency-tolerant work (batch jobs, async agents), hosted APIs win. If you're doing interactive coding where startup latency and tail latency matter, self-hosted with a long-running pod wins.
