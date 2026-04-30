# Glossary

Words doing real work in this course, in roughly the order you meet them. If you come back two months later and forget what something is, this is the page.

**Tailnet.** Your private virtual network on Tailscale. Every device you log into Tailscale joins your tailnet and gets a stable name (`mymac.tail4abc12.ts.net`) that other devices on the tailnet can reach, regardless of where any of them are on the public internet.

**MagicDNS.** Tailscale's name resolution. When you type `vllm-qwen27b-vast` from a tailnet device, MagicDNS turns it into the right Tailscale IP (`100.x.y.z`). The full FQDN is `<host>.<tailnet>.ts.net`.

**Auth key.** A reusable token that lets a *headless* device (like a GPU pod that can't log in through a browser) join your tailnet. Generated at `login.tailscale.com/admin/settings/keys`. Lives in `src/.env` as `TAILSCALE_AUTHKEY`.

**Vendor API key.** Authenticates the harness against a GPU vendor's API. `VAST_API_KEY` for Vast.ai, `RUNPOD_API_KEY` for RunPod. Both live in `src/.env`. `gpu.sh` reads them automatically; the standalone `vastai` CLI also honors `VAST_API_KEY` as an env var, so exporting it in your shell (e.g. `set -a; source src/.env; set +a`, or via direnv) covers both paths from one secret.

**Pod.** One rented GPU instance. In this course, a pod is created by Vast.ai (or RunPod), runs `setup-vllm.sh`, joins your tailnet, and serves vLLM. Lifetime is hours, not days. "Provision a pod" = rent a GPU. "Terminate the pod" = give it back, billing stops.

**Offer.** A specific listing on the Vast marketplace — one GPU, one host, one hourly price. Identified by `VAST_OFFER_ID`. Offers come and go; the one in your profile may not exist next week.

**Profile.** An env file at `src/profiles/<name>.env` describing one (model, vendor, GPU) combination. Loaded by `gpu.sh` when you pass `PROFILE=<name>`. Contains `VLLM_MODEL`, `VAST_OFFER_ID`, `POD_NAME`, etc. Profiles are per-run; secrets live in `src/.env` instead.

**Dispatcher.** `src/gpu.sh` — the single entry point that routes `<vendor> <command>` to a bash function named `<vendor>_<command>` defined in `src/vendors/<vendor>.sh`. No plugin registry, no framework. Adding a new vendor is dropping a file.

**Vendor module.** `src/vendors/<vendor>.sh` — a file that implements the contract functions (`create`, `terminate`, `ssh`, `status`, `logs`, ...) for one GPU provider.

**Spend log.** `~/.workflows/-/.spend-log` — append-only text file with one line per pod start and stop. Format: `<epoch> <pod_id> <rate_or_STOP>`. The supervisor reads this to compute today's spend; deleting it would erase today's tally.

**Supervise loop / supervisor.** A while-true bash loop in `src/lib/gpu-common.sh` that polls the spend log every 30 seconds, compares to `DAILY_BUDGET`, and terminates the pod (with a grace countdown) when the cap is hit. *Cost watchdog only* — does not restart vLLM, does not recover spot interruptions.

**vLLM.** An open-source GPU inference server. Serves any HuggingFace-compatible model behind an OpenAI-shaped HTTP API on port 8000. Installed and started by `setup-vllm.sh` on the pod.

**Base URL.** The HTTP root that an OpenAI client points at. For the course pod: `http://vllm-qwen27b-vast:8000/v1`. Anything that talks to OpenAI (Pi, Cline, the OpenAI Python SDK, raw `curl`) plugs into the same hole by changing this one string.

**Tool call.** When the model decides to *do* something instead of just replying — read a file, edit code, run a shell command. Encoded as a JSON object in the response: `{"name": "read_file", "arguments": {"path": "todo.py"}}`. The agent (Pi) executes it locally and feeds the result back. The "agent loop" is just tool calls happening repeatedly until the model emits a final text-only response.

**Provider (in Pi).** A registered LLM backend — Anthropic, OpenAI, Google by default; plus any custom one you add via `~/.pi/agent/models.json`. The course adds a `vllm-vast` provider that points at the GPU pod. Switch providers mid-session with `/model`.

**Agent host.** The machine running the agent process. In this course: your laptop. The agent host is *not* the GPU; the laptop talks to the GPU over Tailscale.

**Detach / attach (tmux).** Detaching (`Ctrl-b d`) leaves the tmux session running but disconnects your terminal. Attaching (`tmux attach -t <name>` or `./src/remote-session.sh attach <name>`) reconnects you. The session itself is alive in between — that's what lets your phone reattach to a session your laptop started.

**Capstone (in this course).** The lesson 08 demo: laptop ↔ phone ↔ laptop, same tmux session, same Pi conversation, same GPU pod, three reattachments.
