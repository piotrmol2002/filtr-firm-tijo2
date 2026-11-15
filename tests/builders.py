from datetime import date

from filtr_firm.domain.company import CompanyFacts, LegalForm, Source

REFERENCE_DATE = date(2026, 10, 1)


def make_facts(**overrides: object) -> CompanyFacts:
    values: dict[str, object] = {
        "name": "Pracownia Programistyczna 001",
        "source": Source.CEIDG,
        "legal_form": LegalForm.JDG,
        "voivodeship": "małopolskie",
        "city": "Tarnów",
        "pkd_main": "6210B",
        "pkd_codes": (),
        "event_date": date(2026, 9, 1),
    }
    values.update(overrides)
    return CompanyFacts(**values)
