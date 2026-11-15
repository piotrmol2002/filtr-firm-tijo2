from datetime import date

import pytest
from pydantic import ValidationError

from filtr_firm.domain.company import LegalForm
from filtr_firm.domain.company_filter import CompanyFilter
from filtr_firm.domain.criteria import ProfileCriteria


def test_criteria_normalise_regions_and_codes_into_sorted_lowercase_values() -> None:
    # Arrange
    raw = {"voivodeship": [" Śląskie", "MAŁOPOLSKIE"], "pkd": ["6210b", "46"]}

    # Act
    criteria = ProfileCriteria(**raw)

    # Assert
    assert criteria.voivodeship == ("małopolskie", "śląskie")
    assert criteria.pkd == ("46", "6210B")


def test_same_choices_in_a_different_order_give_equal_criteria() -> None:
    # Arrange
    first = ProfileCriteria(legal_form=[LegalForm.SA, LegalForm.JDG], pkd=["62", "46"])

    # Act
    second = ProfileCriteria(legal_form=[LegalForm.JDG, LegalForm.SA], pkd=["46", "62"])

    # Assert
    assert first == second


def test_criteria_reject_an_unknown_voivodeship() -> None:
    # Arrange
    raw = {"voivodeship": ["bawaria"]}

    # Act / Assert
    with pytest.raises(ValidationError, match="not a voivodeship"):
        ProfileCriteria(**raw)


def test_criteria_reject_minimum_age_greater_than_maximum_age() -> None:
    # Arrange
    raw = {"age_from_days": 200, "age_to_days": 100}

    # Act / Assert
    with pytest.raises(ValidationError, match="greater than age_to_days"):
        ProfileCriteria(**raw)


@pytest.mark.parametrize("field", ["age_from_days", "age_to_days"])
@pytest.mark.parametrize("value", [-1, 3651])
def test_criteria_reject_an_age_outside_the_allowed_range(field: str, value: int) -> None:
    # Arrange
    raw = {field: value}

    # Act / Assert
    with pytest.raises(ValidationError):
        ProfileCriteria(**raw)


def test_criteria_reject_an_unknown_field() -> None:
    # Arrange
    raw = {"status": "AKTYWNY"}

    # Act / Assert
    with pytest.raises(ValidationError):
        ProfileCriteria(**raw)


def test_company_filter_rejects_a_date_range_that_ends_before_it_starts() -> None:
    # Arrange
    start_from, start_to = date(2026, 10, 2), date(2026, 10, 1)

    # Act / Assert
    with pytest.raises(ValueError, match="start_from is after start_to"):
        CompanyFilter(start_from=start_from, start_to=start_to)


@pytest.mark.parametrize("limit", [0, 501])
def test_company_filter_rejects_a_page_size_outside_one_to_five_hundred(limit: int) -> None:
    # Arrange
    expected_message = "limit must be between"

    # Act / Assert
    with pytest.raises(ValueError, match=expected_message):
        CompanyFilter(limit=limit)
