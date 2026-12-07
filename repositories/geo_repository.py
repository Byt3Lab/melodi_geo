"""
modules/melodi_geo/repositories/geo_repository.py
=================================================
Couche d'accès aux données asynchrone pour `melodi_geo`.
Toutes les méthodes d'écriture/suppression acceptent une session SQLAlchemy
optionnelle afin de participer à des transactions atomiques partagées
(notamment avec les Filter Hooks `before_delete` et `VirtualFKRegistry`).
"""
from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy import delete as sqla_delete, func, or_, select

from modules.melodi_geo.config import GeoConfig
from modules.melodi_geo.models.geo_model import (
    CityModel,
    CountryModel,
    GeographicZoneModel,
    RegionModel,
    geo_zone_country_rel_table,
)


class GeoRepository:
    def __init__(self, module: Any) -> None:
        self.module = module

    def _clamp_pagination(self, limit: int | None, offset: int | None) -> tuple[int, int]:
        lim = GeoConfig.DEFAULT_LIMIT if limit is None else max(1, min(int(limit), GeoConfig.MAX_LIMIT))
        off = 0 if offset is None else max(0, int(offset))
        return lim, off

    # ─── Stats ─────────────────────────────────────────────────────────────────

    async def get_stats(self) -> dict[str, int]:
        async with self.module.app.db.get_session() as session:
            countries = (await session.execute(select(func.count(CountryModel.code_iso)))).scalar() or 0
            regions = (await session.execute(select(func.count(RegionModel.id)))).scalar() or 0
            cities = (await session.execute(select(func.count(CityModel.id)))).scalar() or 0
            zones = (await session.execute(select(func.count(GeographicZoneModel.id)))).scalar() or 0
            return {
                "countries": int(countries),
                "regions": int(regions),
                "cities": int(cities),
                "zones": int(zones),
            }

    # ─── Countries ─────────────────────────────────────────────────────────────

    async def list_countries(
        self,
        *,
        search: str | None = None,
        active_only: bool = False,
        codes: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[CountryModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            base_stmt = select(CountryModel)
            if active_only:
                base_stmt = base_stmt.where(CountryModel.is_active.is_(True))
            if codes:
                norm_codes = [str(c).strip().upper() for c in codes if c]
                if norm_codes:
                    base_stmt = base_stmt.where(CountryModel.code_iso.in_(norm_codes))
            if search:
                q = search.strip().lower()
                base_stmt = base_stmt.where(
                    or_(
                        func.lower(CountryModel.name).contains(q),
                        func.lower(CountryModel.code_iso).contains(q),
                        func.lower(func.coalesce(CountryModel.code_iso2, "")).contains(q),
                    )
                )

            count_stmt = select(func.count()).select_from(base_stmt.subquery())
            total = int((await session.execute(count_stmt)).scalar() or 0)

            rows = (
                await session.execute(
                    base_stmt.order_by(CountryModel.name.asc()).limit(lim).offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_country(self, code_iso: str, session: Any = None) -> CountryModel | None:
        norm = code_iso.strip().upper()
        if session is not None:
            res = await session.execute(
                select(CountryModel).where(CountryModel.code_iso == norm)
            )
            return res.scalar_one_or_none()
        async with self.module.app.db.get_session() as own_session:
            res = await own_session.execute(
                select(CountryModel).where(CountryModel.code_iso == norm)
            )
            return res.scalar_one_or_none()

    async def create_country(self, data: dict[str, Any], session: Any = None) -> CountryModel:
        if session is not None:
            obj = CountryModel(**data)
            session.add(obj)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own_session:
            obj = CountryModel(**data)
            own_session.add(obj)
            await own_session.commit()
            await own_session.refresh(obj)
            return obj

    async def update_country(
        self, code_iso: str, data: dict[str, Any], session: Any = None
    ) -> CountryModel | None:
        norm = code_iso.strip().upper()
        if session is not None:
            obj = await self.get_country(norm, session=session)
            if not obj:
                return None
            for key, value in data.items():
                setattr(obj, key, value)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own_session:
            obj = await self.get_country(norm, session=own_session)
            if not obj:
                return None
            for key, value in data.items():
                setattr(obj, key, value)
            await own_session.commit()
            await own_session.refresh(obj)
            return obj

    async def delete_country(self, code_iso: str, session: Any) -> None:
        norm = code_iso.strip().upper()
        await session.execute(
            sqla_delete(CountryModel).where(CountryModel.code_iso == norm)
        )

    # ─── Regions ───────────────────────────────────────────────────────────────

    async def list_regions(
        self,
        *,
        country_id: str | None = None,
        search: str | None = None,
        active_only: bool = False,
        ids: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[RegionModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            base_stmt = select(RegionModel)
            if country_id:
                base_stmt = base_stmt.where(RegionModel.country_id == country_id.strip().upper())
            if active_only:
                base_stmt = base_stmt.where(RegionModel.is_active.is_(True))
            if ids:
                norm_ids = [str(i).strip() for i in ids if i]
                if norm_ids:
                    base_stmt = base_stmt.where(RegionModel.id.in_(norm_ids))
            if search:
                q = search.strip().lower()
                base_stmt = base_stmt.where(
                    or_(
                        func.lower(RegionModel.name).contains(q),
                        func.lower(RegionModel.id).contains(q),
                        func.lower(func.coalesce(RegionModel.code, "")).contains(q),
                    )
                )

            count_stmt = select(func.count()).select_from(base_stmt.subquery())
            total = int((await session.execute(count_stmt)).scalar() or 0)

            rows = (
                await session.execute(
                    base_stmt.order_by(RegionModel.country_id.asc(), RegionModel.name.asc())
                    .limit(lim)
                    .offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_region(self, region_id: str, session: Any = None) -> RegionModel | None:
        if session is not None:
            res = await session.execute(
                select(RegionModel).where(RegionModel.id == region_id)
            )
            return res.scalar_one_or_none()
        async with self.module.app.db.get_session() as own_session:
            res = await own_session.execute(
                select(RegionModel).where(RegionModel.id == region_id)
            )
            return res.scalar_one_or_none()

    async def create_region(self, data: dict[str, Any], session: Any = None) -> RegionModel:
        if session is not None:
            obj = RegionModel(**data)
            session.add(obj)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own_session:
            obj = RegionModel(**data)
            own_session.add(obj)
            await own_session.commit()
            await own_session.refresh(obj)
            return obj

    async def update_region(
        self, region_id: str, data: dict[str, Any], session: Any = None
    ) -> RegionModel | None:
        if session is not None:
            obj = await self.get_region(region_id, session=session)
            if not obj:
                return None
            for key, value in data.items():
                setattr(obj, key, value)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own_session:
            obj = await self.get_region(region_id, session=own_session)
            if not obj:
                return None
            for key, value in data.items():
                setattr(obj, key, value)
            await own_session.commit()
            await own_session.refresh(obj)
            return obj

    async def delete_region(self, region_id: str, session: Any) -> None:
        await session.execute(sqla_delete(RegionModel).where(RegionModel.id == region_id))

    # ─── Cities ────────────────────────────────────────────────────────────────

    async def list_cities(
        self,
        *,
        region_id: str | None = None,
        country_id: str | None = None,
        search: str | None = None,
        active_only: bool = False,
        ids: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[CityModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            base_stmt = select(CityModel)
            if country_id:
                base_stmt = base_stmt.join(RegionModel, CityModel.region_id == RegionModel.id).where(
                    RegionModel.country_id == country_id.strip().upper()
                )
            if region_id:
                base_stmt = base_stmt.where(CityModel.region_id == region_id.strip())
            if active_only:
                base_stmt = base_stmt.where(CityModel.is_active.is_(True))
            if ids:
                norm_ids = [str(i).strip() for i in ids if i]
                if norm_ids:
                    base_stmt = base_stmt.where(CityModel.id.in_(norm_ids))
            if search:
                q = search.strip().lower()
                base_stmt = base_stmt.where(
                    or_(
                        func.lower(CityModel.name).contains(q),
                        func.lower(CityModel.id).contains(q),
                        func.lower(func.coalesce(CityModel.postal_code, "")).contains(q),
                    )
                )

            count_stmt = select(func.count()).select_from(base_stmt.subquery())
            total = int((await session.execute(count_stmt)).scalar() or 0)

            rows = (
                await session.execute(
                    base_stmt.order_by(CityModel.name.asc()).limit(lim).offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_city(self, city_id: str, session: Any = None) -> CityModel | None:
        if session is not None:
            res = await session.execute(select(CityModel).where(CityModel.id == city_id))
            return res.scalar_one_or_none()
        async with self.module.app.db.get_session() as own_session:
            res = await own_session.execute(select(CityModel).where(CityModel.id == city_id))
            return res.scalar_one_or_none()

    async def create_city(self, data: dict[str, Any], session: Any = None) -> CityModel:
        if session is not None:
            obj = CityModel(**data)
            session.add(obj)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own_session:
            obj = CityModel(**data)
            own_session.add(obj)
            await own_session.commit()
            await own_session.refresh(obj)
            return obj

    async def update_city(
        self, city_id: str, data: dict[str, Any], session: Any = None
    ) -> CityModel | None:
        if session is not None:
            obj = await self.get_city(city_id, session=session)
            if not obj:
                return None
            for key, value in data.items():
                setattr(obj, key, value)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own_session:
            obj = await self.get_city(city_id, session=own_session)
            if not obj:
                return None
            for key, value in data.items():
                setattr(obj, key, value)
            await own_session.commit()
            await own_session.refresh(obj)
            return obj

    async def delete_city(self, city_id: str, session: Any) -> None:
        await session.execute(sqla_delete(CityModel).where(CityModel.id == city_id))

    # ─── Geographic Zones ──────────────────────────────────────────────────────

    async def list_zones(
        self,
        *,
        search: str | None = None,
        active_only: bool = False,
        ids: Sequence[int] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[GeographicZoneModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            base_stmt = select(GeographicZoneModel)
            if active_only:
                base_stmt = base_stmt.where(GeographicZoneModel.is_active.is_(True))
            if ids:
                norm_ids = [int(i) for i in ids if i is not None]
                if norm_ids:
                    base_stmt = base_stmt.where(GeographicZoneModel.id.in_(norm_ids))
            if search:
                q = search.strip().lower()
                base_stmt = base_stmt.where(
                    or_(
                        func.lower(GeographicZoneModel.name).contains(q),
                        func.lower(GeographicZoneModel.code).contains(q),
                        func.lower(func.coalesce(GeographicZoneModel.description, "")).contains(q),
                    )
                )

            count_stmt = select(func.count()).select_from(base_stmt.subquery())
            total = int((await session.execute(count_stmt)).scalar() or 0)

            rows = (
                await session.execute(
                    base_stmt.order_by(GeographicZoneModel.name.asc()).limit(lim).offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_zone(self, zone_id: int, session: Any = None) -> GeographicZoneModel | None:
        if session is not None:
            res = await session.execute(
                select(GeographicZoneModel).where(GeographicZoneModel.id == int(zone_id))
            )
            return res.scalar_one_or_none()
        async with self.module.app.db.get_session() as own_session:
            res = await own_session.execute(
                select(GeographicZoneModel).where(GeographicZoneModel.id == int(zone_id))
            )
            return res.scalar_one_or_none()

    async def get_zone_by_code(self, code: str, session: Any = None) -> GeographicZoneModel | None:
        norm = code.strip().upper()
        if session is not None:
            res = await session.execute(
                select(GeographicZoneModel).where(GeographicZoneModel.code == norm)
            )
            return res.scalar_one_or_none()
        async with self.module.app.db.get_session() as own_session:
            res = await own_session.execute(
                select(GeographicZoneModel).where(GeographicZoneModel.code == norm)
            )
            return res.scalar_one_or_none()

    async def create_zone(
        self, data: dict[str, Any], country_ids: Sequence[str] | None = None
    ) -> GeographicZoneModel:
        async with self.module.app.db.get_session() as session:
            obj = GeographicZoneModel(**data)
            session.add(obj)
            await session.flush()
            if country_ids:
                for cid in dict.fromkeys(str(c).strip().upper() for c in country_ids if c):
                    await session.execute(
                        geo_zone_country_rel_table.insert().values(zone_id=obj.id, country_id=cid)
                    )
            await session.commit()
            await session.refresh(obj)
            return obj

    async def update_zone(
        self,
        zone_id: int,
        data: dict[str, Any],
        country_ids: Sequence[str] | None = None,
    ) -> GeographicZoneModel | None:
        async with self.module.app.db.get_session() as session:
            obj = await self.get_zone(zone_id, session=session)
            if not obj:
                return None
            for key, value in data.items():
                setattr(obj, key, value)
            if country_ids is not None:
                await session.execute(
                    sqla_delete(geo_zone_country_rel_table).where(
                        geo_zone_country_rel_table.c.zone_id == obj.id
                    )
                )
                for cid in dict.fromkeys(str(c).strip().upper() for c in country_ids if c):
                    await session.execute(
                        geo_zone_country_rel_table.insert().values(zone_id=obj.id, country_id=cid)
                    )
            await session.commit()
            await session.refresh(obj)
            return obj

    async def delete_zone(self, zone_id: int, session: Any) -> None:
        await session.execute(
            sqla_delete(GeographicZoneModel).where(GeographicZoneModel.id == int(zone_id))
        )
