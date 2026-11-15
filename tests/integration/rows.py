from collections.abc import Awaitable, Callable, Sequence
from datetime import date

from filtr_firm.db.models import CompanyRow
from filtr_firm.domain.company import CompanyFacts, LegalForm, Source

Store = Callable[[Sequence[CompanyRow]], Awaitable[None]]


def make_row(**overrides: object) -> CompanyRow:
    values: dict[str, object] = {
        "source": "ceidg",
        "name": "Pracownia Programistyczna 001",
        "legal_form": "jdg",
        "voivodeship": "małopolskie",
        "city": "Tarnów",
        "pkd_main": "6210B",
        "pkd_codes": [],
        "event_date": date(2026, 9, 1),
        "phone": None,
        "email": None,
    }
    values.update(overrides)
    return CompanyRow(**values)


def facts_of(row: CompanyRow) -> CompanyFacts:
    return CompanyFacts(
        name=row.name,
        source=Source(row.source),
        legal_form=LegalForm(row.legal_form),
        voivodeship=row.voivodeship,
        city=row.city,
        pkd_main=row.pkd_main,
        pkd_codes=tuple(row.pkd_codes),
        event_date=row.event_date,
    )
