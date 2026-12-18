"""Изменения swagger 1.8.0: счётчики и цели (``client.counters``), PATCH и ответ 204."""

from __future__ import annotations

import json

import pytest

from avito_ads import (
    ApiError,
    Counter,
    CounterGoal,
    CounterGoalCondition,
    CounterGoalOccurrenceType,
    CounterGoalStatus,
    CounterGoalTargetType,
    CounterStatus,
    PaginatedResult,
    RateLimitError,
    ValidationError,
)

from ..conftest import ACCT_PATH, MockRouter, call, collect

COUNTERS_PATH = f"{ACCT_PATH}/pixel/counters"

COUNTER = {
    "id": 3771894,
    "accountID": 123456789,
    "name": "Мой сайт",
    "mainDomain": "https://example.com",
    "domains": ["example.com", "www.example.com"],
    "status": "active",
    "createdAt": "2026-10-02T11:21:04.16+03:00",
    "lastEventAt": "2026-12-17T10:00:00+03:00",
    "favicon": "data:image/vnd.microsoft.icon;base64,AAAB",
    "ecomEnabled": True,
    "dataLayerName": "myLayer",
}

COUNTER_EMPTY = {
    "id": 2,
    "accountID": 123456789,
    "name": "Без событий",
    "mainDomain": "https://example.org",
    "domains": ["example.org"],
    "status": "brand_new_status",
    "createdAt": "2026-10-02T11:21:04+03:00",
    "lastEventAt": None,
    "favicon": None,
    "ecomEnabled": None,
    "dataLayerName": None,
}

GOAL_PAGE_VIEW = {
    "id": 10,
    "counterID": 3771894,
    "name": "Покупка",
    "targetType": "purchase",
    "status": "no_data",
    "lastEventAt": None,
    "occurrenceCondition": {
        "occurrenceType": "pageView",
        "watchPageUrl": "https://example.com/thanks*",
        "goalName": None,
        "ecomEventName": None,
    },
}

GOAL_UNKNOWN = {
    "id": 11,
    "counterID": 3771894,
    "name": "Странная цель",
    "targetType": "unknown",
    "status": "paused_by_robot",
    "lastEventAt": "2026-12-01T00:00:00.5+03:00",
    "occurrenceCondition": None,
}


def counters_router(*pages, headers=None):
    router = MockRouter()
    router.add_token()
    for page in pages:
        router.add("GET", COUNTERS_PATH, json={"counters": page}, headers=headers)
    return router


def api_requests(router):
    """Запросы к API без запроса токена."""
    return [r for r in router.requests if r.url.path != "/token"]


# --- Модели и перечисления ----------------------------------------------------


def test_counter_model_all_fields():
    counter = Counter.from_dict(COUNTER)
    assert (counter.id, counter.account_id) == (3771894, 123456789)
    assert counter.name == "Мой сайт"
    assert counter.main_domain == "https://example.com"
    assert counter.domains == ["example.com", "www.example.com"]
    assert counter.status == CounterStatus.ACTIVE
    assert counter.created_at == "2026-10-02T11:21:04.16+03:00"
    assert counter.last_event_at == "2026-12-17T10:00:00+03:00"
    assert counter.favicon == "data:image/vnd.microsoft.icon;base64,AAAB"
    assert counter.ecom_enabled is True
    assert counter.data_layer_name == "myLayer"


def test_counter_model_null_fields_and_unknown_status():
    counter = Counter.from_dict(COUNTER_EMPTY)
    assert counter.status == "brand_new_status"
    assert counter.last_event_at is None
    assert counter.favicon is None
    assert counter.ecom_enabled is None  # нет значения — не False
    assert counter.data_layer_name is None

    assert Counter.from_dict({"ecomEnabled": False}).ecom_enabled is False
    assert Counter.from_dict({"dataLayerName": ""}).data_layer_name == ""
    assert Counter.from_dict({}).domains == []


def test_goal_model_and_condition():
    goal = CounterGoal.from_dict(GOAL_PAGE_VIEW)
    assert (goal.id, goal.counter_id) == (10, 3771894)
    assert goal.name == "Покупка"
    assert goal.target_type == CounterGoalTargetType.PURCHASE
    assert goal.status == CounterGoalStatus.NO_DATA
    assert goal.last_event_at is None

    condition = goal.occurrence_condition
    assert isinstance(condition, CounterGoalCondition)
    assert condition.occurrence_type == CounterGoalOccurrenceType.PAGE_VIEW
    assert condition.watch_page_url == "https://example.com/thanks*"
    assert condition.goal_name is None
    assert condition.ecom_event_name is None


def test_goal_model_unknown_values_and_null_condition():
    goal = CounterGoal.from_dict(GOAL_UNKNOWN)
    assert goal.target_type == "unknown"
    assert goal.status == "paused_by_robot"
    assert goal.last_event_at == "2026-12-01T00:00:00.5+03:00"
    assert goal.occurrence_condition is None

    ecom = CounterGoalCondition.from_dict({"occurrenceType": "ecom", "ecomEventName": "purchase"})
    assert ecom.occurrence_type == CounterGoalOccurrenceType.ECOM
    assert ecom.ecom_event_name == "purchase"
    assert CounterGoalCondition.from_dict({"occurrenceType": "new_type"}).occurrence_type == (
        "new_type"
    )


def test_counter_enums_and_constants():
    assert CounterStatus.values() == ["unknown", "active", "no_data"]
    assert CounterGoalTargetType.values() == [
        "purchase", "subscription", "application_filling_out", "contact", "registration",
        "visit", "ecom",
    ]
    assert (
        CounterGoalOccurrenceType.PAGE_VIEW,
        CounterGoalOccurrenceType.JS_GOAL,
        CounterGoalOccurrenceType.VISIT,
        CounterGoalOccurrenceType.ECOM,
    ) == ("pageView", "jsGoal", "visit", "ecom")
    assert (
        CounterGoalStatus.ACTIVE, CounterGoalStatus.NO_DATA, CounterGoalStatus.UNKNOWN,
    ) == ("active", "no_data", "unknown")


def test_condition_constructors_send_canonical_values():
    assert CounterGoalCondition.page_view("https://example.com/cart*").to_dict() == {
        "occurrenceType": "pageView", "watchPageUrl": "https://example.com/cart*",
    }
    assert CounterGoalCondition.js_event("sdk_python").to_dict() == {
        "occurrenceType": "jsGoal", "goalName": "sdk_python",
    }
    assert CounterGoalCondition.visit().to_dict() == {"occurrenceType": "visit"}
    # Условие из ответа API: null-поля в тело не попадают
    condition = CounterGoal.from_dict(GOAL_PAGE_VIEW).occurrence_condition
    assert condition is not None
    assert condition.to_dict() == {
        "occurrenceType": "pageView", "watchPageUrl": "https://example.com/thanks*",
    }


# --- Список счётчиков ---------------------------------------------------------


async def test_list_counters_defaults(clients):
    router = counters_router([COUNTER, COUNTER_EMPTY], headers={"Api-Point-Balance": "995"})
    client = clients(router)

    page = await call(client.counters.list())
    request = router.last
    assert request.method == "GET"
    assert request.url.path == COUNTERS_PATH
    assert request.url.query == b"page=1&limit=100"
    assert request.content == b""

    assert isinstance(page, PaginatedResult)
    assert [c.id for c in page] == [3771894, 2]
    assert all(isinstance(c, Counter) for c in page)
    assert page.total == 0  # API не возвращает total
    assert (page.page, page.limit) == (1, 100)
    assert page.api_point_balance == 995
    assert page.has_next_page() is False


async def test_list_counters_with_favicon_and_paging(clients):
    router = counters_router([COUNTER])
    client = clients(router)

    page = await call(client.counters.list(limit=1, page=3, with_favicon=True))
    assert router.last.url.query == b"page=3&limit=1&withFavicon=true"
    assert page.has_next_page() is True  # пришло ровно limit

    await call(client.counters.list(limit=200, with_favicon=False))
    assert router.last.url.query == b"page=1&limit=200"


@pytest.mark.parametrize("kwargs", [{"limit": 0}, {"limit": 201}, {"page": 0}, {"page": -1}])
async def test_list_counters_validates_before_request(clients, kwargs):
    router = counters_router([])
    client = clients(router)

    with pytest.raises(ValidationError):
        await call(client.counters.list(**kwargs))
    with pytest.raises(ValidationError):
        await call(client.counters.list_goals(5, **kwargs))
    assert router.requests == []


async def test_list_counters_tolerates_missing_list(clients):
    router = MockRouter()
    router.add_token()
    router.add("GET", COUNTERS_PATH, json={})
    client = clients(router)

    page = await call(client.counters.list())
    assert page.items == []
    assert page.has_next_page() is False


async def test_list_counters_waits_on_429(clients):
    router = MockRouter()
    router.add_token()
    router.add("GET", COUNTERS_PATH, json={"message": "limit"}, status=429,
               headers={"Retry-After": "0"})
    router.add("GET", COUNTERS_PATH, json={"counters": [COUNTER]})
    client = clients(router)

    page = await call(client.counters.list())
    assert [c.id for c in page] == [3771894]
    assert len(api_requests(router)) == 2


async def test_list_counters_429_after_retries(clients):
    router = MockRouter()
    router.add_token()
    router.add("GET", COUNTERS_PATH, json={"message": "limit"}, status=429)
    client = clients(router, max_retries=1)

    with pytest.raises(RateLimitError):
        await call(client.counters.list())


# --- Обход страниц ------------------------------------------------------------


async def test_iterate_counters_stops_on_incomplete_page(clients):
    c = [{**COUNTER, "id": i} for i in range(1, 6)]
    router = counters_router(c[0:2], c[2:4], c[4:5])
    client = clients(router)

    items = await collect(client.counters.iterate(limit=2, with_favicon=True))
    assert [x.id for x in items] == [1, 2, 3, 4, 5]
    queries = [r.url.query for r in api_requests(router)]
    assert queries == [
        b"page=1&limit=2&withFavicon=true",
        b"page=2&limit=2&withFavicon=true",
        b"page=3&limit=2&withFavicon=true",
    ]


async def test_iterate_counters_stops_on_empty_page(clients):
    c = [{**COUNTER, "id": i} for i in range(1, 3)]
    router = counters_router(c, [])
    client = clients(router)

    items = await collect(client.counters.iterate(limit=2))
    assert [x.id for x in items] == [1, 2]
    assert len(api_requests(router)) == 2


async def test_iterate_counters_default_limit_is_200(clients):
    router = counters_router([COUNTER])
    client = clients(router)

    items = await collect(client.counters.iterate())
    assert len(items) == 1
    assert [r.url.query for r in api_requests(router)] == [b"page=1&limit=200"]


@pytest.mark.parametrize("limit", [0, 201])
def test_iterate_validates_limit_on_call(clients, limit):
    router = counters_router([])
    client = clients(router)

    with pytest.raises(ValidationError):
        client.counters.iterate(limit=limit)
    with pytest.raises(ValidationError):
        client.counters.iterate_goals(5, limit=limit)
    assert router.requests == []


async def test_iterate_goals_stops_on_incomplete_page(clients):
    path = f"{COUNTERS_PATH}/77/goals"
    router = MockRouter()
    router.add_token()
    router.add("GET", path, json={"goals": [GOAL_PAGE_VIEW, GOAL_UNKNOWN]})
    router.add("GET", path, json={"goals": [{**GOAL_PAGE_VIEW, "id": 12}]})
    client = clients(router)

    goals = await collect(client.counters.iterate_goals(77, limit=2))
    assert [g.id for g in goals] == [10, 11, 12]
    assert [r.url.query for r in api_requests(router)] == [
        b"page=1&limit=2",
        b"page=2&limit=2",
    ]


# --- Создание и изменение счётчика -------------------------------------------


async def test_create_counter_without_name(clients):
    router = MockRouter()
    router.add_token()
    router.add("POST", COUNTERS_PATH, json={"createdID": 555})
    client = clients(router)

    created = await call(client.counters.create("https://example.com"))
    assert created == 555
    assert router.last.method == "POST"
    assert router.last_body() == {"mainDomain": "https://example.com"}
    assert router.last.headers["Content-Type"] == "application/json"


async def test_create_counter_with_name(clients):
    router = MockRouter()
    router.add_token()
    router.add("POST", COUNTERS_PATH, json={"createdID": 556})
    client = clients(router)

    created = await call(client.counters.create("https://example.com", name="SDK 1.8.0 check"))
    assert created == 556
    assert router.last_body() == {"mainDomain": "https://example.com", "name": "SDK 1.8.0 check"}


@pytest.mark.parametrize("body", [{}, {"createdID": None}, {"createdID": "abc"}])
async def test_create_counter_without_created_id_raises(clients, body):
    router = MockRouter()
    router.add_token()
    router.add("POST", COUNTERS_PATH, json=body)
    client = clients(router)

    with pytest.raises(ApiError):
        await call(client.counters.create("https://example.com"))


async def test_update_counter_patch_204(clients):
    router = MockRouter()
    router.add_token()
    router.add("PATCH", f"{COUNTERS_PATH}/77", status=204)
    client = clients(router)

    result = await call(client.counters.update(77, name="Новое имя"))
    assert result is None
    request = router.last
    assert request.method == "PATCH"
    assert request.url.path == f"{COUNTERS_PATH}/77"
    assert request.headers["Content-Type"] == "application/json"
    assert router.last_body() == {"name": "Новое имя"}

    await call(client.counters.update(77, ecom_enabled=False))
    assert router.last_body() == {"ecomEnabled": False}  # False передаётся, а не пропускается

    await call(
        client.counters.update(77, name="Имя", ecom_enabled=True, data_layer_name="myLayer")
    )
    assert router.last_body() == {"name": "Имя", "ecomEnabled": True, "dataLayerName": "myLayer"}


async def test_update_counter_without_fields_raises_before_request(clients):
    router = MockRouter()
    router.add_token()
    client = clients(router)

    with pytest.raises(ValidationError, match="хотя бы одно поле"):
        await call(client.counters.update(77))
    with pytest.raises(ValidationError):
        await call(client.counters.update(77, name=None, ecom_enabled=None, data_layer_name=None))
    assert router.requests == []


# --- Цели ---------------------------------------------------------------------


async def test_list_goals(clients):
    path = f"{COUNTERS_PATH}/3771894/goals"
    router = MockRouter()
    router.add_token()
    router.add("GET", path, json={"goals": [GOAL_PAGE_VIEW, GOAL_UNKNOWN]})
    client = clients(router)

    page = await call(client.counters.list_goals(3771894))
    assert router.last.method == "GET"
    assert router.last.url.path == path
    assert router.last.url.query == b"page=1&limit=100"
    assert router.last.content == b""

    assert [g.id for g in page] == [10, 11]
    assert all(isinstance(g, CounterGoal) for g in page)
    assert page.total == 0
    assert page.has_next_page() is False
    assert page.items[0].occurrence_condition is not None
    assert page.items[1].occurrence_condition is None

    await call(client.counters.list_goals(3771894, limit=150, page=2))
    assert router.last.url.query == b"page=2&limit=150"


@pytest.mark.parametrize(
    ("condition", "expected"),
    [
        (
            CounterGoalCondition.page_view("https://example.com/thanks*"),
            {"occurrenceType": "pageView", "watchPageUrl": "https://example.com/thanks*"},
        ),
        (
            CounterGoalCondition.js_event("sdk_python"),
            {"occurrenceType": "jsGoal", "goalName": "sdk_python"},
        ),
        (CounterGoalCondition.visit(), {"occurrenceType": "visit"}),
        # сырое условие словарём передаётся как есть
        (
            {"occurrenceType": "js_goal", "goalName": "raw"},
            {"occurrenceType": "js_goal", "goalName": "raw"},
        ),
        ({"goalName": "auto"}, {"goalName": "auto"}),
    ],
)
async def test_create_goal_body(clients, condition, expected):
    path = f"{COUNTERS_PATH}/77/goals"
    router = MockRouter()
    router.add_token()
    router.add("POST", path, json={"createdID": 901})
    client = clients(router)

    created = await call(
        client.counters.create_goal(77, "Цель", CounterGoalTargetType.PURCHASE, condition)
    )
    assert created == 901
    assert router.last.method == "POST"
    assert router.last.url.path == path
    assert router.last_body() == {
        "name": "Цель",
        "targetType": "purchase",
        "occurrenceCondition": expected,
    }


async def test_create_goal_target_type_string_passes_as_is(clients):
    router = MockRouter()
    router.add_token()
    router.add("POST", f"{COUNTERS_PATH}/77/goals", json={"createdID": 902})
    client = clients(router)

    await call(client.counters.create_goal(77, "Цель", "contact", CounterGoalCondition.visit()))
    assert router.last_body()["targetType"] == "contact"
    await call(client.counters.create_goal(77, "Цель", "future_type", {"occurrenceType": "visit"}))
    assert router.last_body()["targetType"] == "future_type"


async def test_create_goal_rejects_bad_condition_type(clients):
    router = MockRouter()
    router.add_token()
    client = clients(router)

    with pytest.raises(ValidationError, match="CounterGoalCondition"):
        await call(client.counters.create_goal(77, "Цель", "contact", "visit"))
    assert router.requests == []


async def test_update_goal_patch_204(clients):
    path = f"{COUNTERS_PATH}/77/goals/10"
    router = MockRouter()
    router.add_token()
    router.add("PATCH", path, status=204, headers={"Api-Point-Balance": "980"})
    client = clients(router)

    assert await call(client.counters.update_goal(77, 10, name="Переименована")) is None
    assert router.last.method == "PATCH"
    assert router.last.url.path == path
    assert router.last_body() == {"name": "Переименована"}

    await call(client.counters.update_goal(77, 10, target_type=CounterGoalTargetType.CONTACT))
    assert router.last_body() == {"targetType": "contact"}

    await call(client.counters.update_goal(77, 10, name="Имя", target_type="registration"))
    assert router.last_body() == {"name": "Имя", "targetType": "registration"}


async def test_update_goal_without_fields_raises_before_request(clients):
    router = MockRouter()
    router.add_token()
    client = clients(router)

    with pytest.raises(ValidationError, match="name или target_type"):
        await call(client.counters.update_goal(77, 10))
    assert router.requests == []


# --- Транспорт: PATCH и 204 без тела -----------------------------------------


async def test_transport_patch_with_empty_204(clients):
    router = MockRouter()
    router.add_token()
    router.add("PATCH", f"{COUNTERS_PATH}/1", status=204, headers={"Api-Point-Balance": "7"})
    client = clients(router)

    response = await call(
        client.transport.request("PATCH", "v1/account/123456789/pixel/counters/1", {"name": "x"})
    )
    assert response.status_code == 204
    assert response.data == {}
    assert response.api_point_balance == 7
    assert router.last.method == "PATCH"
    assert json.loads(router.last.content) == {"name": "x"}
