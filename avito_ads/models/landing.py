"""Модель посадочной страницы кампании и креатива."""

from __future__ import annotations

from typing import Optional

from .base import Model


class Landing(Model):
    """Посадочная страница (``landing`` у кампании и креатива).

    Поля только для чтения. ``target_type`` возвращается строкой как есть: новые
    типы, добавленные в API, не вызывают ошибку. Известные значения — в
    :class:`~avito_ads.enums.LandingTargetType`.
    """

    @property
    def id(self) -> Optional[int]:
        """ID посадочной страницы."""
        return self._int("id")

    @property
    def account_id(self) -> Optional[int]:
        """ID аккаунта (``accountId``)."""
        return self._int("accountId")

    @property
    def link(self) -> Optional[str]:
        """Готовая актуальная ссылка для перехода на посадочную страницу."""
        return self._str("link")

    @property
    def status(self) -> Optional[str]:
        """Статус посадочной страницы."""
        return self._str("status")

    @property
    def target_type(self) -> Optional[str]:
        """Тип цели: ``external``, ``item``, ``user_profile``, ``brands_profile``, ``brandspace``.

        См. :class:`~avito_ads.enums.LandingTargetType`.
        """
        return self._str("targetType")

    @property
    def counter_id(self) -> Optional[int]:
        """ID счётчика (``counterId``); ``None`` — счётчика нет."""
        return self._int("counterId")

    @property
    def resolved_url(self) -> Optional[str]:
        """Итоговый адрес посадочной страницы (``resolvedUrl``); может отсутствовать."""
        return self._str("resolvedUrl")

    @property
    def inherits_parent_landing(self) -> bool:
        """Наследует ли страница посадочную кампании (``inheritsParentLanding``).

        При ``false`` API может не передавать поле — тогда тоже ``False``.
        """
        return self._bool("inheritsParentLanding") or False
