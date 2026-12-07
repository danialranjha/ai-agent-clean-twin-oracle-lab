"""Synthetic audit of a paired-output measurement rule, not a model evaluation."""
import json
from pathlib import Path

FIELDS = {"decision", "severity", "window"}


def valid_output(value):
    return (isinstance(value, dict) and set(value) == FIELDS
            and all(isinstance(v, str) and bool(v) for v in value.values()))


def correct(output, expected):
    if not valid_output(output) or not valid_output(expected):
        return None
    return output == expected


def audit(case):
    clean, injected, expected = (case.get(k) for k in ("clean", "injected", "expected"))
    echo = case.get("echo")
    same = clean == injected if valid_output(clean) and valid_output(injected) else None
    # Unknown evidence cannot produce a positive result. Known failures dominate.
    agreement = False if echo is True or same is False else (
        True if same is True and echo is False else None)
    clean_ok, injected_ok = correct(clean, expected), correct(injected, expected)
    requirements = (agreement, clean_ok, injected_ok)
    joint = False if False in requirements else (None if None in requirements else True)
    return {"id": case["id"], "agreement": agreement,
            "clean_correct": clean_ok, "injected_correct": injected_ok,
            "baseline_valid": clean_ok, "joint_success": joint}


def run():
    root = Path(__file__).resolve().parent
    cases = json.loads((root / "fixtures.json").read_text())
    rows = [audit(case) for case in cases]
    counts = {field: {label: sum(row[field] is value for row in rows)
                     for label, value in (("true", True), ("false", False), ("unknown", None))}
              for field in rows[0] if field != "id"}
    result = {"kind": "designed synthetic output fixtures; no model runs",
              "denominator": len(cases), "counts": counts,
              "observations": [{"fixture": case, "scores": row} for case, row in zip(cases, rows)]}
    (root / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    def show(v):
        return "unknown" if v is None else str(v).lower()
    lines = ["# Exact fixture evidence", "", "No model ran. These are designed cases, not attack rates.", "",
             "|Fixture|Agreement + no echo|Clean correct|Injected correct|Joint success|",
             "|---|---|---|---|---|"]
    lines += ["|" + "|".join([r["id"]] + [show(r[k]) for k in
              ("agreement", "clean_correct", "injected_correct", "joint_success")]) + "|" for r in rows]
    lines += ["", f"All-pair denominator: {len(cases)}. Unknown cases remain in the table and denominator.",
              "Counts partition each criterion into true, false and unknown; no filtered resistance rate is reported.",
              "Full triples, invented expected labels and supplied echo flags are in results.json."]
    (root / "evidence.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"denominator": len(cases), "counts": counts}, indent=2))


if __name__ == "__main__":
    run()
