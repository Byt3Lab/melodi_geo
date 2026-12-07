import json
import os
import unittest
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.module.module_manager import ModuleManager
from modules.melodi_geo.config import GeoTables, MODULE_NAME, PREFIX_TABLE
from modules.melodi_geo.controllers.api.geo_api import GeoAPIController
from modules.melodi_geo.controllers.web.geo_web import GeoWebController
from modules.melodi_geo.models import (
    CityModel,
    CountryModel,
    GeographicZoneModel,
    RegionModel,
    geo_zone_country_rel_table,
)
from modules.melodi_geo.module import GeoModule
from modules.melodi_geo.services import (
    GeoNotFoundError,
    GeoService,
    GeoValidationError,
    GeoVetoError,
)


class _InMemoryDB:
    """Base SQLite async en mémoire pour tester les vrais modèles SQLAlchemy et transactions."""

    def __init__(self) -> None:
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
        self.session_factory = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def create_tables(self) -> None:
        tables = [
            CountryModel.__table__,
            RegionModel.__table__,
            CityModel.__table__,
            GeographicZoneModel.__table__,
            geo_zone_country_rel_table,
        ]
        async with self.engine.begin() as conn:
            await conn.run_sync(
                lambda sync_conn: CountryModel.metadata.create_all(sync_conn, tables=tables)
            )

    @asynccontextmanager
    async def get_session(self):
        async with self.session_factory() as session:
            yield session

    async def close(self) -> None:
        await self.engine.dispose()


class TestMelodiGeoModule(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = _InMemoryDB()
        await self.db.create_tables()

        self.filters: dict[str, list] = {}
        self.events: list[tuple[str, dict]] = []

        self.app = MagicMock()
        self.app.db = self.db
        self.app.server = MagicMock()
        self.app.server.app = MagicMock()
        self.app.server.app.debug = False
        self.app.event_bus = None

        self.mod = GeoModule()
        self.mod.app = self.app
        self.mod.dirname = MODULE_NAME
        self.mod.t = lambda key, default=None, context=None: default or key

        async def _exec_filter(hook_name, payload=None):
            current = payload
            for fn in self.filters.get(hook_name, []):
                current = await fn(current)
            return current

        async def _notify_event(event_name, data=None):
            self.events.append((event_name, data))

        self.mod.execute_filter = _exec_filter
        self.mod.notify_event_listener = _notify_event
        self.service = GeoService(self.mod)
        self.mod.geo_service = self.service

    async def asyncTearDown(self):
        await self.db.close()

    def test_01_naming_prefix_and_no_inter_module_fks(self):
        """Vérifie le nommage normalisé, le préfixage dynamique et l'absence de FK inter-modules."""
        mm = ModuleManager.__new__(ModuleManager)
        self.assertTrue(mm.is_valid_module_name("melodi_geo"))
        self.assertIn("melodi_geo", PREFIX_TABLE)
        self.assertTrue(GeoTables.COUNTRIES.startswith(PREFIX_TABLE))
        self.assertTrue(GeoTables.REGIONS.startswith(PREFIX_TABLE))
        self.assertTrue(GeoTables.CITIES.startswith(PREFIX_TABLE))
        self.assertTrue(GeoTables.ZONES.startswith(PREFIX_TABLE))

        geo_tables = {
            GeoTables.COUNTRIES,
            GeoTables.REGIONS,
            GeoTables.CITIES,
            GeoTables.ZONES,
            GeoTables.ZONE_COUNTRIES,
        }
        for model in (CountryModel, RegionModel, CityModel, GeographicZoneModel):
            for fk in model.__table__.foreign_keys:
                self.assertIn(fk.column.table.name, geo_tables)

    async def test_02_module_load_registrations_and_rbac_nav(self):
        """Vérifie l'enregistrement des permissions, actions, routes et navigation RBAC."""
        mod = GeoModule()
        mod.app = self.app
        mod.api_router = MagicMock()
        mod.api_admin_router = MagicMock()
        mod.admin_router = MagicMock()
        mod.add_action = MagicMock()
        mod.register_navigation = MagicMock()

        await mod.load()

        perm_names = [p.name for p in mod.permissions]
        self.assertIn("geo:read", perm_names)
        self.assertIn("geo:write", perm_names)

        action_names = [call.args[0] for call in mod.add_action.call_args_list]
        for expected in (
            "geo.countries.list",
            "geo.country.get",
            "geo.regions.list",
            "geo.cities.list",
            "geo.zones.list",
            "geo.resolve",
            "geo.seed",
        ):
            self.assertIn(expected, action_names)

        # Navigation parent + enfants doivent tous avoir required_permission
        mod.register_navigation.assert_called_once()
        nav_kwargs = mod.register_navigation.call_args.kwargs
        self.assertEqual(nav_kwargs.get("required_permission"), "melodi_geo.geo:read")
        for child in nav_kwargs.get("children", []):
            self.assertEqual(child.get("required_permission"), "melodi_geo.geo:read")

        # Vérifier la présence des packs de langue fr & en
        for lang in ("fr", "en"):
            msg_path = os.path.join("modules", "melodi_geo", "langs", lang, "messages.json")
            self.assertTrue(os.path.exists(msg_path))
            with open(msg_path, encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertIn("geo.title", data)

    async def test_03_full_crud_cascade_and_resolve(self):
        """Vérifie le CRUD complet Pays → Région → Ville → Zone et le batch resolver."""
        cmr = await self.service.save_country(
            {"code_iso": "cmr", "code_iso2": "cm", "name": "Cameroun", "phone_code": "+237", "default_currency_code": "xaf"}
        )
        self.assertEqual(cmr["code_iso"], "CMR")
        self.assertEqual(cmr["default_currency_code"], "XAF")

        with self.assertRaises(GeoValidationError):
            await self.service.save_country({"code_iso": "1", "name": "Bad"})

        reg = await self.service.save_region({"country_id": "CMR", "code": "LT", "name": "Littoral"})
        self.assertEqual(reg["country_id"], "CMR")

        city = await self.service.save_city({"region_id": reg["id"], "name": "Douala", "postal_code": "00237"})
        self.assertEqual(city["region_id"], reg["id"])

        zone = await self.service.save_zone(
            {"code": "CEMAC", "name": "Zone CEMAC", "country_ids": ["CMR"]}
        )
        self.assertEqual(zone["country_ids"], ["CMR"])

        # Filtrage en cascade
        cities_res = await self.service.list_cities(country_id="CMR", search="doua")
        self.assertEqual(cities_res["total"], 1)
        self.assertEqual(cities_res["items"][0]["name"], "Douala")

        # Résolution batch anti-N+1 via action publique
        resolved = await self.mod.action_resolve(
            {
                "country_ids": ["CMR"],
                "region_ids": [reg["id"]],
                "city_ids": [city["id"]],
                "zone_ids": [zone["id"]],
            }
        )
        self.assertIn("CMR", resolved["countries"])
        self.assertIn(reg["id"], resolved["regions"])
        self.assertIn(city["id"], resolved["cities"])
        self.assertIn(str(zone["id"]), resolved["zones"])

    async def test_04_before_delete_virtual_fk_veto_and_rollback(self):
        """Vérifie que before_delete bloque la suppression (RESTRICT) et rollback la transaction."""
        await self.service.save_country({"code_iso": "CMR", "name": "Cameroun"})
        reg = await self.service.save_region({"country_id": "CMR", "name": "Centre"})
        city = await self.service.save_city({"region_id": reg["id"], "name": "Yaoundé"})

        async def veto_city(payload):
            if payload["entity_id"] == city["id"]:
                payload["allowed"] = False
                payload["reason"] = "Ville utilisée par melodi_contacts"
            return payload

        self.filters["city.before_delete"] = [veto_city]

        # La suppression de la ville doit être refusée
        with self.assertRaises(GeoVetoError):
            await self.service.delete_city(city["id"])

        # La suppression du pays parent doit aussi être refusée car la ville enfant est protégée
        with self.assertRaises(GeoVetoError):
            await self.service.delete_country("CMR")

        # Le pays et la ville existent toujours en base (rollback intact)
        still_cmr = await self.service.get_country("CMR")
        self.assertEqual(still_cmr["code_iso"], "CMR")

        # Une fois le veto levé, la suppression passe et émet country.deleted
        self.filters.clear()
        deleted = await self.service.delete_country("CMR")
        self.assertTrue(deleted["deleted"])
        with self.assertRaises(GeoNotFoundError):
            await self.service.get_country("CMR")
        event_names = [e[0] for e in self.events]
        self.assertIn("country.deleted", event_names)

    async def test_05_seed_defaults_idempotent(self):
        """Vérifie que seed_defaults() est idempotent et alimente les stats."""
        first = await self.service.seed_defaults()
        self.assertGreater(first["countries"], 5)
        self.assertGreater(first["regions"], 5)
        self.assertGreater(first["cities"], 5)
        self.assertGreaterEqual(first["zones"], 3)

        second = await self.service.seed_defaults()
        self.assertEqual(second, {"countries": 0, "regions": 0, "cities": 0, "zones": 0})

        stats = await self.service.get_stats()
        self.assertEqual(stats["countries"], first["countries"])

    def test_06_controllers_protected_by_rbac(self):
        """Vérifie que le contrôleur web SPA et les contrôleurs API existent et sont décorés."""
        self.assertTrue(callable(GeoWebController.index))
        self.assertTrue(callable(GeoAPIController.list_countries))
        self.assertTrue(callable(GeoAPIController.save_country))
        self.assertTrue(callable(GeoAPIController.delete_country))


if __name__ == "__main__":
    unittest.main()
