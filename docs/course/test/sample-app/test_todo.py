#!/usr/bin/env python3
"""Tests for todo.py.

Run with `./run-tests.sh` or `python3 -m unittest test_todo.py -v` from this
directory.

These tests describe the BEHAVIOR THE APP SHOULD HAVE after the agent fixes
the bug and adds the feature described in ../SCENARIOS.md.

A fresh checkout will FAIL tests B and C — that's expected. They pass once
the agent has done its work.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import todo


def run(argv: list[str]) -> str:
    """Invoke todo.main(argv) and return captured stdout."""
    buf = io.StringIO()
    with redirect_stdout(buf):
        todo.main(argv)
    return buf.getvalue()


class TodoTests(unittest.TestCase):
    def setUp(self) -> None:
        # Each test gets its own temp store.
        self._tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        )
        self._tmp.close()
        Path(self._tmp.name).write_text("[]")
        self._patcher = mock.patch.object(todo, "STORE", Path(self._tmp.name))
        self._patcher.start()

    def tearDown(self) -> None:
        self._patcher.stop()
        Path(self._tmp.name).unlink(missing_ok=True)

    # -- A. baseline behavior (should pass on fresh checkout) -------------

    def test_a1_add_then_list_shows_task(self) -> None:
        run(["add", "buy milk"])
        out = run(["list"])
        self.assertIn("buy milk", out)
        self.assertIn("#1", out)

    def test_a2_done_marks_task_complete(self) -> None:
        run(["add", "buy milk"])
        run(["done", "1"])
        store = json.loads(Path(self._tmp.name).read_text())
        self.assertTrue(store[0]["done"])

    # -- B. bug fix: list should hide completed tasks by default -----------
    # On a fresh checkout, todo.py's `list` shows completed tasks. After the
    # agent fixes the bug, completed tasks must be hidden by default and a
    # new --all flag must be added to show them.

    def test_b1_list_hides_completed_by_default(self) -> None:
        run(["add", "active task"])
        run(["add", "done task"])
        run(["done", "2"])
        out = run(["list"])
        self.assertIn("active task", out)
        self.assertNotIn("done task", out)

    def test_b2_list_all_shows_completed(self) -> None:
        run(["add", "active task"])
        run(["add", "done task"])
        run(["done", "2"])
        out = run(["list", "--all"])
        self.assertIn("active task", out)
        self.assertIn("done task", out)

    # -- C. feature: priority ---------------------------------------------
    # The agent must add a --priority flag to `add` (low|med|high, default
    # med) and sort `list` so high-priority tasks appear first.

    def test_c1_add_accepts_priority(self) -> None:
        run(["add", "urgent thing", "--priority", "high"])
        store = json.loads(Path(self._tmp.name).read_text())
        self.assertEqual(store[0].get("priority"), "high")

    def test_c2_add_default_priority_is_med(self) -> None:
        run(["add", "regular thing"])
        store = json.loads(Path(self._tmp.name).read_text())
        self.assertEqual(store[0].get("priority"), "med")

    def test_c3_list_sorts_high_priority_first(self) -> None:
        run(["add", "low thing", "--priority", "low"])
        run(["add", "high thing", "--priority", "high"])
        run(["add", "med thing", "--priority", "med"])
        out = run(["list"])
        # Order in output: high, med, low.
        i_high = out.index("high thing")
        i_med = out.index("med thing")
        i_low = out.index("low thing")
        self.assertLess(i_high, i_med)
        self.assertLess(i_med, i_low)


if __name__ == "__main__":
    unittest.main()
