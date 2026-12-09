"""Изменения swagger 1.6.0–1.7.1: поля кампаний, групп и креативов, дерево сущностей."""

from __future__ import annotations

import json

import pytest

from avito_ads import (
    CampaignStrategy,
    GroupAutoBidMode,
    GroupBiddingMode,
    GroupFormat,
    LandingTargetType,
)
from avito_ads.models import (
    Campaign,
    CampaignGoals,
    CampaignTreeNode,
    Creative,
    EntityTree,
    Group,
    GroupBidding,
    Landing,
)

from ..conftest import ACCT_PATH, MockRouter, call

LANDING = {
    "id": 11,
    "accountId": 22,
    "link": "https://www.avito.ru/brands/xyz",
    "status": "active",
    "targetType": "brands_profile",
    "counterId": 33,
    "resolvedUrl": "https://www.avito.ru/brands/xyz?utm=1",
    "inheritsParentLanding": True,
}


# --- Кампания -----------------------------------------------------------------


def test_campaign_strategy_goals_landing():
    campaign = Campaign.from_dict({
        "campaignStrategy": "maxConversion",
        "goals": {"clickIn": ["contacts", "subscriptions"], "clickOut": [101, 102]},
        "landing": LANDING,
    })
    assert campaign.campaign_strategy == CampaignStrategy.MAX_CONVERSION
    assert isinstance(campaign.goals, CampaignGoals)
    assert campaign.goals.click_in == ["contacts", "subscriptions"]
    assert campaign.goals.click_out == [101, 102]

    landing = campaign.landing
    assert isinstance(landing, Landing)
    assert (landing.id, landing.account_id, landing.counter_id) == (11, 22, 33)
    assert landing.link == "https://www.avito.ru/brands/xyz"
    assert landing.status == "active"
    assert landing.target_type == LandingTargetType.BRANDS_PROFILE
    assert landing.resolved_url == "https://www.avito.ru/brands/xyz?utm=1"
    assert landing.inherits_parent_landing is True


def test_campaign_absent_fields_and_unknown_strategy():
    campaign = Campaign.from_dict({"goals": None, "landing": None})
    assert campaign.campaign_strategy is None
    assert campaign.goals is None
    assert campaign.landing is None

    assert Campaign.from_dict({"campaignStrategy": "brandNew"}).campaign_strategy == "brandNew"
    goals = Campaign.from_dict({"goals": {}}).goals
    assert goals is not None
    assert (goals.click_in, goals.click_out) == ([], [])


def test_landing_optional_fields():
    landing = Landing.from_dict({
        "id": 1, "accountId": 2, "link": "https://example.com", "status": "active",
        "targetType": "new_type", "counterId": None, "resolvedUrl": None,
    })
    assert landing.target_type == "new_type"
    assert landing.counter_id is None
    assert landing.resolved_url is None
    assert landing.inherits_parent_landing is False


# --- Группа -------------------------------------------------------------------


def test_group_bidding_auto_bid():
    bidding = Group.from_dict({
        "bidding": {"mode": "autoBid", "autoBidMode": "maxBid", "price": 12.5},
    }).bidding
    assert isinstance(bidding, GroupBidding)
    assert bidding.mode == GroupBiddingMode.AUTO_BID
    assert bidding.auto_bid_mode == GroupAutoBidMode.MAX_BID
    assert bidding.price == 12.5


def test_group_bidding_min_bid_and_manual():
    min_bid = Group.from_dict({"bidding": {"mode": "autoBid", "autoBidMode": "minBid"}}).bidding
    assert min_bid is not None
    assert min_bid.price is None  # у minBid ставки нет: None, а не 0

    manual = GroupBidding.from_dict({"mode": "manual", "price": 30})
    assert manual.mode == GroupBiddingMode.MANUAL
    assert manual.auto_bid_mode is None
    assert manual.price == 30.0

    zero = GroupBidding.from_dict({"mode": "manual", "price": 0})
    assert zero.price == 0.0

    assert Group.from_dict({}).bidding is None
    assert Group.from_dict({"bidding": None}).bidding is None


def test_group_format_media_native():
    assert GroupFormat.MEDIA_NATIVE == "mediaNative"
    assert Group.from_dict({"format": "mediaNative"}).format == GroupFormat.MEDIA_NATIVE


# --- Креатив ------------------------------------------------------------------


def test_creative_landing_and_kktu_field_values():
    creative = Creative.from_dict({
        "link": "https://example.com",
        "landing": LANDING,
        "kktuFieldValues": {"kktu": "30.10.1", "docs": "a.pdf,b.pdf", "empty": ""},
    })
    assert creative.link == "https://example.com"
    assert isinstance(creative.landing, Landing)
    assert creative.landing.id == 11
    assert creative.kktu_field_values == {"kktu": "30.10.1", "docs": "a.pdf,b.pdf", "empty": ""}


def test_creative_absent_landing_and_kktu_field_values():
    creative = Creative.from_dict({"landing": None, "kktuFieldValues": None})
    assert creative.landing is None
    assert creative.kktu_field_values == {}
    assert Creative.from_dict({}).kktu_field_values == {}


def test_creative_origin_url_is_deprecated():
    creative = Creative.from_dict({"originUrl": "https://example.com/?utm=1"})
    with pytest.warns(DeprecationWarning, match="Creative.link"):
        assert creative.origin_url == "https://example.com/?utm=1"


def test_new_enum_values():
    assert CampaignStrategy.values() == ["maxClicks", "maxConversion", "maxImpressions", "maxReach"]
    assert LandingTargetType.values() == [
        "external", "item", "user_profile", "brands_profile", "brandspace",
    ]
    assert GroupBiddingMode.values() == ["manual", "autoBid"]
    assert GroupAutoBidMode.values() == ["minBid", "maxBid"]


# --- Дерево сущностей ---------------------------------------------------------

TREE = {"campaigns": [
    {"id": 1, "name": "Кампания", "groups": [
        {"id": 10, "name": "Группа", "creatives": [{"id": 100, "name": "Креатив"}]},
        {"id": 11, "name": "Пустая группа"},
    ]},
    {"id": 2, "name": "Без групп"},
]}


async def test_entity_tree_without_ids_sends_no_param(clients):
    router = MockRouter()
    router.add_token()
    router.add("GET", f"{ACCT_PATH}/entity-tree", json=TREE)
    client = clients(router)

    tree = await call(client.account.get_entity_tree())
    request = router.last
    assert request.method == "GET"
    assert request.url.query == b""
    assert request.content == b""

    assert isinstance(tree, EntityTree)
    assert [c.id for c in tree.campaigns] == [1, 2]
    first = tree.campaigns[0]
    assert isinstance(first, CampaignTreeNode)
    assert first.name == "Кампания"
    assert [(g.id, g.name) for g in first.groups] == [(10, "Группа"), (11, "Пустая группа")]
    assert [(c.id, c.name) for c in first.groups[0].creatives] == [(100, "Креатив")]
    assert first.groups[1].creatives == []
    assert tree.campaigns[1].groups == []


@pytest.mark.parametrize("ids", [[], (), None])
async def test_entity_tree_empty_ids_means_whole_account(clients, ids):
    router = MockRouter()
    router.add_token()
    router.add("GET", f"{ACCT_PATH}/entity-tree", json={"campaigns": []})
    client = clients(router)

    tree = await call(client.account.get_entity_tree(ids))
    assert router.last.url.query == b""
    assert tree.campaigns == []


async def test_entity_tree_ids_are_repeated_params(clients):
    router = MockRouter()
    router.add_token()
    router.add("GET", f"{ACCT_PATH}/entity-tree", json=TREE)
    client = clients(router)

    await call(client.account.get_entity_tree([75, 320776296, 75]))
    assert router.last.url.query == b"campaignIDs=75&campaignIDs=320776296&campaignIDs=75"
    assert router.last.url.params.get_list("campaignIDs") == ["75", "320776296", "75"]

    await call(client.account.get_entity_tree(iter([5])))
    assert router.last.url.query == b"campaignIDs=5"


# --- Дочерний аккаунт ---------------------------------------------------------


async def test_nonpayer_child_self_advertising_defaults_to_true(clients):
    router = MockRouter()
    router.add_token()
    router.add("POST", f"{ACCT_PATH}/create-nonpayer-child-account",
               json={"accountID": 5, "clientKey": "k", "clientSecret": "s"})
    client = clients(router)

    def last_body():
        return json.loads(router.requests[-1].content)

    await call(client.child_accounts.create_nonpayer_child("Дочка"))
    assert last_body() == {"shortName": "Дочка", "isSelfAdvertisingEnabled": True}

    await call(client.child_accounts.create_nonpayer_child("Дочка", False))
    assert last_body() == {"shortName": "Дочка", "isSelfAdvertisingEnabled": False}

    await call(
        client.child_accounts.create_nonpayer_child("Дочка", is_self_advertising_enabled=True)
    )
    assert last_body() == {"shortName": "Дочка", "isSelfAdvertisingEnabled": True}


# --- Фильтр договоров ---------------------------------------------------------


def test_contracts_filter_party_shapes():
    from avito_ads import AdvertiserFilter, ContractsFilter

    by_ids = ContractsFilter().clients([1, 2]).contractors((3,)).to_dict()
    assert by_ids == {"clients": {"ids": [1, 2]}, "contractors": {"ids": [3]}}

    by_filter = (
        ContractsFilter()
        .clients(AdvertiserFilter().ids([1]).inns(["7712345678"]))
        .contractors(AdvertiserFilter().roles(["ra"]))
        .to_dict()
    )
    assert by_filter == {
        "clients": {"ids": [1], "inns": ["7712345678"]},
        "contractors": {"roles": ["ra"]},
    }

    assert ContractsFilter().clients({"inns": ["1"]}).to_dict() == {"clients": {"inns": ["1"]}}


async def test_contracts_list_sends_party_filter_objects(clients):
    from avito_ads import AdvertiserFilter, ContractsFilter

    router = MockRouter()
    router.add_token()
    router.add("POST", f"{ACCT_PATH}/contracts", json={"total": 0, "contracts": []})
    client = clients(router)

    f = ContractsFilter().clients([987654321]).contractors(AdvertiserFilter().inns(["7712345678"]))
    await call(client.contracts.list(f))
    assert json.loads(router.last.content)["filter"] == {
        "clients": {"ids": [987654321]},
        "contractors": {"inns": ["7712345678"]},
    }
