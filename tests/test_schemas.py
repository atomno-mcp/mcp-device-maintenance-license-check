import pytest
from pydantic import ValidationError

from mcp_device_maintenance_license_check.schemas import QueryRequest


def test_invalid_snapshot_order_rejected(body):
    body["before_version"] = body["after_version"]
    with pytest.raises(ValidationError, match="before_version"):
        QueryRequest.model_validate(body)


def test_snapshot_ids_allow_explicit_dates(body):
    assert QueryRequest.model_validate(body).before_version == "20261018"
    requested = {**body, "before_version": "20261122", "after_version": "20261129"}
    request = QueryRequest.model_validate(requested)
    assert (request.before_version, request.after_version) == ("20261122", "20261129")
    assert request.model_dump(exclude_unset=True) == requested


@pytest.mark.parametrize("value", ["2026-11-29", "20261131", 20261129])
def test_invalid_snapshot_id_rejected(body, value):
    body["after_version"] = value
    with pytest.raises(ValidationError, match="after_version"):
        QueryRequest.model_validate(body)


@pytest.mark.parametrize("key", ["contractors", "requirements"])
def test_duplicate_id_rejected(body, key):
    records = body[key] if key == "contractors" else body["contractors"][0][key]
    records.append(records[0].copy())
    with pytest.raises(ValidationError, match=key):
        QueryRequest.model_validate(body)


@pytest.mark.parametrize(
    ("field", "value"),
    [("license_number", None), ("internal_id", " a"), ("inn", "000000000"), ("inn", 1000000000)],
)
def test_invalid_contractor_rejected(body, field, value):
    body["contractors"][0][field] = value
    with pytest.raises(ValidationError, match=field):
        QueryRequest.model_validate(body)


@pytest.mark.parametrize(
    ("field", "value"),
    [("code_fias", None), ("requirement_id", "a\nb"), ("work_sequence", [" "])],
)
def test_invalid_requirement_rejected(body, field, value):
    body["contractors"][0]["requirements"][0][field] = value
    with pytest.raises(ValidationError, match=field):
        QueryRequest.model_validate(body)
