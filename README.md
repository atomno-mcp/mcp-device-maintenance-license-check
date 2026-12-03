<!-- mcp-name: io.github.atomno-mcp/mcp-device-maintenance-license-check -->
# Проверка лицензий на техническое обслуживание медицинских изделий

[![PyPI](https://img.shields.io/pypi/v/atomno-mcp-device-maintenance-license-check)](https://pypi.org/project/atomno-mcp-device-maintenance-license-check/)
[![CI](https://github.com/atomno-mcp/mcp-device-maintenance-license-check/actions/workflows/ci.yml/badge.svg)](https://github.com/atomno-mcp/mcp-device-maintenance-license-check/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Сверяет подрядчиков по ИНН и номеру лицензии в двух выпусках открытого реестра Росздравнадзора. Показывает изменения лицензий и адресов деятельности и проверяет точные последовательности работ, указанные пользователем.

## Подключение

Создайте ключ `atn_…` с доступом к услуге в [кабинете ATOMNO API](https://cabinet.atomno-api.ru/) или в [кабинете ATOMNO Data](https://cabinet.atomno-data.ru/). Передайте ключ только через окружение процесса MCP. Для ключа ATOMNO Data задайте адрес его кабинета через `MCP_DEVICE_MAINTENANCE_LICENSE_CHECK_BASE_URL`.

Установка из PyPI требует Python 3.11 или выше.

```bash
pip install atomno-mcp-device-maintenance-license-check
atomno-mcp-device-maintenance-license-check --help
```

Cursor использует `.cursor/mcp.json`, Claude Desktop — `claude_desktop_config.json`. Укажите в локальном файле ваш ключ вместо значения `ВАШ_КЛЮЧ_АТОМНО`. Для команды `uvx` нужен установленный uv. Если пакет установлен через pip, укажите `atomno-mcp-device-maintenance-license-check` в поле `command` и уберите `args`.

```json
{
  "mcpServers": {
    "mcp-device-maintenance-license-check": {
      "command": "uvx",
      "args": [
        "atomno-mcp-device-maintenance-license-check"
      ],
      "env": {
        "MCP_DEVICE_MAINTENANCE_LICENSE_CHECK_API_KEY": "ВАШ_КЛЮЧ_АТОМНО"
      }
    }
  }
}
```

| Переменная | Назначение |
| --- | --- |
| `MCP_DEVICE_MAINTENANCE_LICENSE_CHECK_API_KEY` | Ключ выбранного кабинета с правом на услугу. Нужен для сверки. |
| `MCP_DEVICE_MAINTENANCE_LICENSE_CHECK_BASE_URL` | По умолчанию `https://cabinet.atomno-api.ru`. Для ключа ATOMNO Data используйте `https://cabinet.atomno-data.ru`. Loopback-адрес допускается для тестов. |
| `MCP_DEVICE_MAINTENANCE_LICENSE_CHECK_LOG_LEVEL` | По умолчанию `INFO`. Параметр `--log-level` имеет приоритет. |

Транспорт по умолчанию — stdio. Для локального Streamable HTTP запустите `atomno-mcp-device-maintenance-license-check --transport http` и подключите клиент к `http://127.0.0.1:8000/mcp`. Для SSE используйте `--transport sse` и `http://127.0.0.1:8000/sse`. Сетевые транспорты слушают только loopback, поскольку вызовы используют права ключа из окружения процесса.

## Инструменты

| Имя | Что возвращает |
| --- | --- |
| `describe_contract` | Поддерживаемые версии, источник, поля контракта и ограничения. Запрос не обращается к API и не расходует квоту. |
| `compare_device_maintenance_licenses` | Сверяет до 50 подрядчиков, возвращает буквальные записи лицензий и адресов, сравнение работ и очередь ручной проверки. |

Пример с публичной записью реестра по номеру лицензии и двумя последовательными строками работ. Передайте в `compare_device_maintenance_licenses` следующие аргументы.

```json
{
  "request": {
    "schema_version": "maintenance-license-request/v1",
    "before_version": "20261018",
    "after_version": "20261025",
    "contractors": [
      {
        "internal_id": "example-contractor",
        "inn": "9729304250",
        "license_number": "Л016-00110-77/00145592",
        "requirements": [
          {
            "requirement_id": "example-in-vitro",
            "work_sequence": [
              "Техническое обслуживание следующих групп медицинских изделий (кроме программного обеспечения, являющегося медицинским изделием) класса 2а потенциального риска применения",
              "медицинские изделия для in vitro диагностики"
            ]
          }
        ]
      }
    ]
  }
}
```

## Учёт и повтор

Каждый вызов сверки отправляет один запрос в API. API проверяет доступ к услуге и учитывает успешный новый запрос по квоте ключа. При ошибке MCP возвращает причину, а при неопределённом исходе сообщает ключ повтора. Чтобы повторить ту же операцию без повторного списания, передайте прежний `idempotency_key` в аргументах инструмента и сохраните тот же ключ API, адрес кабинета и тело `request`. Для новой операции используйте новый UUIDv4 в нижнем регистре или оставьте поле пустым. Период хранения результата определяется API. Клиент не повторяет запросы автоматически.

## Источник и границы

В `describe_contract` приведён пример пары выпусков `20261018` и `20261025` набора 42. Передайте ID обоих выпусков в формате `YYYYMMDD` в хронологическом порядке. Доступность выпусков определяет API. Список принятых выпусков запрашивайте через `list_sector_source_versions` для `device-maintenance-license-check` в общем удалённом MCP, если инструмент доступен по вашему ключу.

Названия работ сравниваются буквально и по порядку. Адресное условие относится к адресу деятельности в реестре. Отсутствие совпадения означает отсутствие искомой записи или текста в выбранных выпусках. Для договора отдельно проверьте текущий статус лицензии, применимость работ к оборудованию и юридический допуск.

[Открытый реестр лицензий Росздравнадзора на техническое обслуживание медицинских изделий, набор 42](https://roszdravnadzor.gov.ru/opendata/7710537160-md_licenses).

Код клиента распространяется под [лицензией MIT](LICENSE). Условия использования данных указаны в `rights` ответа API.
