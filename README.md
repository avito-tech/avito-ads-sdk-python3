# Avito Ads Python SDK

[![CI](https://github.com/avito-tech/avito-ads-sdk-python3/actions/workflows/ci.yml/badge.svg)](https://github.com/avito-tech/avito-ads-sdk-python3/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Python SDK для API **Авито Реклама** (Avito Ads API).

- [Об Авито Реклама](http://avito.ru/ads)
- [Возможности API Авито Реклама](https://ads-help.avito.com/external/api)
- [Техническая документация API](https://developers.avito.ru/api-catalog/ads/documentation)

Библиотека закрывает все основные методы API: аккаунт и баланс, дочерние аккаунты и переводы средств, рекламодателей, договоры, кампании, группы объявлений, креативы, статистику и управление пользователями. Поддерживаются **два режима работы — синхронный и асинхронный** — с одинаковым набором методов. Транспорт построен на [httpx](https://www.python-httpx.org/), авторизация — OAuth2 `client_credentials` с автоматическим обновлением и кэшированием токена, а также повторными попытками при ошибках `429` и `5xx`.

## Версия SDK и API

Версия SDK = версия публичного API (swagger), под которую он собран. Текущая — **1.8.0**:

```python
import avito_ads

print(avito_ads.__version__)   # "1.8.0" — версия пакета
print(avito_ads.API_VERSION)   # "1.8.0" — версия swagger (info.version в openapi.json)
```

Спецификация лежит в корне репозитория (`openapi.json`); CI проверяет, что версия пакета,
`API_VERSION` и `info.version` совпадают.

## Возможности

- Поддержка **Python 3.8+**.
- **Синхронный (`Client`) и асинхронный (`AsyncClient`) режимы** с идентичным API — разница только в `await` / `async for` / `async with`.
- Установка в любой проект; интеграции с **Django**, **Flask**, **FastAPI** (асинхронная).
- OAuth2 `client_credentials`: автоматическое получение, кэширование и обновление токена.
- Раздельные окружения: **production** и **sandbox** (песочница).
- Автоматические повторы при `429`/`5xx` с экспоненциальной задержкой и учётом заголовка `Retry-After`; однократное обновление токена и повтор при `401`.
- Типизированные модели ответов и типизированные исключения по кодам ошибок.
- Постраничная выборка с удобным перебором всех страниц через генератор (`for`) или async-генератор (`async for`).
- Чтение остатка лимита из заголовка `Api-Point-Balance`.
- Полная типизация (`py.typed`, проверка `mypy --strict`).
- Документация и docstrings на русском языке.

## Требования

- Python >= 3.8
- `httpx >= 0.24, < 1.0`

## Установка

```bash
pip install avito-ads
```

С интеграциями:

```bash
pip install "avito-ads[flask]"     # или [django], [fastapi]
```

## Быстрый старт

```python
from avito_ads import Client, Configuration

config = Configuration.create(
    "ВАШ_CLIENT_ID",
    "ВАШ_CLIENT_SECRET",
    123456789,            # accountID — идентификатор рекламного аккаунта
).production()            # .sandbox() для песочницы

with Client(config) as client:
    # Баланс аккаунта (в рублях)
    balance = client.account.get_balance()
    print(balance.balance, "₽, бонусы:", balance.bonus_balance)
```

`accountID` — это идентификатор аккаунта, к которому привязан токен; он задаётся один раз в конфигурации и подставляется во все запросы автоматически.

## Синхронный и асинхронный режимы

Библиотека предоставляет два клиента с одинаковым набором ресурсов, методов и аргументов: синхронный `Client` и асинхронный `AsyncClient`. Оба создаются из одной и той же `Configuration`.

Синхронный режим:

```python
from avito_ads import Client, Configuration

config = Configuration.create("ID", "SECRET", 123456789).sandbox()
with Client(config) as client:
    balance = client.account.get_balance()
    for campaign in client.campaigns.iterate():
        print(campaign.id, campaign.name)
```

Асинхронный режим — те же вызовы с `await`, перебор через `async for`, клиент как `async with`:

```python
import asyncio
from avito_ads import AsyncClient, Configuration

async def main() -> None:
    config = Configuration.create("ID", "SECRET", 123456789).sandbox()
    async with AsyncClient(config) as client:
        balance = await client.account.get_balance()
        async for campaign in client.campaigns.iterate():
            print(campaign.id, campaign.name)

asyncio.run(main())
```

Оба клиента можно создавать и без менеджера контекста; в этом случае закрывайте их вручную: `client.close()` для синхронного и `await client.aclose()` для асинхронного.

## Конфигурация

Объект `Configuration` неизменяемый: все методы `with_*` и `production`/`sandbox` возвращают новый экземпляр.

```python
config = (
    Configuration.create(client_id, client_secret, account_id)
    .sandbox()                       # или .production()
    .with_timeout(30.0)              # таймаут запроса, сек
    .with_max_retries(4)             # макс. число повторов при 429/5xx
    .with_retry_base_delay(1000)     # базовая задержка повтора, мс
    .with_token_leeway(60)           # запас на досрочное обновление токена, сек
    .with_user_agent("my-app/1.0")   # свой User-Agent; метка SDK дописывается
)
```

При необходимости можно передать готовый HTTP-клиент httpx (например, с прокси, лимитами пула или HTTP/2):

```python
import httpx

# для синхронного Client
config = config.with_http_client(httpx.Client(http2=True))
# для асинхронного AsyncClient
config = config.with_async_client(httpx.AsyncClient(http2=True))
```

### User-Agent

По умолчанию SDK отправляет `User-Agent: avito-ads-sdk-python3/<версия>` — и в запросах к API, и в
запросе токена. По этой метке Авито видит, что запрос пришёл из Python SDK.

Свой `User-Agent` не заменяет метку, а дополняется ею через пробел:

```python
config = config.with_user_agent("my-app/1.0")
print(config.effective_user_agent)   # my-app/1.0 avito-ads-sdk-python3/1.8.0
```

Если в вашем значении метка `avito-ads-sdk-python3/` уже есть (без учёта регистра), второй раз она
не дописывается.

### Окружения

| Окружение | Базовый адрес API |
|---|---|
| `production()` | `https://api.avito.ru/ads/` |
| `sandbox()` | `https://api.avito.ru/ads-sandbox/` |

Эндпоинт получения токена общий для обоих окружений: `https://api.avito.ru/token`.

## Хранение и обновление токена

Токен запрашивается автоматически при первом обращении и переиспользуется до истечения срока. По умолчанию он хранится в памяти процесса. Чтобы переживать перезапуски, реализуйте свой класс хранилища и передайте его:

```python
# синхронный клиент — протокол avito_ads.auth.storage.TokenStorage (get/set/delete)
config = config.with_token_storage(my_storage)

# асинхронный клиент — протокол avito_ads.auth.storage.AsyncTokenStorage
# (async get/set/delete, удобно для асинхронного Redis)
config = config.with_async_token_storage(my_async_storage)
```

## Работа с методами API

Все группы методов доступны как свойства клиента.

### Аккаунт

```python
account = client.account.get()
print(account.short_name, "/ ИНН", account.inn)

balance = client.account.get_balance()
print(balance.balance_kopeks / 100, "₽")   # balance — целые рубли без копеек
```

#### Дерево кампаний, групп и креативов

`get_entity_tree()` возвращает ID и названия кампаний с вложенными группами и креативами. Без аргументов —
всё дерево аккаунта, со списком ID — только эти кампании:

```python
tree = client.account.get_entity_tree()              # все кампании аккаунта
tree = client.account.get_entity_tree([101, 102])    # только кампании 101 и 102

for campaign in tree.campaigns:
    for group in campaign.groups:
        for creative in group.creatives:
            print(campaign.name, "/", group.name, "/", creative.id, creative.name)
```

Пустой список ID равнозначен вызову без аргументов. Чужие и несуществующие ID API молча пропускает, порядок
кампаний может не совпадать с порядком ID. Со списком передавайте до ~1000 ID за вызов: длинный URL API
отклоняет ответом `414`.

### Дочерние аккаунты и переводы

```python
for child in client.child_accounts.list():
    print(child.id, child.short_name)

# Создать дочерний аккаунт-неплательщик (название — до 63 символов).
# is_self_advertising_enabled — разрешить рекламировать родительский аккаунт, по умолчанию True
created = client.child_accounts.create_nonpayer_child("ООО Дочка")
created = client.child_accounts.create_nonpayer_child("ООО Дочка 2", is_self_advertising_enabled=False)

# Перевести средства / бонусы (сумма не менее 1)
client.child_accounts.transfer_funds(account_id_to=987654321, amount=5000)
client.child_accounts.transfer_bonus(account_id_to=987654321, amount=100)
```

### Рекламодатели

```python
from avito_ads.enums import LegalType, LegalRole

created = client.advertisers.create(
    inn="7712345678",
    short_name="ООО Реклама",
    long_name="Общество с ограниченной ответственностью «Реклама»",
    ogrn="1177746123456",
    legal_address="г. Москва, ул. Примерная, д. 1",
    actual_address="г. Москва, ул. Примерная, д. 1",
    legal_role=LegalRole.ADVERTISER,
    legal_type=LegalType.UL,
    kpp="771701001",
)

advertisers = client.advertisers.list()
```

### Договоры

Для создания договора удобно использовать `ContractBuilder` — он проверяет обязательные поля по типу договора и бросает понятное исключение валидации ещё до запроса.

```python
from avito_ads import ContractBuilder
from avito_ads.enums import ContractCounterpartyType

builder = (
    ContractBuilder.intermediary_contract()
    .advertiser(987654321)
    .counterparty_type(ContractCounterpartyType.DIRECT_WITH_ADVERTISER)
    .subject("mediation")
    .object("commercial")
    .reporting_required(True)
    .funds_allocation_to_principal(False)
    .date("2025-01-15")
    .number("ДА-2025/01")
    .intermediary({
        "shortName": "ООО Реклама",
        "longName": "Общество с ограниченной ответственностью «Реклама»",
        "inn": "7712345678",
        "ogrn": "1177746123456",
        "kpp": "771701001",
        "legalAddress": "г. Москва, ул. Примерная, д. 1",
        "actualAddress": "г. Москва, ул. Примерная, д. 1",
        "legalType": "ul",
    })
)

created = client.contracts.create(builder)
print("ID договора:", created.id)
```

Доступны быстрые конструкторы `ContractBuilder.service()`, `ContractBuilder.intermediary_contract()` и `ContractBuilder.external("CID")`. Дополнительное соглашение создаётся вызовом `.parent_id(...)` (поле `intermediary` при этом передавать нельзя).

`build()` проверяет поля по типу договора — как в таблице «Что обязательно по типу» документации API:

| Тип | Обязательно | Нельзя |
|---|---|---|
| `service` | `subject`, `date` | `cid` |
| `intermediary` | `subject`, `object`, `date` | `cid` |
| `external` | `cid` | `parent_id`, `number`, `subject`, `object` |

Номер договора (`number()`) для `service` и `intermediary` необязателен: если его не задать, поле не попадёт в
запрос.

`reporting_required()` и `funds_allocation_to_principal()` необязательны для всех типов договоров: если их не
вызвать, поля не попадут в запрос и API подставит `false`.

В `create()` можно передать и готовый словарь тела запроса — тогда клиентская валидация не выполняется.

```python
from avito_ads import AdvertiserFilter, ContractsFilter

contracts = client.contracts.list()

# Договоры по заказчикам и исполнителям: фильтр рекламодателей или список ID
f = ContractsFilter().clients([987654321]).contractors(AdvertiserFilter().inns(["7712345678"]))
contracts = client.contracts.list(f)   # {"clients": {"ids": [987654321]}, "contractors": {"inns": [...]}}
```

### Кампании, группы, креативы

```python
for campaign in client.campaigns.list():
    print(campaign.id, campaign.name, f"[{campaign.status}]")

groups = client.groups.list()
creatives = client.creatives.list()

# Изменение бюджета и ставки группы (только ручное управление ставкой; значение не менее 1)
client.groups.change_budget(group_id=555, budget=100000)
client.groups.change_price(group_id=555, price=25)
```

#### Стратегия, цели и посадочная страница

```python
from avito_ads import CampaignStrategy, GroupBiddingMode

for campaign in client.campaigns.iterate():
    if campaign.campaign_strategy == CampaignStrategy.MAX_CONVERSION and campaign.goals:
        print(campaign.id, campaign.goals.click_in, campaign.goals.click_out)  # действия на Авито / ID целей счётчика
    if campaign.landing is not None:
        print(campaign.landing.link, campaign.landing.target_type)

for group in client.groups.iterate():
    if group.bidding and group.bidding.mode == GroupBiddingMode.AUTO_BID:
        print(group.id, group.bidding.auto_bid_mode, group.bidding.price)  # price — рубли с копейками, у minBid None

for creative in client.creatives.iterate():
    print(creative.link, creative.kktu_field_values)  # kktu_field_values: ID поля ККТУ -> строка
```

`goals`, `landing` и `bidding` — `None`, если их нет в ответе. Стратегия, `target_type`, режимы ставки
возвращаются строкой как есть; известные значения — в `CampaignStrategy`, `LandingTargetType`,
`GroupBiddingMode`, `GroupAutoBidMode`.

#### Причины статуса

У кампании, группы и креатива есть `status_reasons` — все коды причин текущего статуса (`[]`, если
причин нет) и `top_status_reason` — главная причина (`""`, если не определена). API может добавлять
новые коды, поэтому обрабатывайте неизвестные значения:

```python
from avito_ads import CampaignStatus

for campaign in client.campaigns.iterate():
    if campaign.status == CampaignStatus.PAUSED and campaign.top_status_reason:
        print(campaign.id, "на паузе:", campaign.top_status_reason, campaign.status_reasons)
```

Статусы, `budget_frequency` и другие значения перечислений модели возвращают **строкой как есть**:
новое значение, появившееся в API, не вызывает ошибку. Перечисления из `avito_ads.enums` нужны для
сравнения и для проверки входных значений.

#### Бюджет кампании (может отсутствовать)

`Campaign.budget` и `budget_kopeks` — сумма бюджетов групп, `Optional[int]`. Если в кампании есть
группы и с дневным бюджетом, и с бюджетом на весь период (`budget_frequency == "mixed"`), бюджета
нет и поле равно `None`; у пустой кампании — `0`. Не подменяйте `None` нулём:

```python
from avito_ads import CampaignBudgetFrequency

if campaign.budget_kopeks is None:
    print("Бюджет не суммируется:", campaign.budget_frequency)   # mixed
else:
    print("Бюджет:", campaign.budget_kopeks / 100, "₽")
```

Денежные поля в копейках есть также у баланса (`balance_kopeks`, `bonus_balance_kopeks`),
статистики (`spend_kopeks`, `spend_bonus_kopeks`) и группы (`budget_kopeks`, `price_kopeks`).

#### Частотные ограничения группы

```python
for group in client.groups.iterate():
    for rule in group.frequency_rules:   # FrequencyRule: count показов за period
        print(group.id, rule.count, rule.period)   # period: no_limit / day / week / month
```

`Group.frequency_count`/`frequency_period` оставлены для совместимости (соответствуют первому
правилу) и помечены устаревшими: при чтении выдаётся `DeprecationWarning`. Так же помечены
`Creative.legal_info` — используйте `Creative.kktu_fields` — и `Creative.origin_url` — используйте `Creative.link`.

#### Конфликт при изменении группы (409)

Если группу изменили параллельно, `change_budget`/`change_price` бросают `ConflictError`
(наследник `ApiError`). Перечитайте группу и повторите изменение:

```python
from avito_ads.exceptions import ConflictError

try:
    client.groups.change_budget(group_id=555, budget=100000)
except ConflictError:
    ...  # перечитать группу и повторить
```

### Статистика

Период не может превышать 100 дней; даты — в формате `YYYY-MM-DD`; в запросах по группам и креативам — от 1
до 5000 ID. Эти ограничения проверяются на стороне клиента.

```python
stats = client.statistics.campaign(campaign_id=555, date_from="2025-01-01", date_to="2025-01-31")
total = stats.campaign.total_data
print("Показы:", total.views, "клики:", total.clicks)

by_groups = client.statistics.groups(555, "2025-01-01", "2025-01-31", [101, 102])
by_creatives = client.statistics.creatives(555, "2025-01-01", "2025-01-31", [201, 202])
```

Конверсии кампании и групп запрашиваются параметром `include_conversions=True` (по умолчанию `False`). У креативов
API их не возвращает.

```python
stats = client.statistics.campaign(555, "2025-01-01", "2025-01-31", include_conversions=True)
conversions = stats.campaign.total_data.conversions  # None — данных нет
if conversions is not None:
    if conversions.contacts is not None:  # контакты и подписки — только click-in
        print("Контакты:", conversions.contacts.total_count)
    if conversions.custom_goal is not None:  # главная цель — только click-out
        print(conversions.custom_goal.name, conversions.goal_hits)
    # None — значения нет, 0 — ноль; goal_type: contacts / subscriptions / customGoal
    print("CPA, коп.:", conversions.cpa_kopeks, "по целевому действию", conversions.goal_type)

by_groups = client.statistics.groups(555, "2025-01-01", "2025-01-31", [101, 102], include_conversions=True)
```

### Пользователи

```python
from avito_ads.enums import UserRole

users = client.users.list()
client.users.add(user_id=42, role=UserRole.ADMIN)
client.users.set_role(user_id=42, role=UserRole.VIEWER)
client.users.delete(user_id=42)
```

### Счётчики и цели

Счётчик собирает события с сайта рекламодателя, цели счётчика — действия, по которым считаются конверсии.
Ресурс `client.counters`: список, создание и изменение счётчиков и их целей.

```python
from avito_ads import CounterGoalCondition, CounterGoalTargetType, CounterStatus

# Список счётчиков: все страницы; with_favicon=True добавит иконки сайтов (Counter.favicon)
for counter in client.counters.iterate():
    print(counter.id, counter.name, counter.main_domain, counter.status)
    if counter.status == CounterStatus.NO_DATA:
        print("  событий нет: проверьте, что код счётчика установлен на сайте")

counter_id = 3771894

# Цели счётчика с условиями срабатывания
for goal in client.counters.iterate_goals(counter_id):
    condition = goal.occurrence_condition
    print(goal.id, goal.name, goal.target_type, condition.occurrence_type if condition else None)

# Создать цель на JS-событие — возвращается ID цели
goal_id = client.counters.create_goal(
    counter_id,
    name="Заявка с сайта",
    target_type=CounterGoalTargetType.APPLICATION_FILLING_OUT,
    condition=CounterGoalCondition.js_event("lead_form_sent"),
)

# Переименовать цель (условие срабатывания не меняется); ответ API — 204 без тела
client.counters.update_goal(counter_id, goal_id, name="Заявка с лендинга")
```

Другие условия: `CounterGoalCondition.page_view("https://example.com/thanks*")` — просмотр страницы по маске
URL, `CounterGoalCondition.visit()` — визит. Можно передать и готовый словарь `occurrenceCondition` — он уходит в
API без проверки. Цель «Визит» API создаёт вместе со счётчиком, цели электронной торговли — сам при получении
событий.

```python
counter_id = client.counters.create("https://example.com", name="Мой сайт")   # ID нового счётчика
client.counters.update(counter_id, ecom_enabled=True, data_layer_name="dataLayer")  # только заданные поля
page = client.counters.list(limit=200, page=1, with_favicon=True)
```

- Лимит API — **10 запросов в минуту на каждый метод** счётчиков и целей. При превышении API отвечает `429`, и
  клиент повторяет запрос с паузой (см. «Лимиты и повторы»). Поэтому `iterate()` и `iterate_goals()` по умолчанию
  берут страницы по 200 — наибольший `limit` в API.
- `list()` и `list_goals()`: `limit` — от 1 до 200 (по умолчанию 100, как в API), `page` — от 1; вне границ —
  `ValidationError` до запроса. Общего числа записей API не возвращает: `total` у страницы — `0`, а
  `has_next_page()` истинно, если пришло ровно `limit` элементов.
- `update()` и `update_goal()` передают только заданные поля; если не задано ни одно — `ValidationError` до
  запроса. Имя слоя данных счётчика нельзя сбросить к значению по умолчанию — только заменить.
- `create()` не проверяет длину и протокол домена — это делает API (ответ `400` — `BadRequestError`).
- Статус счётчика, тип и статус цели, тип условия возвращаются строкой как есть; известные значения — в
  `CounterStatus`, `CounterGoalTargetType`, `CounterGoalStatus`, `CounterGoalOccurrenceType`. `last_event_at`,
  `favicon`, `ecom_enabled`, `data_layer_name` и поля условия — `None`, если значения нет.

## Права ключа

Права выбираются в кабинете при создании или изменении API-ключа (**Аккаунт → API**), в запросе токена их
передавать не нужно. Если у ключа нет нужного права, метод бросает `AccessDeniedError` (403). Окончание `.read`
— действие **Чтение**, `.write` — **Редактирование**. Право `public` есть у любого действующего ключа.

| Метод SDK | Право |
|---|---|
| `account.get()`, `account.get_entity_tree()` | `public` |
| `account.get_balance()` | `billing.read` |
| `account.create_sandbox_account()` | не проверяется (только песочница) |
| `child_accounts.list()` | `account.read` |
| `child_accounts.list_with_balances()` | `account.read` и `billing.read` |
| `child_accounts.create_nonpayer_child()` | `account.write` |
| `child_accounts.transfer_funds()`, `child_accounts.transfer_bonus()` | `billing.write` |
| `advertisers.list()`, `advertisers.iterate()`, `contracts.list()`, `contracts.iterate()` | `advertiser.read` |
| `advertisers.create()`, `contracts.create()` | `advertiser.write` |
| `campaigns`, `groups`, `creatives`: `list()`, `iterate()` | `campaign.read` |
| `groups.change_budget()`, `groups.change_price()` | `campaign.write` |
| `statistics.campaign()`, `statistics.groups()`, `statistics.creatives()` | `stats.read` |
| `users.list()` | `account.read` |
| `users.add()`, `users.set_role()`, `users.delete()` | `account.write` |
| `counters.list()`, `counters.iterate()`, `counters.list_goals()`, `counters.iterate_goals()` | `counter.read` |
| `counters.create()`, `counters.update()`, `counters.create_goal()`, `counters.update_goal()` | `counter.write` |

В асинхронном клиенте — те же методы и права.

## Постраничная выборка

Методы `list()` возвращают `PaginatedResult` — по нему можно итерироваться и брать `len()`.

```python
result = client.campaigns.list(limit=50, page=1)

print("Всего:", result.total)
print("Остаток лимита API:", result.api_point_balance)

for campaign in result:
    ...

if result.has_next_page():
    next_page = client.campaigns.list(limit=50, page=2)
```

У списков счётчиков и целей (`counters.list()`, `counters.list_goals()`) API не возвращает `total`: он равен `0`, а
`has_next_page()` определяется по заполненности страницы — см. «Счётчики и цели».

Чтобы обойти все страницы автоматически, используйте `iterate()` — он возвращает генератор и подгружает страницы по мере необходимости:

```python
for campaign in client.campaigns.iterate():
    print(campaign.name)
```

В асинхронном режиме `iterate()` возвращает async-генератор:

```python
async for campaign in async_client.campaigns.iterate():
    print(campaign.name)
```

## Фильтры

Фильтры можно задавать словарём или объектом-фильтром с проверкой имён полей.

```python
from avito_ads import CampaignsFilter, DateRange
from avito_ads.enums import CampaignStatus

f = (
    CampaignsFilter()
    .statuses([CampaignStatus.ACTIVE.value, CampaignStatus.WILL_STOP_SOON.value])
    .contract_ids([10, 20])
    .created_at(DateRange("2025-01-01", "2025-01-31"))
)

campaigns = client.campaigns.list(f)
```

Значения `statuses` передаются в API без проверки на клиенте — доступны все статусы swagger 1.8.0,
включая `will_launch_soon`, `partially_active`, `will_stop_soon`, `pausing`, `unpausing`.

Пустой фильтр корректно сериализуется в JSON-объект `{}`, как того требует API.

## Обработка ошибок

Все исключения наследуются от `avito_ads.exceptions.AvitoAdsError`.

| HTTP | Исключение |
|---|---|
| 400 | `BadRequestError` |
| 401 | `AuthenticationError` |
| 403 | `AccessDeniedError` (у ключа нет права на метод — см. «Права ключа», или аккаунту недоступен API) |
| 404 | `NotFoundError` |
| 409 | `ConflictError` (конфликт версий группы в `change_budget`/`change_price`) |
| 429 | `RateLimitError` (атрибут `retry_after`) |
| 5xx | `ServerError` |
| сеть/таймаут | `NetworkError` |

```python
from avito_ads.exceptions import ApiError, RateLimitError

try:
    client.account.get_balance()
except RateLimitError as exc:
    retry_after = exc.retry_after
except ApiError as exc:
    print(exc.status_code, exc.error_code, str(exc))
```

Ошибки валидации на стороне клиента (неверный период статистики, сумма перевода меньше 1, неизвестная роль и т. п.) бросают `avito_ads.exceptions.ValidationError`.

## Лимиты и повторы

API ограничивает частоту запросов (порядка 500 в минуту; у методов счётчиков и целей — 10 в минуту на метод). Клиент автоматически повторяет запросы при `429` и `5xx` с экспоненциальной задержкой и учитывает заголовок `Retry-After`. Остаток лимита доступен из заголовка `Api-Point-Balance` (например, `PaginatedResult.api_point_balance`).

## Интеграция с Django

В `settings.py`:

```python
AVITO_ADS = {
    "client_id": "...",
    "client_secret": "...",
    "account_id": 123456789,
    "environment": "production",
}
```

Использование:

```python
from avito_ads.integrations.django import get_client

balance = get_client().account.get_balance()
```

Опционально добавьте `"avito_ads.integrations.django"` в `INSTALLED_APPS`, чтобы конфигурация проверялась при старте приложения.

## Интеграция с Flask

```python
from flask import Flask
from avito_ads.integrations.flask import AvitoAds

app = Flask(__name__)
app.config.update(
    AVITO_ADS_CLIENT_ID="...",
    AVITO_ADS_CLIENT_SECRET="...",
    AVITO_ADS_ACCOUNT_ID=123456789,
    AVITO_ADS_ENVIRONMENT="production",
)

avito = AvitoAds(app)

@app.route("/balance")
def balance():
    return {"balance": avito.client.account.get_balance().balance}
```

Поддерживается и фабричный паттерн через `AvitoAds().init_app(app)`.

## Интеграция с FastAPI

FastAPI — асинхронный фреймворк, поэтому интеграция отдаёт асинхронный `AsyncClient`:

```python
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from avito_ads import AsyncClient
from avito_ads.integrations.fastapi import AvitoAdsProvider

avito = AvitoAdsProvider({
    "client_id": "...",
    "client_secret": "...",
    "account_id": 123456789,
    "environment": "production",
})

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await avito.aclose()

app = FastAPI(lifespan=lifespan)

@app.get("/balance")
async def balance(client: AsyncClient = Depends(avito)):
    result = await client.account.get_balance()
    return {"balance": result.balance}
```

## Песочница

Создание тестового аккаунта доступно только в песочнице:

```python
from avito_ads.enums import LegalType

config = Configuration.create(client_id, client_secret, account_id).sandbox()

with Client(config) as client:
    created = client.account.create_sandbox_account(
        inn="7712345678",
        short_name="Тестовый аккаунт",
        long_name="Полное наименование",
        ogrn="1177746123456",
        legal_address="г. Москва, ул. Примерная, д. 1",
        actual_address=None,              # None — возьмётся юридический адрес
        contact={"name": "Иван Иванов", "phone": "+79001234567"},
        legal_type=LegalType.UL,          # обязателен: "ul" или "ip"
    )
    print(created.account_id)
    for warning in created.warnings:     # ответ 207: аккаунт создан, но не всё подготовлено
        print("Предупреждение:", warning)
```

Ответ `207` считается успехом: аккаунт создан, а что не подготовилось — в `created.warnings`
(пустой список — аккаунт подготовлен полностью).

Тестовые кампании, группы и креативы API создаёт асинхронно, после подготовки договора оферты: успешный ответ
подтверждает только создание аккаунта, сущности могут появиться позже или не создаться при ошибке.

## Разработка и тестирование

```bash
pip install -e ".[dev]"
pytest            # модульные тесты
ruff check .      # линтер
mypy avito_ads    # проверка типов (strict)
```

Интеграционные тесты против реальной песочницы по умолчанию пропускаются. Чтобы запустить их:

```bash
AVITO_ADS_RUN_INTEGRATION=1 \
AVITO_ADS_CLIENT_ID=... \
AVITO_ADS_CLIENT_SECRET=... \
AVITO_ADS_ACCOUNT_ID=... \
pytest -m integration
```

## Лицензия

[MIT](LICENSE).
