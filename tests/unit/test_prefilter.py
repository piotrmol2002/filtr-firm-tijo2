from datetime import date, timedelta

from filtr_firm.domain.company import LegalForm
from filtr_firm.domain.criteria import ProfileCriteria
from filtr_firm.domain.prefilter import (
    REASON_LEGAL_FORM,
    REASON_NO_EVENT_DATE,
    REASON_NO_REGION,
    REASON_PKD,
    REASON_PRE_START,
    REASON_TOO_OLD,
    REASON_TOO_YOUNG,
    REASON_VOIVODESHIP,
    evaluate,
    filter_for,
)
from tests.builders import REFERENCE_DATE, make_facts


def test_company_meeting_every_rule_passes_without_reasons() -> None:
    # Arrange
    facts = make_facts(pkd_main="6210B", voivodeship="małopolskie", legal_form=LegalForm.JDG)
    criteria = ProfileCriteria(
        pkd=["62"], voivodeship=["małopolskie"], legal_form=[LegalForm.JDG], age_to_days=90
    )

    # Act
    verdict = evaluate(facts, criteria, REFERENCE_DATE)

    # Assert
    assert verdict.passed is True
    assert verdict.reasons == ()


def test_empty_profile_passes_a_company_with_no_optional_data() -> None:
    # Arrange
    facts = make_facts(voivodeship=None, city=None, pkd_main=None, event_date=None)

    # Act
    verdict = evaluate(facts, ProfileCriteria(), REFERENCE_DATE)

    # Assert
    assert verdict.passed is True


def test_every_rejection_reason_is_collected_not_only_the_first() -> None:
    # Arrange
    facts = make_facts(pkd_main="4711Z", voivodeship="pomorskie", legal_form=LegalForm.JDG)
    criteria = ProfileCriteria(
        pkd=["62"], voivodeship=["małopolskie"], legal_form=[LegalForm.SP_ZOO]
    )

    # Act
    verdict = evaluate(facts, criteria, REFERENCE_DATE)

    # Assert
    assert verdict.passed is False
    assert verdict.reasons == (REASON_PKD, REASON_VOIVODESHIP, REASON_LEGAL_FORM)


def test_upper_case_region_from_krs_matches_the_profile_region() -> None:
    # Arrange
    facts = make_facts(voivodeship="MAŁOPOLSKIE")
    criteria = ProfileCriteria(voivodeship=["małopolskie"])

    # Act
    verdict = evaluate(facts, criteria, REFERENCE_DATE)

    # Assert
    assert verdict.passed is True


def test_company_without_a_region_is_rejected_when_the_profile_names_regions() -> None:
    # Arrange
    facts = make_facts(voivodeship=None)
    criteria = ProfileCriteria(voivodeship=["małopolskie"])

    # Act
    verdict = evaluate(facts, criteria, REFERENCE_DATE)

    # Assert
    assert verdict.reasons == (REASON_NO_REGION,)


def test_company_starting_in_the_future_is_rejected_by_default() -> None:
    # Arrange
    facts = make_facts(event_date=REFERENCE_DATE + timedelta(days=10))

    # Act
    verdict = evaluate(facts, ProfileCriteria(), REFERENCE_DATE)

    # Assert
    assert verdict.reasons == (REASON_PRE_START,)


def test_company_starting_in_the_future_passes_when_the_profile_allows_it() -> None:
    # Arrange
    facts = make_facts(event_date=REFERENCE_DATE + timedelta(days=10))
    criteria = ProfileCriteria(include_pre_start=True)

    # Act
    verdict = evaluate(facts, criteria, REFERENCE_DATE)

    # Assert
    assert verdict.passed is True


def test_company_younger_than_the_minimum_age_is_too_young() -> None:
    # Arrange
    facts = make_facts(event_date=REFERENCE_DATE - timedelta(days=29))
    criteria = ProfileCriteria(age_from_days=30)

    # Act
    verdict = evaluate(facts, criteria, REFERENCE_DATE)

    # Assert
    assert verdict.reasons == (REASON_TOO_YOUNG,)


def test_company_older_than_the_maximum_age_is_too_old() -> None:
    # Arrange
    facts = make_facts(event_date=REFERENCE_DATE - timedelta(days=91))
    criteria = ProfileCriteria(age_to_days=90)

    # Act
    verdict = evaluate(facts, criteria, REFERENCE_DATE)

    # Assert
    assert verdict.reasons == (REASON_TOO_OLD,)


def test_age_bounds_are_inclusive() -> None:
    # Arrange
    criteria = ProfileCriteria(age_from_days=30, age_to_days=90)
    youngest = make_facts(event_date=REFERENCE_DATE - timedelta(days=30))
    oldest = make_facts(event_date=REFERENCE_DATE - timedelta(days=90))

    # Act
    verdicts = [evaluate(facts, criteria, REFERENCE_DATE) for facts in (youngest, oldest)]

    # Assert
    assert all(verdict.passed for verdict in verdicts)


def test_company_without_a_start_date_is_rejected_when_the_profile_bounds_age() -> None:
    # Arrange
    facts = make_facts(event_date=None)
    criteria = ProfileCriteria(age_to_days=90)

    # Act
    verdict = evaluate(facts, criteria, REFERENCE_DATE)

    # Assert
    assert verdict.reasons == (REASON_NO_EVENT_DATE,)


def test_filter_for_turns_age_bounds_into_an_inverted_date_window() -> None:
    # Arrange
    criteria = ProfileCriteria(age_from_days=30, age_to_days=90)

    # Act
    query = filter_for(criteria, reference_date=REFERENCE_DATE)

    # Assert
    assert query.start_from == date(2026, 7, 3)
    assert query.start_to == date(2026, 9, 1)
    assert query.include_undated is False


def test_filter_for_without_age_bounds_keeps_undated_companies_and_stops_at_today() -> None:
    # Arrange
    criteria = ProfileCriteria()

    # Act
    query = filter_for(criteria, reference_date=REFERENCE_DATE)

    # Assert
    assert query.start_from is None
    assert query.start_to == REFERENCE_DATE
    assert query.include_undated is True


def test_filter_for_drops_the_upper_date_bound_when_future_starts_are_allowed() -> None:
    # Arrange
    criteria = ProfileCriteria(include_pre_start=True)

    # Act
    query = filter_for(criteria, reference_date=REFERENCE_DATE)

    # Assert
    assert query.start_to is None
