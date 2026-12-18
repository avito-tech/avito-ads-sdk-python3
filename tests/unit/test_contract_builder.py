"""Тесты конструктора договоров."""

from __future__ import annotations

import pytest

from avito_ads import ContractBuilder
from avito_ads.enums import ContractCounterpartyType
from avito_ads.exceptions import ValidationError


def test_valid_service_contract():
    body = (
        ContractBuilder.service()
        .advertiser(987)
        .counterparty_type(ContractCounterpartyType.DIRECT_WITH_ADVERTISER)
        .subject("distribution")
        .reporting_required(True)
        .date("2025-01-01")
        .number("A-1")
        .intermediary({"inn": "7712345678"})
        .build()
    )
    assert body["type"] == "service"
    assert body["description"] == "direct_with_advertiser"
    assert body["number"] == "A-1"
    assert "intermediary" in body


def test_valid_external_contract():
    body = (
        ContractBuilder.external("EXT-1")
        .advertiser(1)
        .counterparty_type("advertiser_intermediary")
        .intermediary({"inn": "1"})
        .build()
    )
    assert body["type"] == "external"
    assert body["cid"] == "EXT-1"


def test_additional_agreement_with_parent_id():
    body = (
        ContractBuilder.intermediary_contract()
        .advertiser(1)
        .counterparty_type("direct_with_advertiser")
        .subject("mediation")
        .object("commercial")
        .reporting_required(True)
        .funds_allocation_to_principal(True)
        .date("2025-03-01")
        .number("DS-1")
        .parent_id(100)
        .build()
    )
    assert body["parentId"] == 100
    assert "intermediary" not in body


def test_service_missing_date_raises():
    with pytest.raises(ValidationError):
        (
            ContractBuilder.service()
            .advertiser(1)
            .counterparty_type("direct_with_advertiser")
            .subject("distribution")
            .reporting_required(True)
            .number("A-1")
            .intermediary({"inn": "1"})
            .build()
        )


def test_external_with_parent_id_raises():
    with pytest.raises(ValidationError):
        (
            ContractBuilder.external("EXT-1")
            .advertiser(1)
            .counterparty_type("advertiser_intermediary")
            .parent_id(5)
            .build()
        )


def test_intermediary_missing_object_raises():
    with pytest.raises(ValidationError):
        (
            ContractBuilder.intermediary_contract()
            .advertiser(1)
            .counterparty_type("direct_with_advertiser")
            .subject("mediation")
            .reporting_required(True)
            .date("2025-01-01")
            .number("N-1")
            .intermediary({"inn": "1"})
            .build()
        )


def test_parent_id_with_intermediary_raises():
    with pytest.raises(ValidationError):
        (
            ContractBuilder.intermediary_contract()
            .advertiser(1)
            .counterparty_type("direct_with_advertiser")
            .subject("mediation")
            .object("commercial")
            .reporting_required(True)
            .funds_allocation_to_principal(False)
            .date("2025-01-01")
            .number("N-1")
            .parent_id(7)
            .intermediary({"inn": "1"})
            .build()
        )


def test_missing_intermediary_without_parent_raises():
    with pytest.raises(ValidationError):
        (
            ContractBuilder.service()
            .advertiser(1)
            .counterparty_type("direct_with_advertiser")
            .subject("distribution")
            .reporting_required(True)
            .date("2025-01-01")
            .number("A-1")
            .build()
        )


def test_invalid_enum_value_raises():
    with pytest.raises(ValidationError):
        ContractBuilder.create().subject("bad-subject")


@pytest.mark.parametrize(
    "builder",
    [
        lambda: ContractBuilder.service().subject("distribution"),
        lambda: ContractBuilder.intermediary_contract().subject("mediation").object("commercial"),
    ],
)
def test_flags_are_optional_and_omitted(builder):
    body = (
        builder()
        .advertiser(1)
        .counterparty_type("direct_with_advertiser")
        .date("2025-01-01")
        .number("N-1")
        .intermediary({"inn": "1"})
        .build()
    )
    assert "isReportingRequired" not in body
    assert "isFundsAllocationToPrincipal" not in body


def test_explicit_flags_are_sent_as_is():
    body = (
        ContractBuilder.intermediary_contract()
        .advertiser(1)
        .counterparty_type("direct_with_advertiser")
        .subject("mediation")
        .object("commercial")
        .reporting_required(False)
        .funds_allocation_to_principal(True)
        .date("2025-01-01")
        .number("N-1")
        .intermediary({"inn": "1"})
        .build()
    )
    assert body["isReportingRequired"] is False
    assert body["isFundsAllocationToPrincipal"] is True


# --- Правила по типу (таблица «Что обязательно по типу», 1.8.0) -------------


def _service():
    return (
        ContractBuilder.service()
        .advertiser(1)
        .counterparty_type("direct_with_advertiser")
        .subject("distribution")
        .date("2025-01-01")
        .intermediary({"inn": "1"})
    )


def _intermediary():
    return (
        ContractBuilder.intermediary_contract()
        .advertiser(1)
        .counterparty_type("direct_with_advertiser")
        .subject("mediation")
        .object("commercial")
        .date("2025-01-01")
        .intermediary({"inn": "1"})
    )


def _external():
    return (
        ContractBuilder.external("EXT-1")
        .advertiser(1)
        .counterparty_type("advertiser_intermediary")
        .intermediary({"inn": "1"})
    )


@pytest.mark.parametrize("builder", [_service, _intermediary])
def test_number_is_optional_for_service_and_intermediary(builder):
    body = builder().build()
    assert "number" not in body

    body = builder().number("N-1").build()
    assert body["number"] == "N-1"


def test_number_is_optional_for_additional_agreement():
    body = (
        ContractBuilder.service()
        .advertiser(1)
        .counterparty_type("direct_with_advertiser")
        .subject("distribution")
        .date("2025-01-01")
        .parent_id(100)
        .build()
    )
    assert body["parentId"] == 100
    assert "number" not in body


@pytest.mark.parametrize(
    ("builder", "missing", "message"),
    [
        (lambda: ContractBuilder.service(), "subject", "service обязателен subject"),
        (lambda: ContractBuilder.service().subject("distribution"), "date",
         "service обязателен date"),
        (lambda: ContractBuilder.intermediary_contract(), "subject",
         "intermediary обязателен subject"),
        (lambda: ContractBuilder.intermediary_contract().subject("mediation"), "object",
         "intermediary обязателен object"),
        (lambda: ContractBuilder.intermediary_contract().subject("mediation").object("commercial"),
         "date", "intermediary обязателен date"),
        (lambda: ContractBuilder.create().type("external"), "cid", r"\(external\) обязателен cid"),
    ],
)
def test_required_fields_by_type(builder, missing, message):
    with pytest.raises(ValidationError, match=message):
        (
            builder()
            .advertiser(1)
            .counterparty_type("direct_with_advertiser")
            .intermediary({"inn": "1"})
            .build()
        )


@pytest.mark.parametrize("builder", [_service, _intermediary])
def test_cid_is_forbidden_for_service_and_intermediary(builder):
    with pytest.raises(ValidationError, match="нельзя передавать cid"):
        builder().cid("EXT-1").build()


@pytest.mark.parametrize(
    ("setter", "field"),
    [
        (lambda b: b.parent_id(5), "parentId"),
        (lambda b: b.number("N-1"), "number"),
        (lambda b: b.subject("distribution"), "subject"),
        (lambda b: b.object("commercial"), "object"),
    ],
)
def test_external_forbidden_fields(setter, field):
    with pytest.raises(ValidationError, match=rf"\(external\) нельзя передавать {field}\."):
        setter(_external()).build()


def test_external_date_is_allowed():
    body = _external().date("2025-01-01").build()
    assert body == {
        "type": "external",
        "cid": "EXT-1",
        "advertiserId": 1,
        "description": "advertiser_intermediary",
        "intermediary": {"inn": "1"},
        "date": "2025-01-01",
    }
