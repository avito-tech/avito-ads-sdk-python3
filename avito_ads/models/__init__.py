"""Типизированные модели ответов API."""

from __future__ import annotations

from .account import Account, Balance
from .advertiser import Advertiser
from .base import Model
from .campaign import Campaign, CampaignGoals
from .child_account import ChildAccount
from .contract import Contract
from .counter import Counter, CounterGoal, CounterGoalCondition
from .created import (
    CreatedAccount,
    CreatedAdvertiser,
    CreatedChildAccount,
    CreatedContract,
)
from .creative import Creative, KKTUFieldValue
from .entity_tree import CampaignTreeNode, CreativeTreeNode, EntityTree, GroupTreeNode
from .group import FrequencyRule, Group, GroupBidding
from .landing import Landing
from .statistics import (
    CampaignStatistic,
    CampaignStatisticResult,
    ConversionData,
    Conversions,
    CreativeStatistic,
    CustomGoal,
    EntityStatistic,
    GroupStatistic,
    StatsData,
)
from .user import User

__all__ = [
    "Model",
    "Account",
    "Balance",
    "Advertiser",
    "Campaign",
    "CampaignGoals",
    "Landing",
    "ChildAccount",
    "Contract",
    "Counter",
    "CounterGoal",
    "CounterGoalCondition",
    "CreatedAccount",
    "CreatedAdvertiser",
    "CreatedChildAccount",
    "CreatedContract",
    "Creative",
    "KKTUFieldValue",
    "Group",
    "GroupBidding",
    "FrequencyRule",
    "EntityTree",
    "CampaignTreeNode",
    "GroupTreeNode",
    "CreativeTreeNode",
    "CampaignStatistic",
    "CampaignStatisticResult",
    "ConversionData",
    "Conversions",
    "CreativeStatistic",
    "CustomGoal",
    "EntityStatistic",
    "GroupStatistic",
    "StatsData",
    "User",
]
