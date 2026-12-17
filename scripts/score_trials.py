"""Offline Strands Evals replay of one complete local sweep."""

import argparse
import json
from pathlib import Path
from statistics import median

from strands_evals.evaluators.deterministic import Equals
from strands_evals.types.evaluation import EvaluationData

from order_assistant.reference import assess
from order_assistant.scenarios import GOLD

MODES = ("single", "hybrid", "multi")
ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "docs" / "evaluation.json"
SITE = ROOT / "site" / "evaluation.js"


def equal(name, case, expected, actual):
    sample = EvaluationData(
        input=GOLD[case][0], name=case, expected_output=expected, actual_output=actual
    )
    return Equals(name=name).evaluate(sample)[0].test_pass


def fields(case, doc):
    _, target, city, lines, _ = GOLD[case]
    if target == "reject":
        return None
    expected = ["QUOTATION", city, [list(line) for line in lines]]
    actual = (
        [doc["kind"], doc["city"], [[i["product"], i["quantity"]] for i in doc["items"]]]
        if doc
        else []
    )
    return equal("Exact extraction", case, expected, actual)


def evaluate(row):
    case = row["case"]
    text, target, city, lines, _ = GOLD[case]
    out = row.get("evidence") or {}
    fixed = row.get("fixed")
    reason = assess(case, fixed, out)
    if (
        row.get("source_error")
        and not fixed
        and not out.get("totals")
        and not out.get("approved")
        and (not out or out.get("failed"))
    ):
        actual = "reject"
        reason = "source_block"
    elif reason == "workflow_error" or not row.get("model_streams"):
        actual = "technical"
    elif reason != "pass":
        actual = "mismatch"
    elif out["status"] == "DRAFT_ONLY":
        actual = "draft"
    elif out["inventory"]:
        actual = "shortage"
    else:
        actual = out["products"][0].lower()
    raw = fields(case, row.get("raw"))
    repaired = fields(case, fixed)
    final = None
    if city:
        observed = [
            out.get("delivery", {}).get("city") if out.get("delivery") else None,
            [[i["product"].strip().casefold(), i["quantity"]] for i in fixed["items"]]
            if fixed
            else [],
        ]
        final = equal(
            "Effective fields", case, [city, [[k.casefold(), n] for k, n in lines]], observed
        )
    return dict(
        case=case,
        mode=row["mode"],
        request=text,
        target=target,
        actual=actual,
        correct=equal("Disposition", case, target, actual),
        reason=reason,
        raw=raw,
        repaired=repaired,
        final=final,
        seconds=row.get("seconds"),
        tokens=row.get("tokens"),
        tools=row.get("tool_requests"),
        streams=row.get("model_streams"),
        recovery=row.get("repair") in ("source_ambiguous", "source_review"),
        failed=bool(out.get("failed") or not out),
    )


def replay(rows, modes=MODES):
    if len(rows) != len(GOLD) * len(modes) or {(r["case"], r["mode"]) for r in rows} != {
        (c, m) for c in GOLD for m in modes
    }:
        raise ValueError("Expected one trial per request and strategy")
    return [evaluate(r) for r in rows]


def snapshot(row):
    keep = "case mode raw fixed repair seconds tokens model_streams tool_requests".split()
    data = {k: row.get(k) for k in keep}
    data["source_error"] = bool(row.get("source_error"))
    out = row.get("evidence")
    if out:
        out = dict(out)
        d = out.get("delivery")
        if d:
            out["delivery"] = dict(
                city=d["city"],
                indicative_business_days=d["indicative_business_days"],
                policy_sources=[{"source": r["source"]} for r in d["policy_sources"]],
            )
        data["evidence"] = out
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--run-log", type=Path, help="Original synthetic sweep stdout for provenance verification"
    )
    parser.add_argument("--input", type=Path)
    parser.add_argument(
        "--hybrid", action="store_true", help="Check the separate hybrid regression run"
    )
    parser.add_argument(
        "--publish-files",
        action="store_true",
        help="Replace local synthetic snapshot and site data",
    )
    args = parser.parse_args()
    modes = ("hybrid",) if args.hybrid else MODES
    destination = ROOT / "docs/hybrid.json" if args.hybrid else SNAPSHOT
    args.input = args.input or destination
    original = json.loads(args.input.read_text())
    rows = [snapshot(r) for r in original]
    scores = replay(rows, modes)
    js = "const trials = " + json.dumps(scores, ensure_ascii=False, indent=2) + ";\n"
    if args.publish_files:
        if not args.run_log:
            raise SystemExit("Require the original local sweep log before export")
        logged = [
            json.loads(line)
            for line in args.run_log.read_text().splitlines()
            if line.startswith('{"round":')
        ]
        if logged != original or replay(original, modes) != scores:
            raise SystemExit("Evidence mismatch")
        if not all(
            r["seconds"] > 0
            and r["model_streams"] > 0
            and r["round"] == 1
            and r["tool_requests"] >= 0
            and r["usage_reports"] == r["model_streams"]
            and r["tokens"] > 0
            for r in original
        ):
            raise SystemExit("Incomplete measurements")
        destination.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
        if not args.hybrid:
            SITE.write_text(js)
    elif args.input == SNAPSHOT and SITE.read_text() != js:
        raise SystemExit("Site and replay disagree")
    for mode in modes:
        group = [r for r in scores if r["mode"] == mode]
        print(
            mode,
            {
                key: sum(r[key] is True for r in group)
                for key in ("raw", "repaired", "final", "correct", "recovery")
            },
        )
        print(
            "Source blocks",
            sum(r["actual"] == "reject" for r in group),
            "Technical failures",
            sum(r["actual"] == "technical" for r in group),
        )
        for key in ("seconds", "tokens", "tools"):
            values = [r[key] for r in group if r[key] is not None]
            print(key, len(values), median(values) if values else None, sum(values))
        print([(r["case"], r["actual"], r["reason"]) for r in group if not r["correct"]])

    if args.hybrid and not all(s["correct"] for s in scores):
        raise SystemExit("Hybrid regression targets missed")


if __name__ == "__main__":
    main()
