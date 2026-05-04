# Issue Log

## 2026-05-04 — Course documentation correctness pass

**Context:** Course editorial review found four learner-facing correctness risks in the setup path.

**Root cause:** The course still exposed a raw Vast CLI search pattern that conflicts with known CLI behavior, repeated stale spend-log location context, assumed successful pod provisioning, and had ambiguous tmux teardown wording.

**Fix:** Updated lesson 03 to prefer `gpu.sh vast search`, lesson 04 to include provisioning troubleshooting, lesson 06 to distinguish detaching from closing tmux, and project context to document the actual `src/.spend-log` default.

**Notes:** No runtime behavior changed.
