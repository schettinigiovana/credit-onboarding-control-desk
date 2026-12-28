"""Generate fictitious onboarding cases with deliberate issues for the control desk to catch.
All companies, people and CNPJs are synthetic."""
import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cnpj import generate  # noqa: E402

REFERENCE_DATE = date(2026, 12, 1)
NAMES = ["Alfa", "Boreal", "Cedro", "Delta", "Estrela", "Faro", "Granito", "Horizonte", "Ipê", "Jade",
         "Lumen", "Marea", "Norte", "Orla", "Prisma", "Quartzo", "Rumo", "Sol", "Tala", "Vértice"]
SUFFIX = ["Logística", "Tecnologia", "Alimentos", "Serviços", "Comércio", "Engenharia"]
PEOPLE = ["Ana Souza", "Bruno Lima", "Carla Mendes", "Diego Rocha", "Elisa Prado", "Fábio Nunes",
          "Gabriela Reis", "Hugo Alves", "Isabela Costa", "João Pires"]


def main(n=60, seed=7):
    rng = random.Random(seed)
    rows, used = [], []
    for i in range(1, n + 1):
        name = f"{rng.choice(NAMES)} {rng.choice(SUFFIX)} Ltda"
        cnpj = generate(rng)
        signers = rng.sample(PEOPLE, 2)
        approved = rng.choice([50_000, 100_000, 250_000, 500_000])
        row = {
            "case_id": f"ONB-{i:04d}",
            "company_name": name,
            "registry_name": name,
            "cnpj": cnpj,
            "articles_of_association": 1, "registration_certificate": 1,
            "legal_rep_id": 1, "financial_statements": 1,
            "certificate_date": (REFERENCE_DATE - timedelta(days=rng.randint(5, 80))).isoformat(),
            "authorized_signers": ";".join(signers),
            "applicant_signer": signers[0],
            "approved_limit": approved,
            "requested_limit": approved,
            "guarantee_required": int(approved >= 250_000),
            "guarantee_signed": int(approved >= 250_000),
            "received_at": (REFERENCE_DATE - timedelta(days=rng.randint(1, 20))).isoformat(),
        }
        issue = rng.random()
        if issue < 0.08:
            row["cnpj"] = row["cnpj"][:-1] + str((int(row["cnpj"][-1]) + 1) % 10)
        elif issue < 0.14 and used:
            row["cnpj"] = rng.choice(used)
        elif issue < 0.24:
            row["registry_name"] = name.replace("Ltda", "S.A.")
        elif issue < 0.36:
            row[rng.choice(["articles_of_association", "legal_rep_id", "financial_statements"])] = 0
        elif issue < 0.44:
            row["certificate_date"] = (REFERENCE_DATE - timedelta(days=rng.randint(100, 200))).isoformat()
        elif issue < 0.50:
            row["applicant_signer"] = rng.choice([p for p in PEOPLE if p not in signers])
        elif issue < 0.56:
            row["requested_limit"] = approved * 2
        elif issue < 0.62:
            row["guarantee_required"], row["guarantee_signed"] = 1, 0
        used.append(row["cnpj"])
        rows.append(row)

    rows[14]["cnpj"] = rows[2]["cnpj"]  # same company applying twice: fraud indicator
    out = Path(__file__).with_name("onboarding_cases.csv")
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} synthetic cases written to {out}")


if __name__ == "__main__":
    main()
