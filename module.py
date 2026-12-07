"""
modules/melodi_geo/module.py
============================
Point d'entrée du module de base autonome `melodi_geo`.

Cycle de vie respecté :
1. Permissions (`geo:read`, `geo:write`)
2. Migrations dev (`create_all`)
3. Actions publiques inter-modules (`geo.*`)
4. Routes API REST + Web SPA
5. Navigation admin avec `required_permission` explicite sur parent et enfants
"""
from __future__ import annotations

from typing import Any

from core.module import ApplicationModule, Permission
from modules.melodi_geo.controllers.api import GeoAPIController
from modules.melodi_geo.controllers.web import GeoWebController
from modules.melodi_geo.services import GeoService


class GeoModule(ApplicationModule):
    """Module de base autonome de référentiel géographique."""

    def __init__(self) -> None:
        super().__init__(name="melodi_geo", router_name="melodi_geo")
        self.geo_service: GeoService | None = None

    def _get_permissions(self) -> list[Permission]:
        return [
            Permission(self, "geo:read", description="Consulter le référentiel géographique (pays, régions, villes, zones)"),
            Permission(self, "geo:write", description="Créer, modifier et supprimer les données géographiques"),
        ]

    async def run_dev_migrations(self) -> None:
        from modules.melodi_geo.models import (
            CityModel,
            CountryModel,
            GeographicZoneModel,
            RegionModel,
        )

        await self.app.db.create_all(
            [CountryModel, RegionModel, CityModel, GeographicZoneModel]
        )

    def _register_actions(self) -> None:
        """Expose les capacités de melodi_geo aux autres modules sans aucun import direct."""
        self.add_action("geo.countries.list", self.action_list_countries)
        self.add_action("geo.country.get", self.action_get_country)
        self.add_action("geo.regions.list", self.action_list_regions)
        self.add_action("geo.region.get", self.action_get_region)
        self.add_action("geo.cities.list", self.action_list_cities)
        self.add_action("geo.city.get", self.action_get_city)
        self.add_action("geo.zones.list", self.action_list_zones)
        self.add_action("geo.zone.get", self.action_get_zone)
        self.add_action("geo.resolve", self.action_resolve)
        self.add_action("geo.seed", self.action_seed)

    def _register_routes(self) -> None:
        # Routes API REST (publiques/multi-clients + admin)
        for router in (self.api_router, self.api_admin_router):
            router.add_route("/stats", GeoAPIController.stats, methods=["GET"])

            router.add_route("/countries", GeoAPIController.list_countries, methods=["GET"])
            router.add_route("/countries", GeoAPIController.save_country, methods=["POST"])
            router.add_route("/countries/<country_id>", GeoAPIController.get_country, methods=["GET"])
            router.add_route("/countries/<country_id>", GeoAPIController.save_country, methods=["PUT"])
            router.add_route("/countries/<country_id>", GeoAPIController.delete_country, methods=["DELETE"])

            router.add_route("/regions", GeoAPIController.list_regions, methods=["GET"])
            router.add_route("/regions", GeoAPIController.save_region, methods=["POST"])
            router.add_route("/regions/<region_id>", GeoAPIController.get_region, methods=["GET"])
            router.add_route("/regions/<region_id>", GeoAPIController.save_region, methods=["PUT"])
            router.add_route("/regions/<region_id>", GeoAPIController.delete_region, methods=["DELETE"])

            router.add_route("/cities", GeoAPIController.list_cities, methods=["GET"])
            router.add_route("/cities", GeoAPIController.save_city, methods=["POST"])
            router.add_route("/cities/<city_id>", GeoAPIController.get_city, methods=["GET"])
            router.add_route("/cities/<city_id>", GeoAPIController.save_city, methods=["PUT"])
            router.add_route("/cities/<city_id>", GeoAPIController.delete_city, methods=["DELETE"])

            router.add_route("/zones", GeoAPIController.list_zones, methods=["GET"])
            router.add_route("/zones", GeoAPIController.save_zone, methods=["POST"])
            router.add_route("/zones/<zone_id>", GeoAPIController.get_zone, methods=["GET"])
            router.add_route("/zones/<zone_id>", GeoAPIController.save_zone, methods=["PUT"])
            router.add_route("/zones/<zone_id>", GeoAPIController.delete_zone, methods=["DELETE"])

            router.add_route("/resolve", GeoAPIController.resolve_batch, methods=["POST"])
            router.add_route("/seed", GeoAPIController.seed_defaults, methods=["POST"])

        # Route Web SPA (squelette Jinja2 rapide)
        self.admin_router.add_route("", GeoWebController.index, methods=["GET"])
        self.admin_router.add_route("/", GeoWebController.index, methods=["GET"])

    def _register_navigation(self) -> None:
        perm_read = "melodi_geo.geo:read"
        self.register_navigation(
            id="melodi_geo_root",
            label="Géographie",
            icon="name=public&fill=white",
            url="/admin/melodi_geo/#/countries",
            priority=30,
            required_permission=perm_read,
            children=[
                {
                    "id": "melodi_geo_countries",
                    "label": "Pays",
                    "icon": "name=flag&fill=white",
                    "url": "/admin/melodi_geo/#/countries",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_geo_regions",
                    "label": "Régions",
                    "icon": "name=map&fill=white",
                    "url": "/admin/melodi_geo/#/regions",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_geo_cities",
                    "label": "Villes",
                    "icon": "name=location_city&fill=white",
                    "url": "/admin/melodi_geo/#/cities",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_geo_zones",
                    "label": "Zones commerciales",
                    "icon": "name=travel_explore&fill=white",
                    "url": "/admin/melodi_geo/#/zones",
                    "required_permission": perm_read,
                },
            ],
        )

    async def load(self) -> None:
        self.permissions = self._get_permissions()
        self.geo_service = GeoService(self)

        if getattr(getattr(self.app, "server", None), "app", None) and self.app.server.app.debug:
            await self.run_dev_migrations()

        self._register_actions()
        self._register_routes()
        self._register_navigation()

    # ─── Handlers d'Actions Inter-Modules ──────────────────────────────────────

    async def action_list_countries(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.geo_service is not None
        return await self.geo_service.list_countries(
            search=p.get("search"),
            active_only=bool(p.get("active_only", False)),
            codes=p.get("codes"),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_get_country(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        p = payload or {}
        assert self.geo_service is not None
        code = p.get("code_iso") or p.get("country_id") or p.get("id")
        if not code:
            return None
        try:
            return await self.geo_service.get_country(str(code))
        except Exception:
            return None

    async def action_list_regions(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.geo_service is not None
        return await self.geo_service.list_regions(
            country_id=p.get("country_id"),
            search=p.get("search"),
            active_only=bool(p.get("active_only", False)),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_get_region(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        p = payload or {}
        assert self.geo_service is not None
        rid = p.get("region_id") or p.get("id")
        if not rid:
            return None
        try:
            return await self.geo_service.get_region(str(rid))
        except Exception:
            return None

    async def action_list_cities(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.geo_service is not None
        return await self.geo_service.list_cities(
            region_id=p.get("region_id"),
            country_id=p.get("country_id"),
            search=p.get("search"),
            active_only=bool(p.get("active_only", False)),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_get_city(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        p = payload or {}
        assert self.geo_service is not None
        cid = p.get("city_id") or p.get("id")
        if not cid:
            return None
        try:
            return await self.geo_service.get_city(str(cid))
        except Exception:
            return None

    async def action_list_zones(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.geo_service is not None
        return await self.geo_service.list_zones(
            search=p.get("search"),
            active_only=bool(p.get("active_only", False)),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_get_zone(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        p = payload or {}
        assert self.geo_service is not None
        try:
            return await self.geo_service.get_zone(
                zone_id=p.get("zone_id") or p.get("id"),
                code=p.get("code"),
            )
        except Exception:
            return None

    async def action_resolve(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self.geo_service is not None
        return await self.geo_service.resolve_batch(payload or {})

    async def action_seed(self, payload: dict[str, Any] | None = None) -> dict[str, int]:
        assert self.geo_service is not None
        return await self.geo_service.seed_defaults()


module = GeoModule()
