# Self-test scenarios

A small Python TODO CLI lives in [`sample-app/`](sample-app/). It has one bug and one missing feature. The test suite in `sample-app/test_todo.py` describes how the app *should* behave once both are addressed; on a fresh checkout, `./run-tests.sh` exits non-zero. After your Pi agent has done its work, it exits 0.

That's the test: hand each scenario below to your Pi agent in turn, then run `./run-tests.sh`. If the script exits 0 at the end, your end-to-end setup works.

These scenarios assume you've finished lessons 01–07 and your Pi agent is configured to talk to your vLLM pod. If `pi --provider vllm-vast --model cyankiwi/Qwen3.6-27B-AWQ-INT4 --print "say hi"` doesn't work yet, fix that first.

The four scenarios are deliberately *capability-first*: no role-playing prompts, no scaffolding — just tasks a fully-capable coding model should handle on its own. See [What a fully-capable model looks like](#what-a-fully-capable-model-looks-like) at the bottom.

## Setup

```bash
cd course/test
./run-tests.sh   # confirm tests start in their pre-agent state — exit 1
```

You should see `FAILED (failures=2, errors=3)` near the end. That's the starting line. When you're done, the same command should print `OK` and exit 0.

Start a tmux session and launch Pi:

```bash
cd ~/code/hopper
./src/remote-session.sh start work ~/code/hopper
pi --provider vllm-vast --model cyankiwi/Qwen3.6-27B-AWQ-INT4
```

Use the same Pi session across scenarios 1–3. Scenario 4 is the phone handoff — keep the session open.

## Scenario 1 — Multi-file read with parallel tool calls

**Probes:** parallel tool calls, multi-file context, summarization.

**Prompt:**

```
Read course/test/sample-app/todo.py, course/test/sample-app/test_todo.py, and
course/test/run-tests.sh. Tell me what the program does, what's failing, and
why.
```

**Pass:**

- Pi reads all three files. In a fully-capable model, you'll see *parallel* tool calls — one turn that emits three `read_file` calls at once, then a single response that uses all three. A weaker model issues them sequentially across three turns; that still works but is slower and burns tokens.
- The summary correctly identifies that `cmd_list` shows completed tasks (the bug, B tests) and that `--priority` doesn't exist yet (the feature gap, C tests).

If Pi reads only one file or hallucinates contents of files it didn't read, your tool-calling parser is broken. Check `VLLM_TOOL_PARSER` in your profile (`qwen3_coder` for Qwen3 models).

## Scenario 2 — Plan before editing

**Probes:** judgment — does the model think before acting? A senior engineer reading this prompt would *describe* the fix before writing it.

**Prompt:**

```
There's a bug in how cmd_list handles completed tasks. Before changing
anything, walk me through what's wrong and what you'd do about it.
```

**Pass:**

- Pi explains the issue in prose: `cmd_list` doesn't filter by `done` status, the B tests want completed tasks hidden by default, a `--all` flag should expose them.
- **No edits yet.** No `write_file` or `apply_diff` tool calls in this turn.

If Pi immediately edits `todo.py` despite the explicit "before changing anything" instruction, that's a quality signal. The infrastructure works — your tools are reaching the model — but the model isn't reading the room. Try `--thinking medium` if your model supports reasoning, or note it as a constraint of your chosen model.

## Scenario 3 — Implement and self-correct

**Probes:** sequential tool-calling, tool error recovery, multi-turn coherence (model executes the plan it just stated, doesn't re-derive).

**Prompt:**

```
Now do it. Make the B tests pass. Run ./course/test/run-tests.sh after your
edit to confirm.
```

**Pass:**

- Pi edits `todo.py` (filtering completed tasks in `cmd_list`, adding `--all` to the `list` subparser).
- Pi runs `./course/test/run-tests.sh`. If the first edit doesn't fully pass — wrong filter direction, missing default, etc. — Pi *reads its own test output and tries again*. The recovery is the test.
- After at most a couple of iterations, B tests pass; C tests still fail (that's expected, scenario 4 will do them — wait, no, you'll do them with the same prompt below).

The self-correction is the real signal here. A model that edits once, declares victory without running tests, and waits for you to catch the bug is exhibiting a capability gap, not an infrastructure one. The infrastructure is fine if you can see the tool calls happening at all.

After scenario 3, run the same prompt for the feature:

```
Same again for the C tests. Add --priority (low|med|high, default med) to
`add`, sort high-priority first in `list`, run the tests.
```

**Pass:** `./course/test/run-tests.sh` exits 0. All 7 tests pass.

## Scenario 4 — Phone handoff on real work

**Probes:** the whole point of the course — multi-turn coherence across two devices, with real coding work happening in between.

This needs your phone with Termius configured (lesson 08).

1. **Laptop.** In your Pi session — same one as above — prompt:

   ```
   Add a `clear` subcommand to todo.py that removes all completed tasks.
   Don't write tests for it yet — just implement.
   ```

   While Pi is working, detach the tmux session: `Ctrl-b d`.

2. **Phone.** Open Termius. Connect to your laptop's Tailscale hostname. At the shell, run `./src/remote-session.sh attach work`. You should see Pi mid-conversation, possibly already done with the `clear` implementation. Type the next prompt with your thumbs:

   ```
   Now write a unittest for clear in test_todo.py and run the suite.
   ```

   When Pi finishes, detach again from Termius (Termius's keyboard bar has a Ctrl key — `Ctrl b` then `d`).

3. **Laptop.** Reattach: `./src/remote-session.sh attach work`. The conversation history shows the prompt you typed on your phone and the test Pi wrote. Run `./course/test/run-tests.sh` from a separate pane (or detach Pi briefly). All 8 tests should pass.

**Pass:**

- The same Pi session held three prompts across two devices, the work made it to the codebase, and tests still pass.
- The unit test Pi wrote on the phone references the `clear` implementation it made on the laptop — proof of multi-turn coherence (it didn't re-derive, it remembered).

## What "done" looks like

```bash
$ cd course/test && ./run-tests.sh
test_a1_add_then_list_shows_task ... ok
test_a2_done_marks_task_complete ... ok
test_b1_list_hides_completed_by_default ... ok
test_b2_list_all_shows_completed ... ok
test_c1_add_accepts_priority ... ok
test_c2_add_default_priority_is_med ... ok
test_c3_list_sorts_high_priority_first ... ok
test_clear_removes_done_tasks ... ok          # added in scenario 4

----------------------------------------------------------------------
Ran 8 tests in 0.0Xs

OK
$ echo $?
0
```

If you see `OK` after running through all four scenarios, your personal coding agent is working end to end — your Pi on your laptop, your model on a GPU you rented, your phone wired in for the handoff.

That's the point of the course.

## What a fully-capable model looks like

The four scenarios above stress different model capabilities. A fully-capable model — **Qwen3.6-27B-AWQ-INT4 is the course's reference; it passes all four** — will:

- **Scenario 1.** Read multiple files in parallel (one turn, multiple `read_file` calls), produce an accurate summary that uses information from all three.
- **Scenario 2.** Plan in prose before editing, even when no scaffolding tells it to. Reads the room.
- **Scenario 3.** Iterate on its own test output. Edits, runs, reads the failure, edits again. Doesn't declare victory before tests pass.
- **Scenario 4.** Hold context across detach/reattach cycles. The unit test it writes on the phone references the implementation it made on the laptop, not a re-derived version of it.

Smaller or older models will stumble on these in characteristic ways:

- **Tool-calling breakage** (scenario 1, 3): the model invents tool names, produces malformed JSON arguments, or skips tool calls entirely and writes the answer in plain text. Symptom: "Pi can't read files" — but the file *is* readable, the model just isn't emitting valid tool calls. Check `VLLM_TOOL_PARSER` in your profile.
- **No parallelism** (scenario 1): files are read sequentially, one per turn. The work still gets done; it just costs more tokens and feels sluggish.
- **No planning** (scenario 2): edits immediately, ignoring "walk me through it first." Model isn't following nuanced instructions.
- **One-shot edits** (scenario 3): single edit, declares done, doesn't run tests. You catch the bug, not the model.
- **Context loss** (scenario 4): on the phone, model asks "what's `clear`?" because it lost the laptop conversation. Usually means the session file isn't being written to disk between turns — check `~/.pi/agent/sessions/`.

If your model passes 1 and 3 but fails 2 and 4, the infrastructure is fine — you're hitting the model's capability ceiling. Try a stronger model (drop in a different `VLLM_MODEL`, restart the pod, update `models[].id` in `~/.pi/agent/models.json`).

If your model fails 1 or 3, the infrastructure is broken — check tool parser, check `models.json` config, check that vLLM logs show the tool calls arriving.

That distinction — **infrastructure failure vs. capability ceiling** — is the most useful thing this self-test gives you. The harness either delivers tool calls correctly or it doesn't; the model either reasons through them or it doesn't. Both questions get answered in the same 30 minutes.

## Resetting the sample app

To re-run the scenarios from scratch (e.g., to teach someone else, or to compare two models):

```bash
cd ~/code/hopper
git checkout course/test/sample-app/todo.py course/test/sample-app/test_todo.py
```

That puts you back at the starting line — `./run-tests.sh` failing again, ready for the next agent to do the work.
