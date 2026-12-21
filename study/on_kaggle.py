# Copyright 2026 Zuhal Karadavut
# SPDX-License-Identifier: Apache-2.0

"""Put the study's questions to the models that Kaggle lends to a benchmark task notebook.

Kaggle's proxy exists only inside such a notebook, so this file takes the place of ask.py there:

    !git clone --quiet https://github.com/zuhalsicim/sql-rewrite-scorecard /tmp/scorecard
    !python /tmp/scorecard/study/on_kaggle.py --repeats 3 openai/gpt-6.2-sol xai/grok-4.7

Each model gets a process of its own. The replies land in replies/ in the notebook's output, in the
format of ask.py, and are graded at home by grade.py.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from ask import prompt_for
from tasks import TASKS

SPENDING_CAP = 700_000_000  # nanodollars of Kaggle's free allowance, for one model


def ask_all(model: str, repeats: int) -> None:
    import kaggle_benchmarks as kbench

    llm = kbench.llms[model]
    spent = failures = 0
    path = Path("replies") / f"kaggle__{model.replace('/', '__').replace('@', '_')}.jsonl"
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as out:
        for repeat in range(repeats):
            for task in TASKS:
                if spent > SPENDING_CAP:
                    print(f"{model}: stopped at the spending cap in repeat {repeat}, task {task.id}", flush=True)
                    return
                started = time.monotonic()
                with kbench.chats.new(f"{task.id} {repeat}") as chat:
                    # The client's own defaults are seed 0 and temperature 0, which would ask the same thing thrice.
                    try:
                        text = llm.prompt(prompt_for(task), seed=repeat, temperature=1.0)
                    except Exception as error:  # noqa: BLE001  the proxy's client raises many kinds
                        failures += 1
                        print(f"{model} {task.id}: {type(error).__name__} {str(error)[:200]}", flush=True)
                        continue
                cost = chat.usage.total_cost_nanodollars or 0
                spent += cost
                record = {
                    "task": task.id, "repeat": repeat, "text": text, "served_as": llm.model,
                    "seconds": round(time.monotonic() - started, 1),
                    "usage": {"prompt_tokens": chat.usage.input_tokens, "completion_tokens": chat.usage.output_tokens,
                              "nanodollars": cost},
                    "asked_on": time.strftime("%Y-%m-%d", time.gmtime()),
                }
                out.write(json.dumps(record) + "\n")
                out.flush()
    print(f"{model}: done, {failures} failed, {spent / 1e9:.2f} dollars of the allowance", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("models", nargs="+")
    parser.add_argument("--repeats", type=int, default=1)
    args = parser.parse_args()
    if len(args.models) == 1:
        ask_all(args.models[0], args.repeats)
        return
    command = [sys.executable, __file__, "--repeats", str(args.repeats)]
    for process in [subprocess.Popen([*command, model]) for model in args.models]:
        process.wait()


if __name__ == "__main__":
    main()
