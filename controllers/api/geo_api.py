"""
modules/melodi_geo/controllers/api/geo_api.py
=============================================
Contrôleur API REST JSON pour `melodi_geo`.
Respecte les contrats standardisés `{ "success": true, "data": ..., "meta": ... }`
et les permissions RBAC (`melodi_geo.geo:read` / `melodi_geo.geo:write`).
"""
from __future__ import annotations

from typing import Any

from core.routing import Request, Response
from core.routing.decorator import require_permission
from modules.melodi_geo.config import GeoConfig
from modules.melodi_geo.services.geo_service import GeoError, GeoService


class GeoAPIController:
    """Endpoints REST JSON pour le référentiel géographique."""

    @staticmethod
    def _get_service(request: Request) -> GeoService:
        module = getattr(request, "module", None) or request.app.module_manager.modules.get("melodi_geo")
        if module and getattr(module, "geo_service", None):
            return module.geo_service
        return GeoService(module)

    @staticmethod
    async def _read_json(request: Request) -> dict[str, Any]:
        if hasattr(request, "get_json"):
            data = request.get_json()
            if hasattr(data, "__await__"):
                data = await data
            return data if isinstance(data, dict) else {}
        data = getattr(request, "json", None)
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _query(request: Request) -> dict[str, Any]:
        return getattr(request, "args", None) or getattr(request, "query", None) or {}

    @staticmethod
    def _parse_pagination(query: dict[str, Any]) -> tuple[int, int]:
        try:
            limit = int(query.get("limit", GeoConfig.DEFAULT_LIMIT))
        except (TypeError, ValueError):
            limit = GeoConfig.DEFAULT_LIMIT
        try:
            offset = int(query.get("offset", 0))
        except (TypeError, ValueError):
            offset = 0
        return limit, offset

    @staticmethod
    def _parse_bool(value: Any, default: bool = False) -> bool:
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"1", "true", "yes", "on"}

    @staticmethod
    def _error_response(response: Response, exc: Exception):
        if isinstance(exc, GeoError):
            return response.render_json(
                {
                    "success": False,
                    "error": {
                        "code": exc.code,
                        "message": exc.message,
                        "details": exc.details,
                    },
                },
                status_code=exc.status_code,
            )
        return response.render_json(
            {
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": str(exc),
                },
            },
            status_code=500,
        )

    # ─── Stats ─────────────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def stats(request: Request, response: Response):
        try:
            service = GeoAPIController._get_service(request)
            data = await service.get_stats()
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    # ─── Countries ─────────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def list_countries(request: Request, response: Response):
        try:
            q = GeoAPIController._query(request)
            limit, offset = GeoAPIController._parse_pagination(q)
            service = GeoAPIController._get_service(request)
            res = await service.list_countries(
                search=q.get("search") or q.get("q") or None,
                active_only=GeoAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
                include_counts=True,
            )
            return response.render_json(
                {
                    "success": True,
                    "data": res["items"],
                    "meta": {"total": res["total"], "limit": limit, "offset": offset},
                }
            )
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def get_country(request: Request, response: Response):
        try:
            code_iso = request.params.get("country_id") or GeoAPIController._query(request).get("country_id")
            service = GeoAPIController._get_service(request)
            data = await service.get_country(str(code_iso or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:write")
    async def save_country(request: Request, response: Response):
        try:
            body = await GeoAPIController._read_json(request)
            code_override = request.params.get("country_id")
            service = GeoAPIController._get_service(request)
            data = await service.save_country(body, code_iso_override=code_override)
            status = 200 if code_override else 201
            return response.render_json({"success": True, "data": data}, status_code=status)
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:write")
    async def delete_country(request: Request, response: Response):
        try:
            q = GeoAPIController._query(request)
            code_iso = request.params.get("country_id") or q.get("country_id") or q.get("id")
            service = GeoAPIController._get_service(request)
            data = await service.delete_country(str(code_iso or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    # ─── Regions ───────────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def list_regions(request: Request, response: Response):
        try:
            q = GeoAPIController._query(request)
            limit, offset = GeoAPIController._parse_pagination(q)
            service = GeoAPIController._get_service(request)
            res = await service.list_regions(
                country_id=q.get("country_id") or None,
                search=q.get("search") or q.get("q") or None,
                active_only=GeoAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
                include_counts=True,
            )
            return response.render_json(
                {
                    "success": True,
                    "data": res["items"],
                    "meta": {"total": res["total"], "limit": limit, "offset": offset},
                }
            )
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def get_region(request: Request, response: Response):
        try:
            region_id = request.params.get("region_id") or GeoAPIController._query(request).get("region_id")
            service = GeoAPIController._get_service(request)
            data = await service.get_region(str(region_id or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:write")
    async def save_region(request: Request, response: Response):
        try:
            body = await GeoAPIController._read_json(request)
            region_override = request.params.get("region_id")
            service = GeoAPIController._get_service(request)
            data = await service.save_region(body, region_id_override=region_override)
            status = 200 if region_override else 201
            return response.render_json({"success": True, "data": data}, status_code=status)
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:write")
    async def delete_region(request: Request, response: Response):
        try:
            q = GeoAPIController._query(request)
            region_id = request.params.get("region_id") or q.get("region_id") or q.get("id")
            service = GeoAPIController._get_service(request)
            data = await service.delete_region(str(region_id or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    # ─── Cities ────────────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def list_cities(request: Request, response: Response):
        try:
            q = GeoAPIController._query(request)
            limit, offset = GeoAPIController._parse_pagination(q)
            service = GeoAPIController._get_service(request)
            res = await service.list_cities(
                region_id=q.get("region_id") or None,
                country_id=q.get("country_id") or None,
                search=q.get("search") or q.get("q") or None,
                active_only=GeoAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {
                    "success": True,
                    "data": res["items"],
                    "meta": {"total": res["total"], "limit": limit, "offset": offset},
                }
            )
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def get_city(request: Request, response: Response):
        try:
            city_id = request.params.get("city_id") or GeoAPIController._query(request).get("city_id")
            service = GeoAPIController._get_service(request)
            data = await service.get_city(str(city_id or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:write")
    async def save_city(request: Request, response: Response):
        try:
            body = await GeoAPIController._read_json(request)
            city_override = request.params.get("city_id")
            service = GeoAPIController._get_service(request)
            data = await service.save_city(body, city_id_override=city_override)
            status = 200 if city_override else 201
            return response.render_json({"success": True, "data": data}, status_code=status)
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:write")
    async def delete_city(request: Request, response: Response):
        try:
            q = GeoAPIController._query(request)
            city_id = request.params.get("city_id") or q.get("city_id") or q.get("id")
            service = GeoAPIController._get_service(request)
            data = await service.delete_city(str(city_id or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    # ─── Geographic Zones ──────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def list_zones(request: Request, response: Response):
        try:
            q = GeoAPIController._query(request)
            limit, offset = GeoAPIController._parse_pagination(q)
            service = GeoAPIController._get_service(request)
            res = await service.list_zones(
                search=q.get("search") or q.get("q") or None,
                active_only=GeoAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {
                    "success": True,
                    "data": res["items"],
                    "meta": {"total": res["total"], "limit": limit, "offset": offset},
                }
            )
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def get_zone(request: Request, response: Response):
        try:
            raw_id = request.params.get("zone_id") or GeoAPIController._query(request).get("zone_id")
            code = GeoAPIController._query(request).get("code")
            service = GeoAPIController._get_service(request)
            data = await service.get_zone(zone_id=int(raw_id) if raw_id else None, code=code)
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:write")
    async def save_zone(request: Request, response: Response):
        try:
            body = await GeoAPIController._read_json(request)
            raw_override = request.params.get("zone_id")
            zone_override = int(raw_override) if raw_override is not None else None
            service = GeoAPIController._get_service(request)
            data = await service.save_zone(body, zone_id_override=zone_override)
            status = 200 if zone_override is not None else 201
            return response.render_json({"success": True, "data": data}, status_code=status)
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:write")
    async def delete_zone(request: Request, response: Response):
        try:
            q = GeoAPIController._query(request)
            raw_id = request.params.get("zone_id") or q.get("zone_id") or q.get("id")
            if not raw_id:
                return response.render_json(
                    {"success": False, "error": {"code": "VALIDATION_FAILED", "message": "zone_id requis"}},
                    status_code=400,
                )
            service = GeoAPIController._get_service(request)
            data = await service.delete_zone(int(raw_id))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    # ─── Resolve & Seed ────────────────────────────────────────────────────────

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def resolve_batch(request: Request, response: Response):
        try:
            body = await GeoAPIController._read_json(request)
            service = GeoAPIController._get_service(request)
            data = await service.resolve_batch(body)
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_geo.geo:write")
    async def seed_defaults(request: Request, response: Response):
        try:
            service = GeoAPIController._get_service(request)
            created = await service.seed_defaults()
            return response.render_json({"success": True, "data": created})
        except Exception as exc:
            return GeoAPIController._error_response(response, exc)
