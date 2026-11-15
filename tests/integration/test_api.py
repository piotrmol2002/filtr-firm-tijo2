from datetime import date

from httpx import AsyncClient

from filtr_firm.domain.prefilter import REASON_PKD, REASON_PRE_START, REASON_VOIVODESHIP
from tests.integration.rows import Store, make_row


async def test_health_reports_ok(client: AsyncClient) -> None:
    # Arrange
    path = "/health"

    # Act
    response = await client.get(path)

    # Assert
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_home_page_serves_the_polish_user_interface(client: AsyncClient) -> None:
    # Arrange
    path = "/"

    # Act
    response = await client.get(path)

    # Assert
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Profil klienta" in response.text


async def test_evaluate_returns_every_rejection_reason_in_polish(client: AsyncClient) -> None:
    # Arrange
    body = {
        "company": {
            "name": "Sklep Spożywczy 001",
            "source": "ceidg",
            "legal_form": "jdg",
            "voivodeship": "pomorskie",
            "pkd_main": "4711Z",
            "event_date": "2026-11-01",
        },
        "criteria": {"pkd": ["62"], "voivodeship": ["małopolskie"]},
        "reference_date": "2026-10-01",
    }

    # Act
    response = await client.post("/qualification/evaluate", json=body)

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "passed": False,
        "reasons": [REASON_PKD, REASON_VOIVODESHIP, REASON_PRE_START],
    }


async def test_evaluate_rejects_an_invalid_pkd_code_with_422(client: AsyncClient) -> None:
    # Arrange
    body = {
        "company": {"name": "Firma", "source": "ceidg", "legal_form": "jdg"},
        "criteria": {"pkd": ["abc"]},
    }

    # Act
    response = await client.post("/qualification/evaluate", json=body)

    # Assert
    assert response.status_code == 422


async def test_preview_returns_only_companies_matching_the_profile(
    client: AsyncClient, store: Store
) -> None:
    # Arrange
    await store(
        [
            make_row(name="Pasuje", pkd_main="6210B", event_date=date(2026, 8, 1)),
            make_row(name="Inna branża", pkd_main="4711Z", event_date=date(2026, 8, 1)),
            make_row(name="Za stara", pkd_main="6210B", event_date=date(2024, 1, 1)),
        ]
    )
    body = {"criteria": {"pkd": ["62"], "age_to_days": 365}}

    # Act
    response = await client.post("/qualification/preview", json=body)

    # Assert
    assert response.status_code == 200
    page = response.json()
    assert page["total"] == 1
    assert [item["name"] for item in page["items"]] == ["Pasuje"]


async def test_preview_uses_today_when_no_reference_date_is_given(
    client: AsyncClient, store: Store
) -> None:
    # Arrange
    await store(
        [
            make_row(name="Już działa", event_date=date(2026, 9, 30)),
            make_row(name="Startuje jutro", event_date=date(2026, 10, 2)),
        ]
    )

    # Act
    response = await client.post("/qualification/preview", json={"criteria": {}})

    # Assert
    assert [item["name"] for item in response.json()["items"]] == ["Już działa"]


async def test_companies_list_shows_contact_flags_but_never_contact_values(
    client: AsyncClient, store: Store
) -> None:
    # Arrange
    await store([make_row(phone="+48 500 000 001", email=" ")])

    # Act
    response = await client.get("/companies")

    # Assert
    item = response.json()["items"][0]
    assert item["has_phone"] is True
    assert item["has_email"] is False
    assert "phone" not in item
    assert "+48 500 000 001" not in response.text


async def test_companies_filters_by_registry_source(client: AsyncClient, store: Store) -> None:
    # Arrange
    await store(
        [
            make_row(name="Z CEIDG"),
            make_row(name="Z KRS", source="krs", legal_form="sp_zoo"),
        ]
    )

    # Act
    response = await client.get("/companies", params={"source": "krs"})

    # Assert
    assert [item["name"] for item in response.json()["items"]] == ["Z KRS"]


async def test_companies_rejects_a_reversed_date_range_with_a_polish_message(
    client: AsyncClient,
) -> None:
    # Arrange
    params = {"start_from": "2026-10-02", "start_to": "2026-10-01"}

    # Act
    response = await client.get("/companies", params=params)

    # Assert
    assert response.status_code == 422
    assert response.json() == {"detail": "Nieprawidłowe parametry filtra."}


async def test_companies_rejects_a_page_size_above_the_limit(client: AsyncClient) -> None:
    # Arrange
    params = {"limit": 501}

    # Act
    response = await client.get("/companies", params=params)

    # Assert
    assert response.status_code == 422
