from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from filtr_firm.db.repository import CompanyPage, CompanyRepository
from filtr_firm.domain.company_filter import CompanyFilter
from filtr_firm.domain.criteria import ProfileCriteria
from filtr_firm.domain.prefilter import evaluate, filter_for
from filtr_firm.seed import generate
from tests.builders import REFERENCE_DATE
from tests.integration.rows import Store, facts_of, make_row


async def search(
    sessionmaker: async_sessionmaker[AsyncSession], criteria: CompanyFilter
) -> CompanyPage:
    async with sessionmaker() as session:
        return await CompanyRepository(session).search(criteria)


def names(page: CompanyPage) -> set[str]:
    return {row.name for row in page.items}


async def test_search_orders_newest_first_with_undated_companies_last(
    store: Store, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    # Arrange
    await store(
        [
            make_row(name="Stara", event_date=date(2025, 1, 1)),
            make_row(name="Bez daty", event_date=None),
            make_row(name="Nowa", event_date=date(2026, 9, 1)),
        ]
    )

    # Act
    page = await search(sessionmaker, CompanyFilter())

    # Assert
    assert [row.name for row in page.items] == ["Nowa", "Stara", "Bez daty"]


async def test_pkd_prefix_matches_in_both_directions_in_sql(
    store: Store, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    # Arrange
    await store(
        [
            make_row(name="KRS tylko dział", source="krs", legal_form="sp_zoo", pkd_main="46"),
            make_row(name="Kod dodatkowy", pkd_main="6210B", pkd_codes=["4611Z"]),
            make_row(name="Inna branża", pkd_main="4642Z"),
        ]
    )

    # Act
    page = await search(sessionmaker, CompanyFilter(pkd=("4611Z",)))

    # Assert
    assert names(page) == {"KRS tylko dział", "Kod dodatkowy"}


async def test_region_is_compared_without_regard_to_letter_case_in_sql(
    store: Store, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    # Arrange
    await store(
        [
            make_row(name="Z KRS", source="krs", legal_form="sa", voivodeship="MAŁOPOLSKIE"),
            make_row(name="Z CEIDG", voivodeship="małopolskie"),
            make_row(name="Pomorze", voivodeship="pomorskie"),
        ]
    )

    # Act
    page = await search(sessionmaker, CompanyFilter(voivodeship=("Małopolskie",)))

    # Assert
    assert names(page) == {"Z KRS", "Z CEIDG"}


async def test_undated_companies_are_returned_only_when_requested(
    store: Store, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    # Arrange
    await store([make_row(name="Bez daty", event_date=None), make_row(name="Z datą")])
    window = {"start_from": date(2026, 1, 1), "start_to": REFERENCE_DATE}

    # Act
    strict = await search(sessionmaker, CompanyFilter(**window))
    lenient = await search(sessionmaker, CompanyFilter(**window, include_undated=True))

    # Assert
    assert names(strict) == {"Z datą"}
    assert names(lenient) == {"Z datą", "Bez daty"}


async def test_whitespace_only_phone_counts_as_missing(
    store: Store, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    # Arrange
    await store(
        [
            make_row(name="Pusty telefon", phone="  \t"),
            make_row(name="Brak telefonu", phone=None),
            make_row(name="Z telefonem", phone="+48 500 000 001"),
        ]
    )

    # Act
    page = await search(sessionmaker, CompanyFilter(has_phone=False))

    # Assert
    assert names(page) == {"Pusty telefon", "Brak telefonu"}


async def test_page_reports_the_total_while_returning_only_the_requested_slice(
    store: Store, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    # Arrange
    await store([make_row(name=f"Firma {number}") for number in range(7)])

    # Act
    page = await search(sessionmaker, CompanyFilter(limit=3, offset=6))

    # Assert
    assert page.total == 7
    assert len(page.items) == 1


@pytest.mark.parametrize(
    "criteria",
    [
        ProfileCriteria(),
        ProfileCriteria(pkd=["46"], voivodeship=["małopolskie"]),
        ProfileCriteria(pkd=["4611Z", "73"], legal_form=["sp_zoo", "sj"]),
        ProfileCriteria(age_from_days=30, age_to_days=365),
        ProfileCriteria(voivodeship=["śląskie", "pomorskie"], include_pre_start=True),
    ],
    ids=["pusty", "branza-i-region", "pkd-i-forma", "wiek", "przyszle-starty"],
)
async def test_sql_query_returns_exactly_the_companies_the_python_rule_accepts(
    store: Store,
    sessionmaker: async_sessionmaker[AsyncSession],
    criteria: ProfileCriteria,
) -> None:
    # Arrange
    companies = generate()
    expected = {
        row.name for row in companies if evaluate(facts_of(row), criteria, REFERENCE_DATE).passed
    }
    await store(companies)

    # Act
    page = await search(
        sessionmaker, filter_for(criteria, reference_date=REFERENCE_DATE, limit=500)
    )

    # Assert
    assert names(page) == expected
