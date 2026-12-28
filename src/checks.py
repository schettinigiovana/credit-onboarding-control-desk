"""Control desk rules applied to each onboarding case before a credit facility is activated.

Each rule returns (rule_id, severity, message) when it fails. Severity:
  PENDING  -> missing or fixable item, case waits for the customer or an internal team
  ESCALATE -> risk or fraud indicator, case goes to Credit/Risk/Compliance before any decision
"""
from datetime import date
from cnpj import is_valid, only_digits

REQUIRED_DOCS = ["articles_of_association", "registration_certificate", "legal_rep_id", "financial_statements"]
CERTIFICATE_MAX_AGE_DAYS = 90


def check_case(case: dict, reference_date: date, cnpj_counts: dict) -> list:
    issues = []

    if not is_valid(case["cnpj"]):
        issues.append(("R01_INVALID_CNPJ", "ESCALATE", "CNPJ fails check-digit validation"))

    if cnpj_counts.get(only_digits(case["cnpj"]), 0) > 1:
        issues.append(("R02_DUPLICATE_CNPJ", "ESCALATE", "Same CNPJ appears in more than one open application"))

    if case["company_name"].strip().upper() != case["registry_name"].strip().upper():
        issues.append(("R03_NAME_MISMATCH", "PENDING", "Company name differs from the official registry"))

    missing = [d for d in REQUIRED_DOCS if not case[d]]
    if missing:
        issues.append(("R04_MISSING_DOCS", "PENDING", "Missing documents: " + ", ".join(missing)))

    age = (reference_date - case["certificate_date"]).days
    if age > CERTIFICATE_MAX_AGE_DAYS:
        issues.append(("R05_EXPIRED_CERTIFICATE", "PENDING", f"Registration certificate is {age} days old (max {CERTIFICATE_MAX_AGE_DAYS})"))

    signers = {s.strip().upper() for s in case["authorized_signers"].split(";")}
    if case["applicant_signer"].strip().upper() not in signers:
        issues.append(("R06_SIGNER_NOT_AUTHORIZED", "ESCALATE", "Applicant signer is not a legal representative or attorney-in-fact"))

    if case["requested_limit"] > case["approved_limit"]:
        issues.append(("R07_LIMIT_ABOVE_APPROVAL", "PENDING", "Requested limit is higher than the approved limit"))

    if case["guarantee_required"] and not case["guarantee_signed"]:
        issues.append(("R08_CONDITION_NOT_MET", "PENDING", "Approval condition not met: guarantee not formalized"))

    return issues


def decide(issues: list) -> str:
    """Case status: escalate beats pending, and only a clean case is ready to activate."""
    severities = {sev for _, sev, _ in issues}
    if "ESCALATE" in severities:
        return "ESCALATE"
    if "PENDING" in severities:
        return "PENDING"
    return "READY_TO_ACTIVATE"
