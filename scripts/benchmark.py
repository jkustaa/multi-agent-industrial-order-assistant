"""Sequential local trials. No API server or order writes."""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from statistics import median

from order_assistant.benchmark import CASES, MODES, trial


def report(folder, rows):
    (folder / "results.json").write_text(json.dumps(rows, indent=2))
    with (folder / "results.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row))
        )
        writer.writeheader()
        writer.writerows(rows)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="790" height="250" viewBox="0 0 790 250">',
        '<rect width="790" height="250" fill="#f3f8f7"/>',
        '<g font-family="sans-serif" fill="#123d40" font-size="16">',
        '<text x="24" y="34" font-weight="bold">Median seconds for passed trials · pass count / attempts</text>',
    ]
    scale = max([1] + [r["seconds"] for r in rows if r["verdict"] == "pass"])
    for i, mode in enumerate(MODES):
        group = [r for r in rows if r["mode"] == mode]
        times = [r["seconds"] for r in group if r["verdict"] == "pass"]
        mid = median(times) if times else 0
        label = f"{mid:.2f} s" if times else "—"
        y = 76 + i * 56
        svg.append(
            f'<text x="24" y="{y}">{mode}</text><rect x="110" y="{y - 18}" width="{460 * mid / scale}" height="22" rx="4" fill="#087665"/><text x="590" y="{y}">{label} · {len(times)}/{len(group)}</text>'
        )
    svg.append(
        '<text x="24" y="232" font-size="13">Check matched cases in results.csv before comparing speeds.</text></g></svg>'
    )
    (folder / "latency.svg").write_text("\n".join(svg))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", nargs=3, help=argparse.SUPPRESS)
    parser.add_argument("--repeat", type=int, default=1, choices=range(1, 11))
    parser.add_argument("--all-cases", action="store_true")
    parser.add_argument("--cases", nargs="+", choices=CASES, default=["fi"])
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--modes", nargs="+", choices=MODES, default=MODES)
    args = parser.parse_args()

    os.environ["ORDER_QA_PROVIDER"] = "ollama"
    if args.all_cases:
        args.cases = list(CASES)
    if args.worker:
        mode, case, path = args.worker
        Path(path).write_text(json.dumps(trial(mode, case)))
        return
    from order_assistant.database.connection import DATABASE_PATH
    from order_assistant.rag.store import DB

    if not DB.is_file() or (not args.all_cases and not DATABASE_PATH.is_file()):
        raise SystemExit("Missing SQLite catalog or RAG index")
    folder = Path("data/runtime/benchmarks") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True)
    print(folder, flush=True)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        env = os.environ.copy()
        if args.all_cases:
            root = Path(__file__).resolve().parents[1]
            sandbox = Path(tmp) / "fixture"
            shutil.copytree(
                root / "src", sandbox / "src", ignore=shutil.ignore_patterns("__pycache__")
            )
            shutil.copytree(root / "knowledge", sandbox / "knowledge")
            runtime = sandbox / "data/runtime"
            runtime.mkdir(parents=True)
            shutil.copyfile(DB, runtime / DB.name)
            env["PYTHONPATH"] = str(sandbox / "src")
            env["ORDER_OLLAMA_URL"] = "http://127.0.0.1:11434"
            for name in ("init_db.py", "seed_db.py"):
                subprocess.run(
                    [sys.executable, str(root / "scripts" / name)], cwd=sandbox, env=env, check=True
                )
        for i in range(args.repeat):
            for j, case in enumerate(args.cases):
                start = (i + j) % len(args.modes)
                for mode in args.modes[start:] + args.modes[:start]:
                    print(f"Round {i + 1} {case} {mode}", flush=True)
                    path = Path(tmp) / str(len(rows))
                    try:
                        subprocess.run(
                            [sys.executable, __file__, "--worker", mode, case, str(path)],
                            env=env,
                            timeout=args.timeout,
                            check=True,
                            stdout=subprocess.DEVNULL,
                        )
                        result = json.loads(path.read_text())
                    except subprocess.TimeoutExpired:
                        result = {"verdict": "timeout"}
                    except subprocess.CalledProcessError:
                        result = {"verdict": "worker_error"}
                    row = dict(round=i + 1, case=case, mode=mode, **result)
                    rows.append(row)
                    report(folder, rows)
                    print(json.dumps(row), flush=True)
    if args.all_cases and args.repeat == 1 and tuple(args.modes) in (tuple(MODES), ("hybrid",)):
        from score_trials import replay

        if all(r["correct"] for r in replay(rows, args.modes)):
            return
        raise SystemExit("Some reference targets missed. Replay results.json for details.")
    if any(r["verdict"] != "pass" for r in rows):
        raise SystemExit("Some trials failed. See results.csv.")


if __name__ == "__main__":
    main()
