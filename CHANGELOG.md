# Changelog

Все заметные изменения в этом проекте документируются в этом файле.

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.0.0/),
проект придерживается [семантического версионирования](https://semver.org/lang/ru/).

Версия SDK равна версии публичного API. Здесь описаны изменения SDK; изменения самого API —
в [официальном changelog API Авито Рекламы](https://www.avito.ru/developers/api-catalog/ads/changelog), ссылки на его записи
есть в каждом релизе начиная с 1.4.0.

## [1.8.0] — 2026-12-18

Синхронизация с публичным swagger 1.8.0.

Изменения API:

- [2026-12-14](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-12-14) — swagger 1.8.0, методы
  счётчиков и их целей (права ключа `counter.read` и `counter.write`). Существующие методы не менялись.

### Added
- Счётчики и цели: ресурс `client.counters` в синхронном и асинхронном клиентах.
  - `list(limit=100, page=1, with_favicon=False)` и `iterate(limit=200, with_favicon=False)` → `Counter`;
  - `create(main_domain, name=None)` → ID счётчика (`name` не задан — не передаётся);
  - `update(counter_id, *, name=None, ecom_enabled=None, data_layer_name=None)` — ответ 204;
  - `list_goals(counter_id, limit=100, page=1)` и `iterate_goals(counter_id, limit=200)` → `CounterGoal`;
  - `create_goal(counter_id, name, target_type, condition)` → ID цели;
  - `update_goal(counter_id, goal_id, *, name=None, target_type=None)` — ответ 204.
- Списки счётчиков и целей передают `page` и `limit` query-параметрами: `limit` — от 1 до 200 (по умолчанию 100,
  как в API), `page` — от 1, вне границ — `ValidationError` до запроса; `withFavicon` передаётся, только если
  `with_favicon=True`. Общего числа записей API не возвращает: `total` у страницы — `0`, `has_next_page()`
  истинно, если пришло ровно `limit` элементов; `iterate()` и `iterate_goals()` останавливаются на неполной
  странице. Лимит API — 10 запросов в минуту на метод, поэтому обход по умолчанию берёт страницы по 200, а по
  ответу 429 клиент ждёт и повторяет запрос.
- `update()` и `update_goal()` передают только заданные поля; если не задано ни одно — `ValidationError` до
  запроса.
- Модели `Counter`, `CounterGoal` и `CounterGoalCondition` (все поля схемы, даты — строкой). `last_event_at`,
  `favicon`, `ecom_enabled`, `data_layer_name` и поля условия — `None`, если значения нет (не пустая строка и не
  `False`).
- Условие срабатывания цели: `CounterGoalCondition.page_view(url)`, `.js_event(name)`, `.visit()` — отправляют
  канонические `pageView`, `jsGoal`, `visit`; условие можно передать и словарём (без проверки).
- Перечисления `CounterStatus` (`unknown`, `active`, `no_data`) и `CounterGoalTargetType` (`purchase`,
  `subscription`, `application_filling_out`, `contact`, `registration`, `visit`, `ecom`); константы
  `CounterGoalOccurrenceType` (`pageView`, `jsGoal`, `visit`, `ecom`) и `CounterGoalStatus` (`active`, `no_data`,
  `unknown`). Значения ответа — строкой как есть, новые значения API не вызывают ошибку; `target_type` при
  создании и изменении цели — элемент перечисления или строка.
- `PaginatedResult(..., has_next=None)` — признак следующей страницы для списков без `total`; функции обхода
  `iterate_numbered_pages()` и `iterate_numbered_pages_async()` в `avito_ads.pagination`.
- README: раздел «Счётчики и цели», права `counter.read` и `counter.write` в разделе «Права ключа».

### Fixed
- `ContractBuilder` требовал `number` для договоров `service` и `intermediary`, а API с 1.6.1 его не требует.
  Правила `build()` теперь — как в таблице «Что обязательно по типу» документации API: `service` — `subject`,
  `date`; `intermediary` — `subject`, `object`, `date`; для обоих нельзя `cid`; `external` — `cid`, нельзя
  `parentId`, `number`, `subject`, `object`. Не заданный `number` в тело не попадает. Тексты ошибок и docstring
  билдера — по таблице.

## [1.7.1] — 2026-12-09

Синхронизация с публичным swagger 1.7.1 (включает изменения 1.6.0, 1.6.1 и 1.7.0).

Изменения API:

- [2026-12-08](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-12-08) — swagger 1.7.1, `campaignIDs`
  в дереве сущностей необязателен;
- [2026-11-26](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-11-26) — swagger 1.6.1, единицы
  баланса, пагинация, правила создания аккаунта, рекламодателя и договора;
- [2026-11-25](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-11-25) — swagger 1.6.0 (стратегия,
  цели и посадочная в кампаниях, `bidding` в группах, `landing` и `kktuFieldValues` в креативах) и 1.7.0 (дерево
  сущностей, права ключа).

### Added
- Дерево кампаний, групп и креативов: `account.get_entity_tree(campaign_ids=None)` в синхронном и асинхронном
  клиентах → `EntityTree.campaigns` (`CampaignTreeNode` → `GroupTreeNode` → `CreativeTreeNode`, у каждого `id` и
  `name`). Без ID или с пустым списком — дерево всех кампаний аккаунта (параметр `campaignIDs` не передаётся), со
  списком — только эти кампании; ID передаются как есть.
- Кампания: `campaign_strategy` (перечисление `CampaignStrategy`: `maxClicks`, `maxConversion`, `maxImpressions`,
  `maxReach`), `goals` (`CampaignGoals`: `click_in` — типы действий на Авито, `click_out` — ID целей счётчика) и
  `landing`; `goals` и `landing` — `None`, если их нет в ответе.
- Группа: `bidding` (`GroupBidding`: `mode` — `GroupBiddingMode` `manual`/`autoBid`, `auto_bid_mode` —
  `GroupAutoBidMode` `minBid`/`maxBid`, `price` — рубли с НДС с копейками, `Optional[float]`, у `minBid` — `None`).
- Креатив: `landing` и `kktu_field_values` (`Dict[str, str]`: ID поля ККТУ → строка; `kktu_fields` остаётся).
- Модель `Landing` (у кампании и креатива): `id`, `account_id`, `link`, `status`, `target_type` (перечисление
  `LandingTargetType`: `external`, `item`, `user_profile`, `brands_profile`, `brandspace`), `counter_id`,
  `resolved_url`, `inherits_parent_landing`.
- Формат группы `GroupFormat.MEDIA_NATIVE` (`mediaNative`).
- Query-параметры в транспорте: `Operation.params`, `request(..., params=None)`; список передаётся повтором параметра.
- README: раздел «Права ключа» (метод SDK → право); право — в docstring каждого метода.

Новые значения перечислений модели по-прежнему возвращают строкой как есть.

### Changed
- `child_accounts.create_nonpayer_child(short_name, is_self_advertising_enabled=True)`: флаг стал необязательным,
  по умолчанию `True`, как в API. Вызовы с явным значением работают как раньше.
- Описания методов: `AccessDeniedError` (403) — ключу не хватает права; баланс `balance`/`bonus_balance` — целые
  рубли без копеек, точная сумма — в `*_kopeks`; `short_name` дочернего аккаунта — до 63 символов; форматы ИНН,
  КПП и ОГРН рекламодателя; тестовые кампании, группы и креативы песочницы создаются асинхронно и могут появиться
  позже.
- `ContractBuilder`: `reporting_required()` и `funds_allocation_to_principal()` необязательны для всех типов
  договоров. Не заданные флаги в тело не попадают, и API подставляет `false`; заданные явно передаются как есть.
  Раньше `build()` без них бросал `ValidationError`.
- Списки (`limit`, `page`, `filter` необязательны в API, `0` — значения по умолчанию) методов SDK не касаются:
  SDK всегда передаёт `limit` и `page`.

### Fixed
- Фильтр договоров по заказчикам и исполнителям приводил к ответу 400: `ContractsFilter.clients()` и
  `contractors()` отправляли массив ID, а API ждёт объект `ContractPartyFilter` (`ids`, `inns`, `roles`). Теперь
  методы принимают `AdvertiserFilter`, словарь или список ID; список отправляется как `{"ids": [...]}`.

### Deprecated
- `Creative.origin_url` — используйте `Creative.link`; при чтении выдаётся `DeprecationWarning`.

## [1.5.1] — 2026-11-25

Синхронизация с публичным swagger 1.5.1 (включает изменения 1.5.0).

Изменения API:

- [2026-11-23](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-11-23) — swagger 1.5.1, конверсии в статистике;
- [2026-11-16](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-11-16) — swagger 1.5.0, единый лимит длины `name`.

### Added
- Конверсии в статистике кампании и групп: параметр `include_conversions=False` (только именованный) у
  `statistics.campaign` и `statistics.groups` в синхронном и асинхронном клиентах. `StatsData.conversions` —
  `Optional[Conversions]`: `contacts`, `subscriptions` (`ConversionData`, только click-in), `goal_hits`,
  `cpa_kopeks`, `cr` (`None` — значения нет, `0` — ноль), `goal_type` и `custom_goal` (`CustomGoal`, главная цель
  click-out кампании). Без параметра запрос не меняется. У креативов `conversions` всегда `None`.
- Перечисление `ConversionGoalType` (`contacts`, `subscriptions`, `customGoal`); неизвестное значение
  возвращается строкой как есть.

### Changed
- `statistics.groups` и `statistics.creatives` проверяют число ID до запроса: от 1 до 5000, иначе
  `ValidationError`. Раньше API отвечал на пустой список ошибкой 400; больше 5000 ID API теперь тоже отклоняет.
- Лимит 99 символов у `name` кампаний, групп и креативов (swagger 1.5.0) методов SDK не касается: методов создания
  и изменения имени в SDK нет.

## [1.4.0] — 2026-11-13

Синхронизация с публичным swagger 1.4.0. С этой версии **версия SDK = версия публичного API (swagger)**.

Изменения API:

- [2026-10-20](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-10-20) — swagger 1.4.0;
- [2026-10-19](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-10-19);
- [2026-09-30](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-09-30) — swagger 1.3.0;
- [2026-09-04](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-09-04) — swagger 1.2.1;
- [2026-08-24](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-08-24) — swagger 1.2.0;
- [2026-07-22](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-07-22) — swagger 1.1.1;
- [2026-06-30](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-06-30) — swagger 1.1.0;
- [2026-06-06](https://www.avito.ru/developers/api-catalog/ads/changelog#info/2026-06-06).

### Breaking
- Пользовательский User-Agent теперь дополняется меткой SDK, а не заменяет её:
  `with_user_agent("my-app/1.0")` даёт `my-app/1.0 avito-ads-sdk-python3/1.4.0`. Метка по
  умолчанию сменилась с `avito-ads-python/0.1.0` на `avito-ads-sdk-python3/<версия>`.
- `account.create_sandbox_account`: `legal_type` (`"ul"`/`"ip"`) обязателен по swagger — без него
  или с неизвестным значением бросается `ValidationError` до запроса.
- Изменения swagger, ломающие клиентов API: значение `weekly` у `budgetFrequency` группы удалено;
  входные `frequencyCount`/`frequencyPeriod` при создании группы заменены на `frequencyRules`
  (метода создания группы в SDK нет, в ответе группы старые поля сохранены).

### Added
- Константы `avito_ads.API_VERSION` (`"1.4.0"`), `avito_ads.__version__`, `avito_ads.DEFAULT_USER_AGENT`;
  `Configuration.effective_user_agent`. `openapi.json` (swagger 1.4.0) в корне репозитория, проверка в CI:
  версия пакета == `info.version` == `API_VERSION`.
- `ConflictError` (HTTP 409, наследник `ApiError`) — конфликт версий группы в `groups.change_budget` и
  `groups.change_price`.
- Денежные поля в копейках: `Balance.balance_kopeks`, `bonus_balance_kopeks`; `StatsData.spend_kopeks`,
  `spend_bonus_kopeks`; `Campaign.budget_kopeks`; `Group.budget_kopeks`, `price_kopeks`.
- Кампания: `budget_frequency` (`daily`/`entirePeriod`/`mixed`), `performance_additional_agreement_id`.
- `status_reasons` (список кодов, `[]` без причин) и `top_status_reason` (`""` без причины) у кампании,
  группы и креатива.
- Статусы кампании `will_launch_soon`, `partially_active`, `will_stop_soon`, `pausing`, `unpausing`;
  статусы креатива `will_launch_soon`, `pausing`, `unpausing`.
- Группа: `frequency_rules` (`FrequencyRule.count`/`period`), `budget_frequency`, `actions`,
  `activity_schedule`, `audience_type`, `format`, `pace`, `period_start_at`, `period_end_at`,
  `period_timezone`, `price_control`, `schedule_type`, `start_asap`, `user_id`, `targeting_*_ids` (8 полей).
- Креатив: `kktu_fields` (`KKTUFieldValue.key`/`value`), `landing_id`, `origin_url`, `preview_url`, `user_id`.
- Договор: `is_agent_acting_for_publisher`, `is_creative_reporter`.
- Sandbox: `CreatedAccount.warnings`; ответ `207` (аккаунт создан частично) — успех.
- Перечисления `CampaignBudgetFrequency`, `BudgetFrequency`, `FrequencyPeriod`, `GroupFormat`,
  `AudienceType`, `Paces`, `GroupPriceControl`, `ScheduleType`.
- Типы статистики `CampaignStatistic`, `GroupStatistic`, `CreativeStatistic` (наследники `EntityStatistic`).

### Changed
- Явная политика неизвестных значений: статусы, `budget_frequency`, коды причин и прочие значения
  перечислений в ответах возвращаются строками как есть; enum проверяются только на входе.
- `statistics.groups()`/`creatives()` возвращают `GroupStatistic`/`CreativeStatistic`,
  `CampaignStatisticResult.campaign` — `CampaignStatistic`.
- `Campaign.budget`/`budget_kopeks` по swagger nullable: тип `Optional[int]` прежний, теперь задокументировано,
  что `None` у mixed-кампании (бюджета нет) не равен `0` у пустой кампании.
- `create_sandbox_account`: `actual_address` может быть `None` (API возьмёт юридический адрес).
- Исправлена ошибка mypy в `auth/storage.py` (импорт `Protocol` напрямую из `typing`).

### Deprecated
- `Creative.legal_info` — используйте `kktu_fields` (swagger 1.2.0).
- `Group.frequency_count`/`frequency_period` — используйте `frequency_rules`.
- `EntityStatistic.payment_model`/`campaign_type` (только у `CampaignStatistic`) и
  `EntityStatistic.group_id` (только у `CreativeStatistic`).

Устаревшие поля не удалены: при чтении выдаётся `DeprecationWarning`.

## [0.1.0]

### Added
- Python SDK для API Авито Реклама в **двух режимах работы**: синхронном
  (`Client`) и асинхронном (`AsyncClient`) с идентичным набором методов.
- Ресурсы: аккаунт и баланс, дочерние аккаунты и переводы средств/бонусов,
  рекламодатели, договоры (с `ContractBuilder`), кампании, группы, креативы,
  статистика, пользователи.
- OAuth2 `client_credentials` с кэшированием и автоматическим обновлением токена
  (синхронное и асинхронное хранилища токена).
- Окружения production и sandbox.
- Автоматические повторы при `429`/`5xx` и обновление токена при `401`.
- Типизированные модели и исключения; полная типизация (`py.typed`,
  `mypy --strict`).
- Постраничная выборка и обход всех страниц через `iterate()` (генератор) и
  `async for` (async-генератор).
- Менеджеры контекста: `with Client(...)` и `async with AsyncClient(...)`.
- Интеграции с Django, Flask и (асинхронная) FastAPI.
- Тесты на `pytest` + `pytest-asyncio`, параметризованные для обоих режимов
  (HTTP мокируется через `httpx.MockTransport`, без сети); опциональные
  интеграционные тесты против песочницы.

### Notes
- Единый транспорт — [httpx](https://www.python-httpx.org/) (sync + async).
  Общая «sans-I/O» логика (операции, разбор ответов, политика повторов)
  переиспользуется обоими режимами, что исключает их расхождение.
