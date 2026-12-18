"""Асинхронные ресурсы API — зеркало синхронных, отличаются только ``await``.

Каждый метод строит ту же операцию из :mod:`avito_ads._core.operations`, что и
синхронный аналог, и исполняет её через асинхронный транспорт.
"""

from __future__ import annotations

from typing import Any, AsyncIterator, Dict, Iterable, List, Mapping, Optional, Union

from .._core import operations as ops
from .._core.operations import FilterType
from ..contract_builder import ContractBuilder
from ..enums import CounterGoalTargetType, LegalType, UserRole
from ..models import (
    Account,
    Advertiser,
    Balance,
    Campaign,
    CampaignStatisticResult,
    ChildAccount,
    Contract,
    Counter,
    CounterGoal,
    CounterGoalCondition,
    CreatedAccount,
    CreatedAdvertiser,
    CreatedChildAccount,
    CreatedContract,
    Creative,
    CreativeStatistic,
    EntityTree,
    Group,
    GroupStatistic,
    User,
)
from ..pagination import (
    DEFAULT_LIMIT,
    PaginatedResult,
    iterate_numbered_pages_async,
    iterate_pages_async,
)
from .transport import AsyncHttpTransport


class _AsyncResource:
    """Базовый асинхронный ресурс: транспорт и идентификатор аккаунта."""

    def __init__(self, http: AsyncHttpTransport, account_id: int) -> None:
        self._http = http
        self._account_id = account_id


class AsyncAccountResource(_AsyncResource):
    """Реквизиты, баланс, дерево кампаний, создание тестового аккаунта."""

    async def get(self) -> Account:
        """Реквизиты текущего аккаунта (``GET /v1/account/{accountID}``).

        Право ключа: ``public`` — есть у любого действующего ключа.
        """
        return await self._http.execute(ops.get_account(self._account_id))

    async def get_balance(self) -> Balance:
        """Баланс текущего аккаунта (``GET /v1/account/{accountID}/balance``).

        Право ключа: ``billing.read``.
        """
        return await self._http.execute(ops.get_balance(self._account_id))

    async def get_entity_tree(self, campaign_ids: Optional[Iterable[int]] = None) -> EntityTree:
        """Дерево кампаний → групп → креативов с ID и названиями.

        ``GET /v1/account/{accountID}/entity-tree``. Без ``campaign_ids`` (или с пустым
        списком) — дерево всех кампаний аккаунта; со списком — только этих кампаний.
        ID передаются как есть: чужие и несуществующие API молча пропускает, порядок
        кампаний в ответе может не совпадать с порядком ID. Для всего аккаунта
        передавайте метод без ID; со списком — до ~1000 ID за вызов (длинный URL
        отклоняется ответом 414).

        Право ключа: ``public`` — есть у любого действующего ключа.
        """
        return await self._http.execute(ops.get_entity_tree(self._account_id, campaign_ids))

    async def create_sandbox_account(
        self,
        inn: str,
        short_name: str,
        long_name: str,
        ogrn: str,
        legal_address: str,
        actual_address: Optional[str],
        contact: Dict[str, Any],
        kpp: Optional[str] = None,
        legal_type: Union[str, LegalType, None] = None,
    ) -> CreatedAccount:
        """Создаёт тестовый аккаунт (только в песочнице, ``POST /v1/account/{accountID}``).

        ``legal_type`` (``"ul"``/``"ip"``, :class:`~avito_ads.enums.LegalType`)
        обязателен: без него бросается ``ValidationError`` до запроса. Значение по
        умолчанию ``None`` оставлено только ради порядка аргументов.
        ``actual_address`` можно передать ``None`` — API возьмёт ``legal_address``.

        Ответы ``200`` и ``207`` (аккаунт создан, но часть sandbox-данных не
        подготовилась) — успех; предупреждения — в ``CreatedAccount.warnings``.

        Тестовые кампании, группы и креативы создаются асинхронно после подготовки
        договора оферты: успешный ответ их не гарантирует — они могут появиться позже
        или не создаться при ошибке. Права ключа не проверяются.
        """
        return await self._http.execute(
            ops.create_sandbox_account(
                self._account_id,
                inn,
                short_name,
                long_name,
                ogrn,
                legal_address,
                actual_address,
                contact,
                kpp,
                legal_type,
            )
        )


class AsyncChildAccountResource(_AsyncResource):
    """Дочерние аккаунты и переводы средств/бонусов."""

    async def list(self) -> List[ChildAccount]:
        """Список дочерних аккаунтов (``GET /v1/account/{accountID}/children``).

        Право ключа: ``account.read``.
        """
        return await self._http.execute(ops.list_children(self._account_id, with_balances=False))

    async def list_with_balances(self) -> List[ChildAccount]:
        """Список дочерних аккаунтов с балансами.

        Право ключа: ``account.read`` и ``billing.read`` (нужны оба).
        """
        return await self._http.execute(ops.list_children(self._account_id, with_balances=True))

    async def create_nonpayer_child(
        self, short_name: str, is_self_advertising_enabled: bool = True
    ) -> CreatedChildAccount:
        """Создаёт дочерний аккаунт-неплательщик на том же договоре.

        ``short_name`` — краткое название, до 63 символов.
        ``is_self_advertising_enabled`` разрешает рекламировать родительский аккаунт;
        по умолчанию ``True``, как в API.

        Право ключа: ``account.write``.
        """
        return await self._http.execute(
            ops.create_nonpayer_child(self._account_id, short_name, is_self_advertising_enabled)
        )

    async def transfer_funds(self, account_id_to: int, amount: int) -> None:
        """Перевод денежных средств (сумма >= 1).

        Право ключа: ``billing.write``.
        """
        await self._http.execute(
            ops.transfer(self._account_id, "funds-transfer", account_id_to, amount)
        )

    async def transfer_bonus(self, account_id_to: int, amount: int) -> None:
        """Перевод бонусов (сумма >= 1).

        Право ключа: ``billing.write``.
        """
        await self._http.execute(
            ops.transfer(self._account_id, "bonus-transfer", account_id_to, amount)
        )


class AsyncAdvertiserResource(_AsyncResource):
    """Рекламодатели."""

    async def create(
        self,
        inn: str,
        short_name: str,
        long_name: str,
        ogrn: str,
        legal_address: str,
        actual_address: str,
        legal_role: str,
        legal_type: str,
        kpp: Optional[str] = None,
    ) -> CreatedAdvertiser:
        """Создаёт рекламодателя (``POST /v1/account/{accountID}/create-advertiser``).

        Форматы: ``inn`` — 10 цифр (юрлицо) или 12 (ИП); ``kpp`` — 9 цифр, для ИП
        можно не передавать; ``ogrn`` — 13 цифр (ОГРН) или 15 (ОГРНИП).

        Право ключа: ``advertiser.write``.
        """
        return await self._http.execute(
            ops.create_advertiser(
                self._account_id,
                inn,
                short_name,
                long_name,
                ogrn,
                legal_address,
                actual_address,
                legal_role,
                legal_type,
                kpp,
            )
        )

    async def list(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT, page: int = 1
    ) -> PaginatedResult[Advertiser]:
        """Список рекламодателей (``POST /v1/account/{accountID}/advertisers``).

        Право ключа: ``advertiser.read``.
        """
        request = ops.make_list_request(filter, limit, page)
        return await self._http.execute(ops.list_advertisers(self._account_id, request))

    def iterate(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT
    ) -> AsyncIterator[Advertiser]:
        """Асинхронный перебор всех рекламодателей по всем страницам.

        Право ключа: ``advertiser.read``.
        """
        request = ops.make_list_request(filter, limit, 1)

        async def loader(req: Any) -> PaginatedResult[Advertiser]:
            return await self._http.execute(ops.list_advertisers(self._account_id, req))

        return iterate_pages_async(loader, request)


class AsyncContractResource(_AsyncResource):
    """Договоры."""

    async def create(self, contract: Union[ContractBuilder, Dict[str, Any]]) -> CreatedContract:
        """Создаёт договор (билдер или готовый словарь).

        Право ключа: ``advertiser.write``.
        """
        body = ops.contract_body(contract)
        return await self._http.execute(ops.create_contract(self._account_id, body))

    async def list(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT, page: int = 1
    ) -> PaginatedResult[Contract]:
        """Список договоров (``POST /v1/account/{accountID}/contracts``).

        Право ключа: ``advertiser.read``.
        """
        request = ops.make_list_request(filter, limit, page)
        return await self._http.execute(ops.list_contracts(self._account_id, request))

    def iterate(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT
    ) -> AsyncIterator[Contract]:
        """Асинхронный перебор всех договоров по всем страницам.

        Право ключа: ``advertiser.read``.
        """
        request = ops.make_list_request(filter, limit, 1)

        async def loader(req: Any) -> PaginatedResult[Contract]:
            return await self._http.execute(ops.list_contracts(self._account_id, req))

        return iterate_pages_async(loader, request)


class AsyncCampaignResource(_AsyncResource):
    """Кампании."""

    async def list(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT, page: int = 1
    ) -> PaginatedResult[Campaign]:
        """Список кампаний (``POST /v1/account/{accountID}/campaigns``).

        Право ключа: ``campaign.read``.
        """
        request = ops.make_list_request(filter, limit, page)
        return await self._http.execute(ops.list_campaigns(self._account_id, request))

    def iterate(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT
    ) -> AsyncIterator[Campaign]:
        """Асинхронный перебор всех кампаний по всем страницам.

        Право ключа: ``campaign.read``.
        """
        request = ops.make_list_request(filter, limit, 1)

        async def loader(req: Any) -> PaginatedResult[Campaign]:
            return await self._http.execute(ops.list_campaigns(self._account_id, req))

        return iterate_pages_async(loader, request)


class AsyncGroupResource(_AsyncResource):
    """Группы объявлений (изменение бюджета/ставки — только ручная ставка)."""

    async def list(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT, page: int = 1
    ) -> PaginatedResult[Group]:
        """Список групп (``POST /v1/account/{accountID}/groups``).

        Право ключа: ``campaign.read``.
        """
        request = ops.make_list_request(filter, limit, page)
        return await self._http.execute(ops.list_groups(self._account_id, request))

    def iterate(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT
    ) -> AsyncIterator[Group]:
        """Асинхронный перебор всех групп по всем страницам.

        Право ключа: ``campaign.read``.
        """
        request = ops.make_list_request(filter, limit, 1)

        async def loader(req: Any) -> PaginatedResult[Group]:
            return await self._http.execute(ops.list_groups(self._account_id, req))

        return iterate_pages_async(loader, request)

    async def change_budget(self, group_id: int, budget: int) -> None:
        """Изменить бюджет группы (значение >= 1).

        :raises ConflictError: 409 — группу изменили параллельно; перечитайте её и повторите.

        Право ключа: ``campaign.write``.
        """
        await self._http.execute(ops.change_group_budget(self._account_id, group_id, budget))

    async def change_price(self, group_id: int, price: int) -> None:
        """Изменить ставку группы (значение >= 1).

        :raises ConflictError: 409 — группу изменили параллельно; перечитайте её и повторите.

        Право ключа: ``campaign.write``.
        """
        await self._http.execute(ops.change_group_price(self._account_id, group_id, price))


class AsyncCreativeResource(_AsyncResource):
    """Креативы."""

    async def list(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT, page: int = 1
    ) -> PaginatedResult[Creative]:
        """Список креативов (``POST /v1/account/{accountID}/creatives``).

        Право ключа: ``campaign.read``.
        """
        request = ops.make_list_request(filter, limit, page)
        return await self._http.execute(ops.list_creatives(self._account_id, request))

    def iterate(
        self, filter: FilterType = None, limit: int = DEFAULT_LIMIT
    ) -> AsyncIterator[Creative]:
        """Асинхронный перебор всех креативов по всем страницам.

        Право ключа: ``campaign.read``.
        """
        request = ops.make_list_request(filter, limit, 1)

        async def loader(req: Any) -> PaginatedResult[Creative]:
            return await self._http.execute(ops.list_creatives(self._account_id, req))

        return iterate_pages_async(loader, request)


class AsyncStatisticsResource(_AsyncResource):
    """Статистика (период <= 100 дней, даты ``YYYY-MM-DD``)."""

    async def campaign(
        self,
        campaign_id: int,
        date_from: str,
        date_to: str,
        *,
        include_conversions: bool = False,
    ) -> CampaignStatisticResult:
        """Статистика по кампании со сводками по группам и креативам.

        ``include_conversions=True`` добавляет конверсии кампании и групп
        (``StatsData.conversions``).

        Право ключа: ``stats.read``.
        """
        return await self._http.execute(
            ops.campaign_statistics(
                self._account_id,
                campaign_id,
                date_from,
                date_to,
                include_conversions=include_conversions,
            )
        )

    async def groups(
        self,
        campaign_id: int,
        date_from: str,
        date_to: str,
        group_ids: List[int],
        *,
        include_conversions: bool = False,
    ) -> List[GroupStatistic]:
        """Статистика по группам кампании (от 1 до 5000 ID).

        ``include_conversions=True`` добавляет конверсии групп (``StatsData.conversions``).

        Право ключа: ``stats.read``.
        """
        return await self._http.execute(
            ops.group_statistics(
                self._account_id,
                campaign_id,
                date_from,
                date_to,
                group_ids,
                include_conversions=include_conversions,
            )
        )

    async def creatives(
        self, campaign_id: int, date_from: str, date_to: str, creative_ids: List[int]
    ) -> List[CreativeStatistic]:
        """Статистика по креативам кампании (от 1 до 5000 ID).

        Право ключа: ``stats.read``.
        """
        return await self._http.execute(
            ops.creative_statistics(
                self._account_id, campaign_id, date_from, date_to, creative_ids
            )
        )


class AsyncUserResource(_AsyncResource):
    """Пользователи аккаунта."""

    async def list(self) -> List[User]:
        """Список пользователей (``GET /v1/account/{accountID}/users``).

        Право ключа: ``account.read``.
        """
        return await self._http.execute(ops.list_users(self._account_id))

    async def add(self, user_id: int, role: Union[str, UserRole]) -> None:
        """Добавить пользователя (``POST /v1/account/{accountID}/add-user``).

        Право ключа: ``account.write``.
        """
        await self._http.execute(ops.add_user(self._account_id, user_id, role))

    async def set_role(self, user_id: int, role: Union[str, UserRole]) -> None:
        """Изменить роль пользователя (``POST /v1/account/{accountID}/set-user-role``).

        Право ключа: ``account.write``.
        """
        await self._http.execute(ops.set_user_role(self._account_id, user_id, role))

    async def delete(self, user_id: int) -> None:
        """Удалить пользователя (``DELETE /v1/account/{accountID}/delete-user/{userID}``).

        Право ключа: ``account.write``.
        """
        await self._http.execute(ops.delete_user(self._account_id, user_id))


class AsyncCounterResource(_AsyncResource):
    """Счётчики сайта и их цели.

    Лимит API — **10 запросов в минуту на каждый метод** (у остальных методов API —
    500). При превышении API отвечает 429, и транспорт повторяет запрос с паузой
    (``Retry-After`` или экспоненциальная задержка, не больше ``max_retries`` раз).
    В API у списков нет ``total``: у страниц ``total == 0``, а следующая страница
    есть, если текущая заполнена целиком.
    """

    async def list(
        self,
        limit: int = ops.COUNTERS_DEFAULT_LIMIT,
        page: int = 1,
        with_favicon: bool = False,
    ) -> PaginatedResult[Counter]:
        """Страница счётчиков аккаунта (``GET /v1/account/{accountID}/pixel/counters``).

        ``limit`` — от 1 до 200 (по умолчанию 100, как в API), ``page`` — от 1; вне
        границ — :class:`~avito_ads.exceptions.ValidationError` до запроса.
        ``with_favicon=True`` добавляет иконки сайтов (``Counter.favicon``).
        ``total`` API не возвращает — у результата он ``0``; следующая страница есть,
        если пришло ровно ``limit`` счётчиков (``has_next_page()``).

        Лимит API — 10 запросов в минуту. Право ключа: ``counter.read``.
        """
        return await self._http.execute(
            ops.list_counters(self._account_id, limit, page, with_favicon)
        )

    def iterate(
        self, limit: int = ops.COUNTERS_ITERATE_LIMIT, with_favicon: bool = False
    ) -> AsyncIterator[Counter]:
        """Асинхронный перебор всех счётчиков по всем страницам.

        Следующая страница запрашивается, пока пришло ровно ``limit`` счётчиков.
        По умолчанию ``limit = 200`` — наибольший в API: лимит метода — 10 запросов
        в минуту, и при большом числе страниц SDK ждёт по ответу 429.

        Право ключа: ``counter.read``.
        """
        ops.assert_counters_page(limit, 1)

        async def loader(page: int) -> PaginatedResult[Counter]:
            return await self._http.execute(
                ops.list_counters(self._account_id, limit, page, with_favicon)
            )

        return iterate_numbered_pages_async(loader)

    async def create(self, main_domain: str, name: Optional[str] = None) -> int:
        """Создаёт счётчик для сайта и возвращает его ID (``POST …/pixel/counters``).

        ``main_domain`` — основной домен сайта с протоколом ``http`` или ``https``, до
        100 символов. ``name`` — имя счётчика до 100 символов; не задано — в запрос не
        передаётся, и API возьмёт заголовок сайта или домен. Длину и протокол проверяет
        API (ответ 400 — ``BadRequestError``). Вместе со счётчиком API создаёт цель «Визит».

        Лимит API — 10 запросов в минуту. Право ключа: ``counter.write``.
        """
        return await self._http.execute(ops.create_counter(self._account_id, main_domain, name))

    async def update(
        self,
        counter_id: int,
        *,
        name: Optional[str] = None,
        ecom_enabled: Optional[bool] = None,
        data_layer_name: Optional[str] = None,
    ) -> None:
        """Изменяет счётчик (``PATCH …/pixel/counters/{counterID}``); API отвечает 204.

        В запрос попадают только заданные поля (``None`` — не менять). Если не задано
        ни одно — :class:`~avito_ads.exceptions.ValidationError` до запроса (пустой
        запрос API отклоняет). ``name`` и ``data_layer_name`` — до 100 символов;
        ``ecom_enabled`` — сбор событий электронной торговли. Имя слоя данных нельзя
        сбросить к значению по умолчанию — только заменить другим.

        Лимит API — 10 запросов в минуту. Право ключа: ``counter.write``.
        """
        await self._http.execute(
            ops.update_counter(
                self._account_id, counter_id, name, ecom_enabled, data_layer_name
            )
        )

    async def list_goals(
        self, counter_id: int, limit: int = ops.COUNTERS_DEFAULT_LIMIT, page: int = 1
    ) -> PaginatedResult[CounterGoal]:
        """Страница целей счётчика (``GET …/pixel/counters/{counterID}/goals``).

        Условия срабатывания — в ``CounterGoal.occurrence_condition``. ``limit`` — от 1
        до 200 (по умолчанию 100), ``page`` — от 1; вне границ —
        :class:`~avito_ads.exceptions.ValidationError` до запроса. ``total`` API не
        возвращает — у результата он ``0``; следующая страница есть, если пришло ровно
        ``limit`` целей.

        Лимит API — 10 запросов в минуту. Право ключа: ``counter.read``.
        """
        return await self._http.execute(
            ops.list_counter_goals(self._account_id, counter_id, limit, page)
        )

    def iterate_goals(
        self, counter_id: int, limit: int = ops.COUNTERS_ITERATE_LIMIT
    ) -> AsyncIterator[CounterGoal]:
        """Асинхронный перебор всех целей счётчика по всем страницам.

        Следующая страница запрашивается, пока пришло ровно ``limit`` целей.
        По умолчанию ``limit = 200``: лимит метода — 10 запросов в минуту, и при большом
        числе страниц SDK ждёт по ответу 429.

        Право ключа: ``counter.read``.
        """
        ops.assert_counters_page(limit, 1)

        async def loader(page: int) -> PaginatedResult[CounterGoal]:
            return await self._http.execute(
                ops.list_counter_goals(self._account_id, counter_id, limit, page)
            )

        return iterate_numbered_pages_async(loader)

    async def create_goal(
        self,
        counter_id: int,
        name: str,
        target_type: Union[str, CounterGoalTargetType],
        condition: Union[CounterGoalCondition, Mapping[str, Any]],
    ) -> int:
        """Создаёт цель счётчика и возвращает её ID (``POST …/pixel/counters/{counterID}/goals``).

        ``name`` — название цели, от 1 до 100 символов. ``target_type`` — элемент
        :class:`~avito_ads.enums.CounterGoalTargetType` или строка (передаётся как есть).
        ``condition`` — условие срабатывания: ``CounterGoalCondition.page_view(url)``,
        ``CounterGoalCondition.js_event(name)``, ``CounterGoalCondition.visit()`` или
        готовый словарь ``occurrenceCondition`` (передаётся без проверки).

        Цель «Визит» API создаёт вместе со счётчиком, цели электронной торговли — сам при
        получении событий.

        Лимит API — 10 запросов в минуту. Право ключа: ``counter.write``.
        """
        return await self._http.execute(
            ops.create_counter_goal(self._account_id, counter_id, name, target_type, condition)
        )

    async def update_goal(
        self,
        counter_id: int,
        goal_id: int,
        *,
        name: Optional[str] = None,
        target_type: Union[str, CounterGoalTargetType, None] = None,
    ) -> None:
        """Изменяет название или тип цели (``PATCH …/goals/{goalID}``); API отвечает 204.

        В запрос попадают только заданные поля (``None`` — не менять). Если не задано
        ни одно — :class:`~avito_ads.exceptions.ValidationError` до запроса. Условие
        срабатывания цели не меняется.

        Лимит API — 10 запросов в минуту. Право ключа: ``counter.write``.
        """
        await self._http.execute(
            ops.update_counter_goal(self._account_id, counter_id, goal_id, name, target_type)
        )


__all__ = [
    "AsyncAccountResource",
    "AsyncChildAccountResource",
    "AsyncAdvertiserResource",
    "AsyncContractResource",
    "AsyncCampaignResource",
    "AsyncGroupResource",
    "AsyncCreativeResource",
    "AsyncStatisticsResource",
    "AsyncUserResource",
    "AsyncCounterResource",
]
