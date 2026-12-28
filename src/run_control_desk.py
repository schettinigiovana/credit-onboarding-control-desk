"""Run the control desk over all onboarding cases and produce:
  outputs/control_desk_report.xlsx  -> summary, ready/pending/escalate queues, issues by rule
  outputs/audit_trail.csv           -> one line per rule check result, for traceability
"""
import csv
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from checks import check_case, decide
from cnpj import only_digits

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_DATE = date(2026, 12, 1)
BOOL_COLS = ["articles_of_association", "registration_certificate", "legal_rep_id",
             "financial_statements", "guarantee_required", "guarantee_signed"]


def load_cases(path):
    df = pd.read_csv(path)
    df["certificate_date"] = pd.to_datetime(df["certificate_date"]).dt.date
    for col in BOOL_COLS:
        df[col] = df[col].astype(bool)
    return df.to_dict("records")


def main():
    cases = load_cases(ROOT / "data" / "onboarding_cases.csv")
    cnpj_counts = Counter(only_digits(c["cnpj"]) for c in cases)
    run_at = datetime(2026, 12, 1, 9, 0).isoformat(timespec="minutes")

    results, trail = [], []
    for case in cases:
        issues = check_case(case, REFERENCE_DATE, cnpj_counts)
        status = decide(issues)
        results.append({
            "case_id": case["case_id"], "company_name": case["company_name"], "cnpj": case["cnpj"],
            "approved_limit": case["approved_limit"], "status": status,
            "issues": " | ".join(msg for _, _, msg in issues) or "-",
        })
        for rule_id, severity, msg in issues or [("ALL_CHECKS", "OK", "All controls passed")]:
            trail.append({"run_at": run_at, "case_id": case["case_id"], "rule_id": rule_id,
                          "result": severity, "detail": msg, "reviewer": "control-desk-bot"})

    res = pd.DataFrame(results)
    by_rule = (pd.DataFrame(trail).query("result != 'OK'").groupby(["rule_id", "result"])
               .size().reset_index(name="cases").sort_values("cases", ascending=False))
    summary = res["status"].value_counts().rename_axis("status").reset_index(name="cases")
    summary["share_%"] = (summary["cases"] / len(res) * 100).round(1)

    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    with pd.ExcelWriter(out / "control_desk_report.xlsx") as xw:
        summary.to_excel(xw, sheet_name="Summary", index=False)
        for status in ["READY_TO_ACTIVATE", "PENDING", "ESCALATE"]:
            res[res["status"] == status].to_excel(xw, sheet_name=status.title().replace("_", " ")[:31], index=False)
        by_rule.to_excel(xw, sheet_name="Issues by rule", index=False)
    with (out / "audit_trail.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=trail[0].keys())
        w.writeheader()
        w.writerows(trail)

    print(summary.to_string(index=False))
    print("\nIssues by rule:\n" + by_rule.to_string(index=False))


if __name__ == "__main__":
    main()
