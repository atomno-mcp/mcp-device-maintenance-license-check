"""Синтетические данные для проверки ответа реестра лицензий."""

import pytest

from mcp_device_maintenance_license_check.schemas import AFTER_VERSION, BEFORE_VERSION


@pytest.fixture
def body():
    return {
        "schema_version": "maintenance-license-request/v1",
        "before_version": BEFORE_VERSION,
        "after_version": AFTER_VERSION,
        "contractors": [
            {
                "internal_id": "mock-contractor",
                "inn": "0000000000",
                "requirements": [
                    {"requirement_id": "mock-job", "work_sequence": ["Условная работа"]}
                ],
            },
        ],
    }


def source(version):
    return {
        "version": version,
        "url": "https://example.invalid/test-only.zip",
        "retrieved_at": "2026-10-25T12:00:00+00:00",
        "bytes": 1200,
        "sha256": "a" * 64,
        "xml_sha256": "b" * 64,
        "xml_bytes": 2300,
        "complete": True,
        "http_status": 200,
        "metrics": {"license_rows": 1, "activity_address_nodes": 1},
    }


@pytest.fixture
def response(body):
    license_locator = {
        "license_ordinal_1based": 1,
        "xpath": "/licenses_list/licenses[1]",
        "xml_sha256": "b" * 64,
    }
    address_locator = {
        "work_index_base": 1,
        "xml_sha256": "b" * 64,
        "xpath": "/licenses_list/licenses[1]/work_address_list[1]/address_place[1]",
    }
    address = {
        "address": "Условный адрес",
        "city": "",
        "code_fias": "",
        "index": "",
        "region": "",
        "street": "",
        "works": ["Условная работа"],
    }
    branch = {**address, "source_locator": address_locator, "content_sha256": "c" * 64}
    record = dict.fromkeys(
        (
            "abbreviated_name_licensee",
            "activity_type",
            "address",
            "address_region",
            "brand_name_licensee",
            "date",
            "date_duplicate",
            "date_order",
            "date_register",
            "date_reissuing",
            "date_termination",
            "form",
            "full_name_licensee",
            "information",
            "information_cancellation",
            "information_regulations",
            "information_reissuing",
            "information_suspension_resumption",
            "name",
            "number_duplicate",
            "number_orders",
            "ogrn",
            "termination",
        ),
        "",
    )
    record.update(
        source_locator=license_locator,
        content_sha256="d" * 64,
        number="TEST",
        inn="0000000000",
        current_active_or_legal_admission=None,
        activity_addresses=[branch],
    )
    match = {
        "requirement_id": "mock-job",
        "exact_ordered_text_sequence_found": True,
        "matching_work_indices_1based": [[1]],
        "address_selectors": {"activity_address": "not_requested", "code_fias": "not_requested"},
        "equipment_compatibility_or_legal_admission": None,
        "source_locator": address_locator,
    }
    return {
        "schema_version": "maintenance-license-result/v1",
        "status": "ok",
        "authorization_verified": True,
        "billing_verified": True,
        "limitations": ["Синтетические данные"],
        "rights": {
            "attribution": "Тест",
            "terms_url": "https://example.invalid",
            "dataset_url": "https://example.invalid",
            "terms": "Пример",
        },
        "sources": {
            "before_version": source(BEFORE_VERSION),
            "after_version": source(AFTER_VERSION),
        },
        "results": [
            {
                "input": body["contractors"][0],
                "before_licenses": [record],
                "after_licenses": [record],
                "differences": {
                    "state": "unchanged_source_content",
                    "fields": [],
                    "added_exact_address_branches": [],
                    "absent_exact_address_branches": [],
                    "meaning_of_branch_difference": "Сравнение",
                    "successor_or_reason": None,
                },
                "work_text_comparisons": [
                    {
                        "license_number": "TEST",
                        "license_locator": license_locator,
                        "address_branches": [
                            {
                                "address": address,
                                "source_locator": address_locator,
                                "requirements": [match],
                            },
                        ],
                    },
                ],
                "manual_review_queue": [
                    {
                        "reason": "source_fias_absent",
                        "source_locator": address_locator,
                        "requirement_id": None,
                        "what_is_missing": "ФИАС",
                    },
                ],
                "manual_review": ["Условная ручная проверка"],
                "legal_admission": None,
                "equipment_classification": None,
            },
        ],
    }


@pytest.fixture
def negative_response(response):
    response["results"][0].update(
        before_licenses=[],
        after_licenses=[],
        work_text_comparisons=[],
        differences={
            "state": "not_found_in_selected_complete_releases",
            "before_count": 0,
            "after_count": 0,
            "successor_or_reason": None,
        },
    )
    return response


@pytest.fixture
def oversized_body(body):
    body["contractors"][0]["requirements"] = [
        {"requirement_id": "oversized", "work_sequence": ["Я" * 4096] * 8},
    ]
    return body
