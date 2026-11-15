import pytest

from filtr_firm.domain.pkd import code_matches, matches_any, normalise_code


def test_normalise_code_strips_whitespace_and_uppercases_the_letter() -> None:
    # Arrange
    raw = " 6210b "

    # Act
    code = normalise_code(raw)

    # Assert
    assert code == "6210B"


@pytest.mark.parametrize("raw", ["6", "62101", "AB", "6210BB", "62.10", ""])
def test_normalise_code_rejects_a_value_that_is_not_a_pkd_code(raw: str) -> None:
    # Arrange
    expected_message = "is not a PKD code"

    # Act / Assert
    with pytest.raises(ValueError, match=expected_message):
        normalise_code(raw)


def test_profile_division_matches_a_company_subclass() -> None:
    # Arrange
    profile_code, company_code = "62", "6210B"

    # Act
    matched = code_matches(profile_code, company_code)

    # Assert
    assert matched is True


def test_company_division_from_krs_matches_a_profile_subclass() -> None:
    # Arrange
    profile_code, company_code = "4611Z", "46"

    # Act
    matched = code_matches(profile_code, company_code)

    # Assert
    assert matched is True


def test_codes_from_different_industries_do_not_match() -> None:
    # Arrange
    profile_code, company_code = "62", "6310Z"

    # Act
    matched = code_matches(profile_code, company_code)

    # Assert
    assert matched is False


def test_empty_profile_accepts_every_industry() -> None:
    # Arrange
    profile_codes: tuple[str, ...] = ()

    # Act
    matched = matches_any(profile_codes, ("4711Z",))

    # Assert
    assert matched is True


def test_company_without_any_code_does_not_satisfy_a_profile() -> None:
    # Arrange
    company_codes = (None, "")

    # Act
    matched = matches_any(("62",), company_codes)

    # Assert
    assert matched is False
