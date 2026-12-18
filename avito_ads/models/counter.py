"""Модели счётчиков сайта и их целей."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..enums import CounterGoalOccurrenceType
from .base import Model


class CounterGoalCondition(Model):
    """Условие срабатывания цели счётчика (``occurrenceCondition``).

    В ответе API — условие существующей цели: ``occurrence_type`` и поле, которое
    ему нужно (``watch_page_url``, ``goal_name`` или ``ecom_event_name``); ``None`` —
    поля нет в ответе или оно ``null``. Тип события возвращается строкой как есть;
    известные значения — в :class:`~avito_ads.enums.CounterGoalOccurrenceType`.

    Для создания цели условие собирают конструкторами :meth:`page_view`,
    :meth:`js_event` и :meth:`visit` — они передают канонические значения
    ``pageView``, ``jsGoal`` и ``visit``.
    """

    @classmethod
    def page_view(cls, url: str) -> "CounterGoalCondition":
        """Просмотр страницы: цель срабатывает на адресах, подходящих под маску ``url``.

        Маска — от 1 до 3000 символов после удаления пробелов по краям (проверяет API).
        """
        return cls(
            {"occurrenceType": CounterGoalOccurrenceType.PAGE_VIEW, "watchPageUrl": url}
        )

    @classmethod
    def js_event(cls, name: str) -> "CounterGoalCondition":
        """JS-событие: цель срабатывает, когда код на сайте отправляет событие ``name``.

        Имя — от 1 до 100 символов после удаления пробелов по краям (проверяет API).
        """
        return cls({"occurrenceType": CounterGoalOccurrenceType.JS_GOAL, "goalName": name})

    @classmethod
    def visit(cls) -> "CounterGoalCondition":
        """Визит на сайт.

        Цель «Визит» API создаёт вместе со счётчиком — отдельно её обычно создавать не нужно.
        """
        return cls({"occurrenceType": CounterGoalOccurrenceType.VISIT})

    def to_dict(self) -> Dict[str, Any]:
        """Тело условия для запроса создания цели (копия, без пустых полей)."""
        return {key: value for key, value in self._data.items() if value is not None}

    @property
    def occurrence_type(self) -> Optional[str]:
        """Тип события (``occurrenceType``): ``pageView``, ``jsGoal``, ``visit``, ``ecom``.

        См. :class:`~avito_ads.enums.CounterGoalOccurrenceType`; другое значение
        возвращается строкой как есть.
        """
        return self._str("occurrenceType")

    @property
    def watch_page_url(self) -> Optional[str]:
        """Маска URL для просмотра страницы (``watchPageUrl``); ``None`` — нет."""
        return self._str("watchPageUrl")

    @property
    def goal_name(self) -> Optional[str]:
        """Имя JS-события (``goalName``); ``None`` — нет."""
        return self._str("goalName")

    @property
    def ecom_event_name(self) -> Optional[str]:
        """Тип события электронной торговли (``ecomEventName``); ``None`` — нет."""
        return self._str("ecomEventName")


class Counter(Model):
    """Счётчик сайта.

    Поля только для чтения; даты — строкой, как пришли из API. ``status``
    возвращается строкой как есть: новое значение API не вызывает ошибку. Известные
    значения — в :class:`~avito_ads.enums.CounterStatus`.
    """

    @property
    def id(self) -> Optional[int]:
        """ID счётчика."""
        return self._int("id")

    @property
    def account_id(self) -> Optional[int]:
        """ID аккаунта (``accountID``)."""
        return self._int("accountID")

    @property
    def name(self) -> Optional[str]:
        """Имя счётчика."""
        return self._str("name")

    @property
    def main_domain(self) -> Optional[str]:
        """Основной домен сайта с протоколом (``mainDomain``)."""
        return self._str("mainDomain")

    @property
    def domains(self) -> List[str]:
        """Домены сайта; ``[]`` — нет в ответе."""
        return self._str_list("domains")

    @property
    def status(self) -> Optional[str]:
        """Статус поступления событий: ``active``, ``no_data``, ``unknown``.

        ``active`` — события приходят; ``no_data`` — событий ещё не было или последнее
        старше семи дней: проверьте, что код счётчика установлен на сайте, данные могут
        появиться не сразу; ``unknown`` — статус не определён.
        См. :class:`~avito_ads.enums.CounterStatus`.
        """
        return self._str("status")

    @property
    def created_at(self) -> Optional[str]:
        """Дата и время создания (``createdAt``, RFC 3339)."""
        return self._str("createdAt")

    @property
    def last_event_at(self) -> Optional[str]:
        """Дата и время последнего события (``lastEventAt``, RFC 3339).

        ``None`` — событий не было.
        """
        return self._str("lastEventAt")

    @property
    def favicon(self) -> Optional[str]:
        """Иконка сайта в формате data URI.

        Приходит, только если список запрошен с ``with_favicon=True`` и иконка доступна;
        иначе ``None``.
        """
        return self._str("favicon")

    @property
    def ecom_enabled(self) -> Optional[bool]:
        """Включён ли сбор событий электронной торговли (``ecomEnabled``).

        ``None`` — API не вернул значение (не то же, что ``False``).
        """
        return self._bool("ecomEnabled")

    @property
    def data_layer_name(self) -> Optional[str]:
        """Имя слоя данных (``dataLayerName``); ``None`` — используется имя по умолчанию."""
        return self._str("dataLayerName")


class CounterGoal(Model):
    """Цель счётчика.

    ``target_type`` и ``status`` возвращаются строкой как есть: новые значения API
    не вызывают ошибку. Известные значения — в
    :class:`~avito_ads.enums.CounterGoalTargetType` и
    :class:`~avito_ads.enums.CounterGoalStatus`.
    """

    @property
    def id(self) -> Optional[int]:
        """ID цели."""
        return self._int("id")

    @property
    def counter_id(self) -> Optional[int]:
        """ID счётчика (``counterID``)."""
        return self._int("counterID")

    @property
    def name(self) -> Optional[str]:
        """Название цели."""
        return self._str("name")

    @property
    def target_type(self) -> Optional[str]:
        """Тип цели (``targetType``): ``purchase``, ``contact``, ``visit`` и др.

        ``unknown`` — тип не определён. См. :class:`~avito_ads.enums.CounterGoalTargetType`.
        """
        return self._str("targetType")

    @property
    def status(self) -> Optional[str]:
        """Статус цели: ``active``, ``no_data``, ``unknown``.

        См. :class:`~avito_ads.enums.CounterGoalStatus`; другое значение возвращается
        строкой как есть.
        """
        return self._str("status")

    @property
    def last_event_at(self) -> Optional[str]:
        """Дата последнего события (``lastEventAt``, RFC 3339); ``None`` — событий не было."""
        return self._str("lastEventAt")

    @property
    def occurrence_condition(self) -> Optional[CounterGoalCondition]:
        """Условие срабатывания (``occurrenceCondition``); ``None`` — нет в ответе."""
        return self._model("occurrenceCondition", CounterGoalCondition)
