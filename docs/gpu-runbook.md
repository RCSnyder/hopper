# GPU Runbook

Operational notes for creating, serving, debugging, and shutting down rented GPU pods. The course uses Vast.ai by default, but the same harness also supports RunPod.

## Vast.ai Search And Provisioning

Use the harness search instead of raw `vastai search offers` queries:

```bash
PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast search
```

The Vast CLI has returned false zero-result searches for `gpu_ram>=N` filters. `gpu.sh vast search` asks Vast for a broader raw list, then filters GPU name and VRAM locally. Defaults are `VAST_GPU_NAME=A100_SXM4` and `VAST_MIN_VRAM_MB=80000`.

Common Vast create failures:

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Pod stays in `loading` | Fresh host is pulling a large image | Wait up to 15 minutes before retrying. |
| `manifest unknown` or invalid image | Bad Docker image tag | Use the known-good Vast profile image. |
| SSH permission denied | Key missing from Vast account | Run `vastai show ssh-keys`; register `~/.ssh/id_ed25519.pub` if missing. |
| Instance created but never starts | Vast `create instance --ssh` does not start instances | Harness calls `vastai start instance <id>` after create. |
| Destroy hangs | Vast prompts interactively | Harness pipes confirmation for destroy. |
| SSH proxy logs remote forwarding errors | Vast platform proxy issue | Retry later or consider a direct-port refactor if it becomes frequent. |

When a create attempt fails, check the provider state before layering on local fixes:

```bash
vastai show instances --raw | jq '.[0] | {id, actual_status, status_msg, ssh_host, ssh_port}'
```

## vLLM Runtime Fixes

### Qwen3.x GDN On CUDA < 12.6

Qwen3.5/Qwen3.6 can fail on first inference when flashinfer tries to JIT Gated Delta Net kernels against CUDA 12.4:

```text
namespace "cuda::ptx" has no member "n32_t"
fence_proxy_tensormap_generic
```

Current fix:

```env
VLLM_EXTRA_ARGS="--gdn-prefill-backend triton"
```

This is slower than the flashinfer path, but works on RunPod's CUDA 12.4 image. Prefer CUDA 12.6+ images when you want to remove this workaround.

### Tailscale State On Shared Volumes

Do not let multiple pods share one Tailscale state file. Each pod should write state and logs per hostname:

```sh
TAILSCALE_STATE_FILE="${TAILSCALE_STATE_FILE:-$VOLUME_MOUNT_PATH/tailscale-${TAILSCALE_HOSTNAME}.state}"
TAILSCALE_LOG="${TAILSCALE_LOG:-$VOLUME_MOUNT_PATH/tailscaled-${TAILSCALE_HOSTNAME}.log}"
VLLM_LOG="${VLLM_LOG:-$VOLUME_MOUNT_PATH/vllm-${TAILSCALE_HOSTNAME}.log}"
```

If a pod disappears from the tailnet after sharing a volume, remove only the old shared `/workspace/tailscale.state` and rerun setup with the intended hostname.

### Disk Space

Large model caches plus vLLM installs can fill small container disks. If startup logs show `No space left on device`, verify disk usage and recreate with a larger disk or network volume.

## Spend Tracking

The spend log is vendor-agnostic and append-only. Default path is `src/.spend-log`, overrideable with `SPEND_LOG`.

Format:

```text
<epoch> <pod_id> <rate_or_STOP>
```

Do not change this format without updating `compute_spend_today` and `compute_hours_today`.

## Recovery Checklist

1. Run `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast status`.
2. Check `tailscale status` for the pod hostname.
3. Check vLLM logs with `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast logs`.
4. Check provider state with `vastai show instances --raw`.
5. If billing is active and you are done debugging, terminate first: `PROFILE=qwen3.6-27b-4b-vast ./src/gpu.sh vast terminate`.

## Historical Notes

Detailed session notes live in the archive:

- [Vast automation lessons](archive/vast-automation-lessons.md)
- [H100/A100 fixes](archive/h100-a100-fixes.md)
- [80B experiment](archive/experiment-80b.md)
- [Vast spike test scenarios](archive/vast-spike-test-scenarios.md)
