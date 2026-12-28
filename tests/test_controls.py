import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cnpj import is_valid, format_cnpj  # noqa: E402
from checks import check_case, decide  # noqa: E402

VALID = "11.222.333/0001-81"


def base_case(**over):
    case = dict(case_id="T1", company_name="Teste Ltda", registry_name="Teste Ltda", cnpj=VALID,
                articles_of_association=True, registration_certificate=True, legal_rep_id=True,
                financial_statements=True, certificate_date=date(2026, 11, 20),
                authorized_signers="Ana Souza;Bruno Lima", applicant_signer="Ana Souza",
                approved_limit=100_000, requested_limit=100_000,
                guarantee_required=False, guarantee_signed=False)
    case.update(over)
    return case


def run(case):
    return decide(check_case(case, date(2026, 12, 1), {"11222333000181": 1}))


def test_cnpj_validation():
    assert is_valid(VALID)
    assert not is_valid("11.222.333/0001-82")
    assert not is_valid("11.111.111/1111-11")
    assert format_cnpj("11222333000181") == VALID


def test_clean_case_is_ready():
    assert run(base_case()) == "READY_TO_ACTIVATE"


def test_missing_document_is_pending():
    assert run(base_case(legal_rep_id=False)) == "PENDING"


def test_unauthorized_signer_is_escalated():
    assert run(base_case(applicant_signer="Carla Mendes")) == "ESCALATE"


def test_unmet_guarantee_condition_is_pending():
    assert run(base_case(guarantee_required=True, guarantee_signed=False)) == "PENDING"
