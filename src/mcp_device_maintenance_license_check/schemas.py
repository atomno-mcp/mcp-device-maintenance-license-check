"""Типы запроса, ответа API и справки MCP."""

from datetime import date
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.json_schema import SkipJsonSchema

IdempotencyKey = Annotated[
    str,
    Field(
        strict=True,
        pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
        description="Канонический UUIDv4 в нижнем регистре для повтора той же операции.",
    ),
]


class WireModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class DeliveryError(WireModel):
    schema_version: Literal["delivery-error/v1"]
    status: Literal["error"]
    code: str


class SourceReference(WireModel):
    name: str
    url: str


class ContractDescription(WireModel):
    method: Literal["POST"] = "POST"
    path: str
    request_schema_version: str
    response_schema_version: str
    before_version: str
    after_version: str
    max_request_bytes: int
    api_key_env: str
    source: SourceReference
    limits: list[str]


class AccountedResponse(WireModel):
    limitations: list[str]
    authorization_verified: Literal[True]
    billing_verified: Literal[True]

    @field_validator("authorization_verified", "billing_verified", mode="before")
    @classmethod
    def require_true(cls, value: object) -> object:
        if value is not True:
            raise ValueError("API не подтвердил авторизацию или учёт операции.")
        return value


BEFORE_VERSION = "20261018"
AFTER_VERSION = "20261025"
REQUEST_SCHEMA_VERSION = "maintenance-license-request/v1"
RESPONSE_SCHEMA_VERSION = "maintenance-license-result/v1"
DATASET_URL = "https://roszdravnadzor.gov.ru/opendata/7710537160-md_licenses"
MAX_CONTRACTORS = 50
MAX_REQUIREMENTS = 12
MAX_WORK_ITEMS = 8


def _check_snapshot_date(value: str) -> str:
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError("Укажите существующую календарную дату выпуска в формате YYYYMMDD.") from None
    return value


SnapshotVersion = Annotated[str, Field(pattern=r"^[0-9]{8}$"), AfterValidator(_check_snapshot_date)]
RowId = Annotated[str, Field(min_length=1, max_length=128)]
AddressText = Annotated[str, Field(min_length=1, max_length=2048)]
LicenseNumber = Annotated[str, Field(min_length=1, max_length=256)]
WorkText = Annotated[str, Field(min_length=1, max_length=4096)]
Inn = Annotated[
    str,
    Field(pattern=r"^(?:[0-9]{10}|[0-9]{12})$", description="ИНН подрядчика из 10 или 12 цифр."),
]


def check_text(value: str) -> None:
    if value != value.strip() or any(ord(character) < 32 for character in value):
        raise ValueError("Укажите текст без начальных и конечных пробелов и управляющих символов.")


class Requirement(WireModel):
    """Точная последовательность текстов работ и необязательные адресные условия."""

    requirement_id: Annotated[RowId, Field(description="Уникальный ID условия у подрядчика.")]
    work_sequence: Annotated[
        list[WorkText],
        Field(
            min_length=1,
            max_length=MAX_WORK_ITEMS,
            description="Точные тексты работ в требуемом порядке, от 1 до 8 строк.",
        ),
    ]
    activity_address: Annotated[
        AddressText | SkipJsonSchema[None],
        Field(description="Точный адрес деятельности из реестра, если его нужно сверить."),
    ] = None
    code_fias: Annotated[
        AddressText | SkipJsonSchema[None],
        Field(description="Код ФИАС адреса деятельности, если его нужно сверить."),
    ] = None

    @field_validator("requirement_id", "activity_address", "code_fias")
    @classmethod
    def validate_text(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Опустите необязательное поле, если значение неизвестно.")
        check_text(value)
        return value

    @field_validator("work_sequence")
    @classmethod
    def validate_sequence(cls, sequence: list[str]) -> list[str]:
        for item in sequence:
            check_text(item)
        return sequence


class Contractor(WireModel):
    """Подрядчик и условия работ для сверки с реестром."""

    internal_id: Annotated[RowId, Field(description="Уникальный ID подрядчика в вашем списке.")]
    inn: Inn
    requirements: Annotated[
        list[Requirement],
        Field(min_length=1, max_length=MAX_REQUIREMENTS, description="От 1 до 12 условий работ."),
    ]
    license_number: Annotated[
        LicenseNumber | SkipJsonSchema[None],
        Field(description="Точный номер для выбора лицензии подрядчика. Поле можно опустить."),
    ] = None

    @field_validator("internal_id", "license_number")
    @classmethod
    def validate_text(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Опустите license_number, если номер лицензии неизвестен.")
        check_text(value)
        return value

    @field_validator("requirements")
    @classmethod
    def check_unique_ids(cls, requirements: list[Requirement]) -> list[Requirement]:
        if len({item.requirement_id for item in requirements}) != len(requirements):
            raise ValueError("Условия одного подрядчика должны иметь разные requirement_id.")
        return requirements


class QueryRequest(WireModel):
    """Тело запроса услуги сверки лицензий."""

    schema_version: Annotated[
        Literal["maintenance-license-request/v1"], Field(description="Версия формата запроса.")
    ]
    before_version: Annotated[
        SnapshotVersion, Field(description="ID раннего выпуска Росздравнадзора в формате YYYYMMDD.")
    ]
    after_version: Annotated[
        SnapshotVersion,
        Field(description="ID позднего выпуска Росздравнадзора в формате YYYYMMDD."),
    ]
    contractors: Annotated[
        list[Contractor],
        Field(
            min_length=1,
            max_length=MAX_CONTRACTORS,
            description="От 1 до 50 подрядчиков, у каждого свой internal_id.",
        ),
    ]

    @model_validator(mode="after")
    def check_versions(self) -> "QueryRequest":
        if self.before_version >= self.after_version:
            raise ValueError("before_version должна предшествовать after_version.")
        return self

    @field_validator("contractors")
    @classmethod
    def check_unique_ids(cls, contractors: list[Contractor]) -> list[Contractor]:
        if len({item.internal_id for item in contractors}) != len(contractors):
            raise ValueError("У подрядчиков должны быть разные internal_id.")
        return contractors


class SourceSnapshot(WireModel):
    version: str
    url: str
    retrieved_at: str
    bytes: int
    sha256: str
    xml_sha256: str
    xml_bytes: int
    complete: bool
    http_status: int
    metrics: dict[str, int]


class SourceSnapshots(WireModel):
    before_version: SourceSnapshot
    after_version: SourceSnapshot


class LicenseLocator(WireModel):
    license_ordinal_1based: int
    xml_sha256: str
    xpath: str


class AddressLocator(WireModel):
    work_index_base: int
    xml_sha256: str
    xpath: str


class AddressTextFields(WireModel):
    address: str
    city: str
    code_fias: str
    index: str
    region: str
    street: str
    works: list[str]


class AddressBranch(AddressTextFields):
    content_sha256: str
    source_locator: AddressLocator


class LicenseRecord(WireModel):
    abbreviated_name_licensee: str
    activity_addresses: list[AddressBranch]
    activity_type: str
    address: str
    address_region: str
    brand_name_licensee: str
    content_sha256: str
    current_active_or_legal_admission: None
    date: str
    date_duplicate: str
    date_order: str
    date_register: str
    date_reissuing: str
    date_termination: str
    form: str
    full_name_licensee: str
    information: str
    information_cancellation: str
    information_regulations: str
    information_reissuing: str
    information_suspension_resumption: str
    inn: str
    name: str
    number: str
    number_duplicate: str
    number_orders: str
    ogrn: str
    source_locator: LicenseLocator
    termination: str


class FieldChange(WireModel):
    field: str
    before: str
    after: str


class LicenseContentDifference(WireModel):
    state: Literal["changed_source_content", "unchanged_source_content"]
    fields: list[FieldChange]
    added_exact_address_branches: list[AddressBranch]
    absent_exact_address_branches: list[AddressBranch]
    meaning_of_branch_difference: str
    successor_or_reason: None


class LicenseCountDifference(WireModel):
    state: Literal[
        "not_found_in_selected_complete_releases",
        "only_after",
        "absent_in_after",
        "ambiguous_license_identity",
    ]
    before_count: int
    after_count: int
    successor_or_reason: None


class LicenseIdentityDifference(WireModel):
    state: Literal["different_license_identity_not_automatic_successor"]
    successor_or_reason: None


LicenseDifference = Annotated[
    LicenseContentDifference | LicenseCountDifference | LicenseIdentityDifference,
    Field(discriminator="state"),
]
SelectorStatus = Literal[
    "not_requested", "unknown_source_value", "equal_literal", "different_literal"
]


class AddressSelectors(WireModel):
    activity_address: SelectorStatus
    code_fias: SelectorStatus


class WorkSequenceComparison(WireModel):
    requirement_id: str
    exact_ordered_text_sequence_found: bool
    matching_work_indices_1based: list[list[int]]
    address_selectors: AddressSelectors
    equipment_compatibility_or_legal_admission: None
    source_locator: AddressLocator


class AddressWorkComparison(WireModel):
    address: AddressTextFields
    source_locator: AddressLocator
    requirements: list[WorkSequenceComparison]


class LicenseWorkComparison(WireModel):
    license_number: str
    license_locator: LicenseLocator
    address_branches: list[AddressWorkComparison]


class ManualReviewItem(WireModel):
    reason: str
    source_locator: AddressLocator | LicenseLocator | None
    requirement_id: str | None
    what_is_missing: str


class ContractorComparison(WireModel):
    input: Contractor
    before_licenses: list[LicenseRecord]
    after_licenses: list[LicenseRecord]
    differences: LicenseDifference
    work_text_comparisons: list[LicenseWorkComparison]
    manual_review_queue: list[ManualReviewItem]
    manual_review: list[str]
    legal_admission: None
    equipment_classification: None


class SourceRights(WireModel):
    attribution: str
    terms_url: str
    dataset_url: str
    terms: str


class AccountedResult(AccountedResponse):
    schema_version: Literal["maintenance-license-result/v1"]
    status: Literal["ok"]
    sources: SourceSnapshots
    results: list[ContractorComparison]
    rights: SourceRights
