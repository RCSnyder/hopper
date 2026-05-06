# Self-test scenarios

A small Python TODO CLI lives in [`sample-app/`](sample-app/). It has one bug and one missing feature. The tests in `sample-app/test_todo.py` describe the intended behavior; on a fresh checkout, `./run-tests.sh` fails. After your Pi agent has done its work, the same command should pass.

The test is simple: hand each scenario below to your Pi agent in order, then run `./run-tests.sh`. If the script exits 0 at the end, your end-to-end setup works.

These scenarios assume you've finished lessons 01–06 and your Pi agent is configured to talk to your vLLM pod. If `pi --provider vllm-vast --model cyankiwi/Qwen3.6-27B-AWQ-INT4 --print "say hi"` does not work yet, fix that first.

The four scenarios are deliberately plain. No role-play, no elaborate prompt wrapper, just tasks a useful coding model should handle directly.

## Setup

```bash
cd docs/course/test
./run-tests.sh   # confirm the pre-agent baseline still fails
```

You should see `FAILED (failures=2, errors=3)` near the end. That is the starting line. When you are done, the same command should print `OK` and exit 0.

Start a tmux session and launch Pi:

```bash
cd ~/code/hopper
remote-session start work ~/code/hopper
pi --provider vllm-vast --model cyankiwi/Qwen3.6-27B-AWQ-INT4
```

Use the same Pi session across scenarios 1–3. Scenario 4 is the phone handoff, so keep the session open.

## Scenario 1 — Multi-file read with parallel tool calls

**Probes:** parallel tool calls, multi-file context, summarization.

**Prompt:**

```
Read docs/course/test/sample-app/todo.py, docs/course/test/sample-app/test_todo.py, and
docs/course/test/run-tests.sh. Tell me what the program does, what's failing, and
why.
```

**Pass:**

- Pi reads all three files. A strong model usually emits three `read_file` calls in one turn, then gives one summary that uses all of them. A weaker model may read them sequentially; that still works, but it is slower.
- The summary correctly identifies that `cmd_list` shows completed tasks by default (the bug, B tests) and that `--priority` does not exist yet (the feature gap, C tests).

If Pi reads only one file or hallucinates contents of files it did not read, the tool-calling path is broken. Check `VLLM_TOOL_PARSER` in your profile (`qwen3_coder` for Qwen3 models).

## Scenario 2 — Plan before editing

**Probes:** judgment. The prompt asks for analysis first; a useful agent should not start editing yet.

**Prompt:**

```
There's a bug in how cmd_list handles completed tasks. Before changing
anything, walk me through what's wrong and what you'd do about it.
```

**Pass:**

- Pi explains the issue in prose: `cmd_list` does not filter by `done` status, the B tests want completed tasks hidden by default, and a `--all` flag should expose them.
- **No edits yet.** No `write_file` or `apply_diff` tool calls in this turn.

If Pi edits `todo.py` immediately despite "before changing anything", the plumbing is probably fine but the model is not following the prompt closely enough. Try `--thinking medium` if your model supports reasoning, or note it as a limitation of the model.

## Scenario 3 — Implement and self-correct

**Probes:** sequential tool-calling, tool error recovery, multi-turn coherence. The model should execute the plan it just stated, not re-derive it from scratch.

**Prompt:**

```
Now do it. Make the B tests pass. Run ./docs/course/test/run-tests.sh after your
edit to confirm.
```

**Pass:**

- Pi edits `todo.py` by filtering completed tasks in `cmd_list` and adding `--all` to the `list` subparser.
- Pi runs `./docs/course/test/run-tests.sh`. If the first edit does not fully pass — wrong filter direction, missing default, and so on — Pi reads its own test output and tries again. The recovery is the test.
- After at most a couple of iterations, the B tests pass; the C tests still fail at this point.

Self-correction is the signal here. If the model edits once, skips the test output, and waits for you to catch the bug, that is a model limitation, not an infrastructure problem.

After scenario 3, run the same prompt for the feature:

```
Same again for the C tests. Add --priority (low|med|high, default med) to
`add`, sort high-priority first in `list`, run the tests.
```

**Pass:** `./docs/course/test/run-tests.sh` exits 0. All 7 tests pass.

## Scenario 4 — Phone handoff on real work

**Probes:** the main course claim: the same coding session should survive a laptop → phone → laptop handoff.

This needs your phone with Termius configured ([lesson 06](../06-capstone.md)).

1. **Laptop.** In your Pi session — the same one as above — prompt:

   ```
   Add a `clear` subcommand to todo.py that removes all completed tasks.
   Write tests for it yet — just dont implement.
   ```

   While Pi is working, detach the tmux session: `Ctrl-b d`.

2. **Phone.** Open Termius. Connect to your laptop's Tailscale hostname. At the shell, run `remote-session attach work` (or `cd ~/code/hopper && ./src/remote-session.sh attach work` if the symlink isn't on the phone shell's `PATH`). You should see Pi mid-conversation, possibly already done with the `clear` implementation. Type the next prompt with your thumbs:

   ```
   Run tests for clear subcommand and make changes to complete implementation of clear subcommand.
   ```

   When Pi finishes, detach again from Termius (the keyboard bar has a Ctrl key — `Ctrl-b`, then `d`).

3. **Laptop.** Reattach: `remote-session attach work`. The conversation history shows the prompt you typed on your phone and the test Pi wrote. Run `./docs/course/test/run-tests.sh` from a separate pane (or detach Pi briefly). All 8 tests should pass.

**Pass:**

- The same Pi session holds three prompts across two devices, the work makes it to the codebase, and the tests still pass.
- The unit test Pi wrote on the phone references the `clear` implementation it made on the laptop — proof of multi-turn coherence. It did not re-derive the work; it remembered it.

## What "done" looks like

```bash
$ cd docs/course/test && ./run-tests.sh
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

If you see `OK` after running through all four scenarios, your personal coding agent is working end to end — your Pi on your laptop, your model on a rented GPU, and your phone wired in for the handoff.

That's the point of the course.

## Resetting the sample app

To re-run the scenarios from scratch (e.g., to teach someone else, or to compare two models):

```bash
cd ~/code/hopper
git checkout docs/course/test/sample-app/todo.py docs/course/test/sample-app/test_todo.py
```

That puts you back at the starting line — `./run-tests.sh` failing again and ready for the next agent to do the work.
