"""
modules/melodi_geo/contracts.py
===============================
Contrats de payload (TypedDict) pour les Actions, Filters et Events de `melodi_geo`.
"""
from __future__ import annotations

from typing import Any, List, Optional, TypedDict


class ListCountriesPayload(TypedDict, total=False):
    search: str
    active_only: bool
    codes: List[str]
    limit: int
    offset: int


class GetCountryPayload(TypedDict, total=False):
    code_iso: str
    country_id: str


class ListRegionsPayload(TypedDict, total=False):
    country_id: str
    search: str
    active_only: bool
    limit: int
    offset: int


class GetRegionPayload(TypedDict, total=False):
    region_id: str
    id: str


class ListCitiesPayload(TypedDict, total=False):
    region_id: str
    country_id: str
    search: str
    active_only: bool
    limit: int
    offset: int


class GetCityPayload(TypedDict, total=False):
    city_id: str
    id: str


class ListZonesPayload(TypedDict, total=False):
    search: str
    active_only: bool
    limit: int
    offset: int


class GetZonePayload(TypedDict, total=False):
    zone_id: int
    id: int
    code: str


class ResolveGeoPayload(TypedDict, total=False):
    country_ids: List[str]
    region_ids: List[str]
    city_ids: List[str]
    zone_ids: List[int]


class BeforeDeleteFilterPayload(TypedDict, total=False):
    entity: Any
    entity_id: Any
    session: Any
    allowed: bool
    reason: Optional[str]
