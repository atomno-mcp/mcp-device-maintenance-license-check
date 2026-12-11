"""Инструменты MCP для сервиса ATOMNO."""

from typing import Annotated, Literal

from fastmcp import Context
from fastmcp.tools import ToolResult
from pydantic import Field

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
    """Показать пример пары выпусков, источник и пределы проверки лицензий.

    Используйте эту справку перед compare_device_maintenance_licenses, чтобы
    подготовить список подрядчиков и условий работ. Справка работает без
    параметров, API-ключа, запроса к API и расхода квоты.
    """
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
            "before_version и after_version в этой справке показывают встроенный пример пары.",
            "Список принятых API выпусков проверяйте через list_sector_source_versions "
            "в общем удалённом MCP, если инструмент доступен по вашему ключу.",
            "Наличие текста не подтверждает допуск к работам, текущую действительность лицензии или применимость к оборудованию.",
        ],
    )


async def compare_device_maintenance_licenses(
    request: Annotated[
        QueryRequest, Field(description="Два выпуска, подрядчики и их условия работ для сверки.")
    ],
    ctx: Context,
    idempotency_key: Annotated[
        IdempotencyKey | None,
        Field(description="UUIDv4 исходной операции для повтора. По умолчанию создаётся новый."),
    ] = None,
    billing_source: Annotated[
        Literal["package"] | None,
        Field(description="Укажите package, если пользователь явно выбрал предоплаченный пакет."),
    ] = None,
) -> ToolResult:
    """Сверить лицензии на техническое обслуживание медизделий для 1–50 подрядчиков.

    Передайте ИНН, при наличии номер лицензии, и точные последовательности текстов
    работ и ID раннего и позднего выпусков в формате YYYYMMDD.
    describe_contract показывает пример пары. Доступность выбранных выпусков определяет API.
    Ответ содержит найденные лицензии, изменения, адреса деятельности, сравнение
    работ и причины ручной проверки. Действительность лицензии, применимость работ
    к оборудованию и юридический допуск проверяют отдельно.

    Требуется API-ключ. Новая успешная операция расходует квоту API. Для получения
    сохранённого результата без нового списания повторите тот же запрос с прежним
    idempotency_key, API-ключом и API-хостом.
    """
    client: DeliveryClient = ctx.lifespan_context["client"]
    result = await client.query(request, idempotency_key, billing_source=billing_source)
    return ToolResult(structured_content=result.model_dump(mode="json", exclude_unset=True))
