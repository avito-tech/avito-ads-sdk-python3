"""Дерево кампаний, групп и креативов аккаунта (``GET /v1/account/{accountID}/entity-tree``)."""

from __future__ import annotations

from typing import List, Optional

from .base import Model


class CreativeTreeNode(Model):
    """Креатив в дереве: ID и название."""

    @property
    def id(self) -> Optional[int]:
        return self._int("id")

    @property
    def name(self) -> Optional[str]:
        return self._str("name")


class GroupTreeNode(Model):
    """Группа в дереве: ID, название и креативы."""

    @property
    def id(self) -> Optional[int]:
        return self._int("id")

    @property
    def name(self) -> Optional[str]:
        return self._str("name")

    @property
    def creatives(self) -> List[CreativeTreeNode]:
        """Креативы группы (``[]``, если их нет)."""
        return self._models("creatives", CreativeTreeNode)


class CampaignTreeNode(Model):
    """Кампания в дереве: ID, название и группы."""

    @property
    def id(self) -> Optional[int]:
        return self._int("id")

    @property
    def name(self) -> Optional[str]:
        return self._str("name")

    @property
    def groups(self) -> List[GroupTreeNode]:
        """Группы кампании (``[]``, если их нет)."""
        return self._models("groups", GroupTreeNode)


class EntityTree(Model):
    """Дерево кампаний → групп → креативов с ID и названиями."""

    @property
    def campaigns(self) -> List[CampaignTreeNode]:
        """Кампании дерева. Порядок может не совпадать с порядком переданных ID."""
        return self._models("campaigns", CampaignTreeNode)
