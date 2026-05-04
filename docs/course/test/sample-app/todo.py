#!/usr/bin/env python3
"""todo.py — a tiny single-file TODO CLI.

Stores tasks as JSON in todo.json next to this script. Designed to be small
enough that a coding agent can read the whole file in one go.

Usage:
  todo.py add <text>           Add a task.
  todo.py list                 List tasks.
  todo.py done <id>            Mark a task complete.
  todo.py rm <id>              Delete a task.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

STORE = Path(__file__).resolve().parent / "todo.json"


def load() -> list[dict]:
    if not STORE.exists():
        return []
    return json.loads(STORE.read_text())


def save(tasks: list[dict]) -> None:
    STORE.write_text(json.dumps(tasks, indent=2))


def next_id(tasks: list[dict]) -> int:
    return max((t["id"] for t in tasks), default=0) + 1


def cmd_add(args: argparse.Namespace) -> int:
    tasks = load()
    task = {"id": next_id(tasks), "text": args.text, "done": False}
    tasks.append(task)
    save(tasks)
    print(f"added #{task['id']}: {task['text']}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    tasks = load()
    if not tasks:
        print("no tasks")
        return 0
    for t in tasks:
        mark = "x" if t["done"] else " "
        print(f"[{mark}] #{t['id']} {t['text']}")
    return 0


def cmd_done(args: argparse.Namespace) -> int:
    tasks = load()
    for t in tasks:
        if t["id"] == args.id:
            t["done"] = True
            save(tasks)
            print(f"done #{t['id']}")
            return 0
    print(f"no such task #{args.id}", file=sys.stderr)
    return 1


def cmd_rm(args: argparse.Namespace) -> int:
    tasks = load()
    remaining = [t for t in tasks if t["id"] != args.id]
    if len(remaining) == len(tasks):
        print(f"no such task #{args.id}", file=sys.stderr)
        return 1
    save(remaining)
    print(f"removed #{args.id}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="todo")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add")
    p_add.add_argument("text")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list")
    p_list.set_defaults(func=cmd_list)

    p_done = sub.add_parser("done")
    p_done.add_argument("id", type=int)
    p_done.set_defaults(func=cmd_done)

    p_rm = sub.add_parser("rm")
    p_rm.add_argument("id", type=int)
    p_rm.set_defaults(func=cmd_rm)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
