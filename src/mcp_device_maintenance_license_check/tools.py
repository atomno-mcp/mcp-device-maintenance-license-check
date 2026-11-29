"""Инструменты MCP для сервиса ATOMNO."""

from fastmcp import Context
from fastmcp.tools import ToolResult

from .client import QUERY_PATH, DeliveryClient
from .config import ENV_PREFIX, MAX_REQUEST_BYTES
from .schemas import (
    AFTER_VERSION,
    BEFORE_VERSION,
    DATASET_URL,
    REQUEST_SCHEMA_VERSION,
    RESPONSE_SCHEMA_VERSION,
    ContractDescription,
    IdempotencyKey,
    QueryRequest,
    SourceReference,
)


async def describe_contract() -> ContractDescription:
    """Показать версии, источник и ограничения. Запрос к API и списание не выполняются."""
    return ContractDescription(
        path=QUERY_PATH,
        request_schema_version=REQUEST_SCHEMA_VERSION,
        response_schema_version=RESPONSE_SCHEMA_VERSION,
        before_version=BEFORE_VERSION,
        after_version=AFTER_VERSION,
        max_request_bytes=MAX_REQUEST_BYTES,
        api_key_env=f"{ENV_PREFIX}_API_KEY",
        source=SourceReference(
            name="Росздравнадзор, открытый реестр лицензий на техническое обслуживание медицинских изделий, набор 42",
            url=DATASET_URL,
        ),
        limits=[
            "От 1 до 50 подрядчиков с уникальными идентификаторами, от 1 до 12 условий на подрядчика.",
            "От 1 до 8 текстов работ на условие. Сравнивается точный исходный текст в заданном порядке.",
            "Необязательные адресные условия проверяются по адресу деятельности и коду ФИАС в реестре.",
            "Выпуски зафиксированы. Результат включает найденные лицензии, адресные ветви и места в выгрузке.",
            "Наличие текста не подтверждает допуск к работам, текущую действительность лицензии или применимость к оборудованию.",
        ],
    )


async def compare_device_maintenance_licenses(
    request: QueryRequest, ctx: Context, idempotency_key: IdempotencyKey | None = None
) -> ToolResult:
    """Сверить лицензии, адреса деятельности и точные тексты работ подрядчиков в двух выпусках реестра. Успешный новый запрос учитывается по ключу."""
    client: DeliveryClient = ctx.lifespan_context["client"]
    result = await client.query(request, idempotency_key)
    return ToolResult(structured_content=result.model_dump(mode="json", exclude_unset=True))
