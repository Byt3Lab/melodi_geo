"""
modules/melodi_geo/services/geo_service.py
==========================================
Service métier autonome du module `melodi_geo`.

Responsabilités :
- Validation et normalisation des entités géographiques (pays, régions, villes, zones).
- Suppression atomique avec exécution obligatoire des Filter Hooks `before_delete`
  (`country.before_delete`, `region.before_delete`, `city.before_delete`, `zone.before_delete`)
  partageant la session SQL active pour `VirtualFKRegistry` (`RESTRICT`, `SET_NULL`, `CASCADE`).
- Émission des événements asynchrones après commit (`*.created`, `*.updated`, `*.deleted`).
- Résolution batch anti-N+1 (`resolve_batch`) pour tous les modules consommateurs.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any

from modules.melodi_geo.repositories.geo_repository import GeoRepository
from modules.melodi_geo.services.seed_data import (
    DEFAULT_CITIES,
    DEFAULT_COUNTRIES,
    DEFAULT_REGIONS,
    DEFAULT_ZONES,
)


class GeoError(Exception):
    """Erreur métier de base pour melodi_geo."""

    status_code = 400
    code = "GEO_ERROR"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None, details: dict | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details or {}


class GeoValidationError(GeoError):
    status_code = 400
    code = "VALIDATION_FAILED"


class GeoNotFoundError(GeoError):
    status_code = 404
    code = "NOT_FOUND"


class GeoVetoError(GeoError):
    status_code = 409
    code = "DELETE_RESTRICTED"


def _slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", normalized.strip().lower()).strip("_")
    return cleaned or "item"


class GeoService:
    def __init__(self, module: Any) -> None:
        self.module = module
        self.repo = GeoRepository(module)

    async def _emit_event(self, event_name: str, payload: dict[str, Any]) -> None:
        """Publie un événement post-commit sans jamais bloquer l'appelant."""
        try:
            await self.module.notify_event_listener(event_name, payload)
        except Exception:
            pass
        event_bus = getattr(getattr(self.module, "app", None), "event_bus", None)
        if event_bus and hasattr(event_bus, "publish"):
            try:
                await event_bus.publish(self.module.dirname, event_name, payload)
            except Exception:
                pass

    async def _run_before_delete(
        self, hook_name: str, entity: Any, entity_id: Any, session: Any
    ) -> None:
        """Exécute le Filter Hook `before_delete` dans la session SQL active."""
        payload = {
            "entity": entity,
            "entity_id": entity_id,
            "session": session,
            "allowed": True,
            "reason": None,
        }
        result = await self.module.execute_filter(hook_name, payload)
        if isinstance(result, dict) and result.get("allowed", True) is False:
            raise GeoVetoError(
                result.get("reason")
                or self.module.t(
                    "geo.delete_restricted",
                    default="Suppression refusée : cet élément est référencé par un autre module.",
                )
            )

    # ─── Stats ─────────────────────────────────────────────────────────────────

    async def get_stats(self) -> dict[str, int]:
        return await self.repo.get_stats()

    # ─── Countries ─────────────────────────────────────────────────────────────

    async def list_countries(
        self,
        *,
        search: str | None = None,
        active_only: bool = False,
        codes: list[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
        include_counts: bool = False,
    ) -> dict[str, Any]:
        items, total = await self.repo.list_countries(
            search=search,
            active_only=active_only,
            codes=codes,
            limit=limit,
            offset=offset,
        )
        return {
            "items": [c.to_dict(include_counts=include_counts) for c in items],
            "total": total,
        }

    async def get_country(self, code_iso: str) -> dict[str, Any]:
        if not code_iso or not str(code_iso).strip():
            raise GeoValidationError("code_iso requis")
        obj = await self.repo.get_country(str(code_iso))
        if not obj:
            raise GeoNotFoundError(f"Pays introuvable : {code_iso}")
        return obj.to_dict(include_counts=True)

    async def save_country(self, payload: dict[str, Any], *, code_iso_override: str | None = None) -> dict[str, Any]:
        raw_code = code_iso_override or payload.get("code_iso") or payload.get("id") or ""
        code_iso = str(raw_code).strip().upper()
        if not re.match(r"^[A-Z]{2,3}$", code_iso):
            raise GeoValidationError(
                "code_iso doit contenir 2 ou 3 lettres majuscules (ex: CMR, FRA).",
                details={"code_iso": ["Format ISO invalide"]},
            )

        name = str(payload.get("name") or "").strip()
        if not name:
            raise GeoValidationError("Le nom du pays est requis.", details={"name": ["Champ requis"]})

        code_iso2 = str(payload.get("code_iso2") or "").strip().upper() or None
        if code_iso2 and not re.match(r"^[A-Z]{2}$", code_iso2):
            raise GeoValidationError(
                "code_iso2 doit contenir exactement 2 lettres (ex: CM).",
                details={"code_iso2": ["Format ISO2 invalide"]},
            )

        currency = str(payload.get("default_currency_code") or "").strip().upper() or None
        if currency and not re.match(r"^[A-Z]{3}$", currency):
            raise GeoValidationError(
                "default_currency_code doit contenir 3 lettres (ex: XAF, EUR).",
                details={"default_currency_code": ["Format devise invalide"]},
            )

        phone_code = str(payload.get("phone_code") or "").strip() or None
        is_active = bool(payload.get("is_active", True))

        existing = await self.repo.get_country(code_iso)
        data = {
            "name": name,
            "code_iso2": code_iso2,
            "phone_code": phone_code,
            "default_currency_code": currency,
            "is_active": is_active,
        }

        if existing:
            updated = await self.repo.update_country(code_iso, data)
            result = updated.to_dict(include_counts=True)
            await self._emit_event("country.updated", result)
            return result

        created = await self.repo.create_country({"code_iso": code_iso, **data})
        result = created.to_dict(include_counts=True)
        await self._emit_event("country.created", result)
        return result

    async def delete_country(self, code_iso: str) -> dict[str, Any]:
        norm = str(code_iso or "").strip().upper()
        if not norm:
            raise GeoValidationError("code_iso requis")

        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_country(norm, session=session)
                if not entity:
                    raise GeoNotFoundError(f"Pays introuvable : {norm}")

                # Vérifier également les régions enfants via before_delete avant cascade
                for region in list(entity.regions or []):
                    for city in list(region.cities or []):
                        await self._run_before_delete("city.before_delete", city, city.id, session)
                    await self._run_before_delete("region.before_delete", region, region.id, session)

                await self._run_before_delete("country.before_delete", entity, norm, session)
                await self.repo.delete_country(norm, session=session)

        await self._emit_event("country.deleted", {"code_iso": norm, "id": norm})
        return {"id": norm, "code_iso": norm, "deleted": True}

    # ─── Regions ───────────────────────────────────────────────────────────────

    async def list_regions(
        self,
        *,
        country_id: str | None = None,
        search: str | None = None,
        active_only: bool = False,
        limit: int | None = None,
        offset: int | None = None,
        include_counts: bool = False,
    ) -> dict[str, Any]:
        items, total = await self.repo.list_regions(
            country_id=country_id,
            search=search,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )
        return {
            "items": [r.to_dict(include_counts=include_counts) for r in items],
            "total": total,
        }

    async def get_region(self, region_id: str) -> dict[str, Any]:
        if not region_id or not str(region_id).strip():
            raise GeoValidationError("region_id requis")
        obj = await self.repo.get_region(str(region_id).strip())
        if not obj:
            raise GeoNotFoundError(f"Région introuvable : {region_id}")
        return obj.to_dict(include_counts=True)

    async def save_region(self, payload: dict[str, Any], *, region_id_override: str | None = None) -> dict[str, Any]:
        country_id = str(payload.get("country_id") or "").strip().upper()
        name = str(payload.get("name") or "").strip()
        if not country_id:
            raise GeoValidationError("country_id est requis.", details={"country_id": ["Champ requis"]})
        if not name:
            raise GeoValidationError("Le nom de la région est requis.", details={"name": ["Champ requis"]})

        country = await self.repo.get_country(country_id)
        if not country:
            raise GeoNotFoundError(f"Pays parent introuvable : {country_id}")

        code = str(payload.get("code") or "").strip().upper() or None
        is_active = bool(payload.get("is_active", True))
        target_id = str(region_id_override or payload.get("id") or payload.get("region_id") or "").strip()
        if not target_id:
            target_id = f"{country_id.lower()}_{_slugify(code or name)}"

        existing = await self.repo.get_region(target_id)
        data = {
            "country_id": country_id,
            "code": code,
            "name": name,
            "is_active": is_active,
        }

        if existing:
            updated = await self.repo.update_region(target_id, data)
            result = updated.to_dict(include_counts=True)
            await self._emit_event("region.updated", result)
            return result

        created = await self.repo.create_region({"id": target_id, **data})
        result = created.to_dict(include_counts=True)
        await self._emit_event("region.created", result)
        return result

    async def delete_region(self, region_id: str) -> dict[str, Any]:
        rid = str(region_id or "").strip()
        if not rid:
            raise GeoValidationError("region_id requis")

        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_region(rid, session=session)
                if not entity:
                    raise GeoNotFoundError(f"Région introuvable : {rid}")

                for city in list(entity.cities or []):
                    await self._run_before_delete("city.before_delete", city, city.id, session)

                await self._run_before_delete("region.before_delete", entity, rid, session)
                await self.repo.delete_region(rid, session=session)

        await self._emit_event("region.deleted", {"region_id": rid, "id": rid})
        return {"id": rid, "deleted": True}

    # ─── Cities ────────────────────────────────────────────────────────────────

    async def list_cities(
        self,
        *,
        region_id: str | None = None,
        country_id: str | None = None,
        search: str | None = None,
        active_only: bool = False,
        limit: int | None = None,
        offset: int | None = None,
    ) -> dict[str, Any]:
        items, total = await self.repo.list_cities(
            region_id=region_id,
            country_id=country_id,
            search=search,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )
        return {
            "items": [c.to_dict() for c in items],
            "total": total,
        }

    async def get_city(self, city_id: str) -> dict[str, Any]:
        if not city_id or not str(city_id).strip():
            raise GeoValidationError("city_id requis")
        obj = await self.repo.get_city(str(city_id).strip())
        if not obj:
            raise GeoNotFoundError(f"Ville introuvable : {city_id}")
        return obj.to_dict()

    async def save_city(self, payload: dict[str, Any], *, city_id_override: str | None = None) -> dict[str, Any]:
        region_id = str(payload.get("region_id") or "").strip()
        name = str(payload.get("name") or "").strip()
        if not region_id:
            raise GeoValidationError("region_id est requis.", details={"region_id": ["Champ requis"]})
        if not name:
            raise GeoValidationError("Le nom de la ville est requis.", details={"name": ["Champ requis"]})

        region = await self.repo.get_region(region_id)
        if not region:
            raise GeoNotFoundError(f"Région parente introuvable : {region_id}")

        postal_code = str(payload.get("postal_code") or "").strip() or None
        is_active = bool(payload.get("is_active", True))
        target_id = str(city_id_override or payload.get("id") or payload.get("city_id") or "").strip()
        if not target_id:
            target_id = f"{region_id}_{_slugify(name)}"

        existing = await self.repo.get_city(target_id)
        data = {
            "region_id": region_id,
            "name": name,
            "postal_code": postal_code,
            "is_active": is_active,
        }

        if existing:
            updated = await self.repo.update_city(target_id, data)
            result = updated.to_dict()
            await self._emit_event("city.updated", result)
            return result

        created = await self.repo.create_city({"id": target_id, **data})
        result = created.to_dict()
        await self._emit_event("city.created", result)
        return result

    async def delete_city(self, city_id: str) -> dict[str, Any]:
        cid = str(city_id or "").strip()
        if not cid:
            raise GeoValidationError("city_id requis")

        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_city(cid, session=session)
                if not entity:
                    raise GeoNotFoundError(f"Ville introuvable : {cid}")

                await self._run_before_delete("city.before_delete", entity, cid, session)
                await self.repo.delete_city(cid, session=session)

        await self._emit_event("city.deleted", {"city_id": cid, "id": cid})
        return {"id": cid, "deleted": True}

    # ─── Geographic Zones ──────────────────────────────────────────────────────

    async def list_zones(
        self,
        *,
        search: str | None = None,
        active_only: bool = False,
        limit: int | None = None,
        offset: int | None = None,
    ) -> dict[str, Any]:
        items, total = await self.repo.list_zones(
            search=search,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )
        return {
            "items": [z.to_dict() for z in items],
            "total": total,
        }

    async def get_zone(self, *, zone_id: int | None = None, code: str | None = None) -> dict[str, Any]:
        obj = None
        if zone_id is not None:
            obj = await self.repo.get_zone(int(zone_id))
        elif code:
            obj = await self.repo.get_zone_by_code(str(code))
        else:
            raise GeoValidationError("zone_id ou code requis")
        if not obj:
            raise GeoNotFoundError("Zone géographique introuvable")
        return obj.to_dict()

    async def save_zone(self, payload: dict[str, Any], *, zone_id_override: int | None = None) -> dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        if not name:
            raise GeoValidationError("Le nom de la zone est requis.", details={"name": ["Champ requis"]})

        code = str(payload.get("code") or _slugify(name)).strip().upper()
        description = str(payload.get("description") or "").strip() or None
        is_active = bool(payload.get("is_active", True))
        country_ids = payload.get("country_ids")
        if country_ids is not None:
            if not isinstance(country_ids, list):
                raise GeoValidationError("country_ids doit être une liste de codes ISO.")
            country_ids = [str(c).strip().upper() for c in country_ids if c]

        data = {
            "code": code,
            "name": name,
            "description": description,
            "is_active": is_active,
        }

        target_id = zone_id_override if zone_id_override is not None else payload.get("id") or payload.get("zone_id")
        if target_id is not None and str(target_id).strip() != "":
            updated = await self.repo.update_zone(int(target_id), data, country_ids=country_ids)
            if not updated:
                raise GeoNotFoundError(f"Zone introuvable : {target_id}")
            result = updated.to_dict()
            await self._emit_event("zone.updated", result)
            return result

        created = await self.repo.create_zone(data, country_ids=country_ids or [])
        result = created.to_dict()
        await self._emit_event("zone.created", result)
        return result

    async def delete_zone(self, zone_id: int) -> dict[str, Any]:
        zid = int(zone_id)
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_zone(zid, session=session)
                if not entity:
                    raise GeoNotFoundError(f"Zone introuvable : {zid}")

                await self._run_before_delete("zone.before_delete", entity, zid, session)
                await self.repo.delete_zone(zid, session=session)

        await self._emit_event("zone.deleted", {"zone_id": zid, "id": zid})
        return {"id": zid, "deleted": True}

    # ─── Batch Resolver (Anti-N+1 inter-modules) ───────────────────────────────

    async def resolve_batch(self, payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """Résout en lot des listes d'IDs (pays, régions, villes, zones) pour les modules tiers."""
        country_ids = payload.get("country_ids") or []
        region_ids = payload.get("region_ids") or []
        city_ids = payload.get("city_ids") or []
        zone_ids = payload.get("zone_ids") or []

        countries_map: dict[str, dict[str, Any]] = {}
        regions_map: dict[str, dict[str, Any]] = {}
        cities_map: dict[str, dict[str, Any]] = {}
        zones_map: dict[str, dict[str, Any]] = {}

        if country_ids:
            rows, _ = await self.repo.list_countries(codes=country_ids, limit=len(country_ids) + 10)
            countries_map = {c.code_iso: c.to_dict() for c in rows}
        if region_ids:
            rows, _ = await self.repo.list_regions(ids=region_ids, limit=len(region_ids) + 10)
            regions_map = {r.id: r.to_dict() for r in rows}
        if city_ids:
            rows, _ = await self.repo.list_cities(ids=city_ids, limit=len(city_ids) + 10)
            cities_map = {c.id: c.to_dict() for c in rows}
        if zone_ids:
            rows, _ = await self.repo.list_zones(ids=zone_ids, limit=len(zone_ids) + 10)
            zones_map = {str(z.id): z.to_dict() for z in rows}

        return {
            "countries": countries_map,
            "regions": regions_map,
            "cities": cities_map,
            "zones": zones_map,
        }

    # ─── Seeder idempotent ─────────────────────────────────────────────────────

    async def seed_defaults(self) -> dict[str, int]:
        """Insère le jeu de données géographique de référence sans écraser l'existant."""
        created = {"countries": 0, "regions": 0, "cities": 0, "zones": 0}

        for item in DEFAULT_COUNTRIES:
            if not await self.repo.get_country(item["code_iso"]):
                await self.repo.create_country(item)
                created["countries"] += 1

        for item in DEFAULT_REGIONS:
            if not await self.repo.get_region(item["id"]):
                await self.repo.create_region(item)
                created["regions"] += 1

        for item in DEFAULT_CITIES:
            if not await self.repo.get_city(item["id"]):
                await self.repo.create_city(item)
                created["cities"] += 1

        for item in DEFAULT_ZONES:
            if not await self.repo.get_zone_by_code(item["code"]):
                await self.repo.create_zone(
                    {
                        "code": item["code"],
                        "name": item["name"],
                        "description": item["description"],
                    },
                    country_ids=item["country_ids"],
                )
                created["zones"] += 1

        return created
