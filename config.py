from __future__ import annotations

from core import get_prefix_table
from core.db.base_module_tables import BaseModuleTables

MODULE_NAME = "melodi_geo"
PREFIX_TABLE = get_prefix_table(MODULE_NAME)


class GeoTables(BaseModuleTables):
    """Tables SQL dynamiquement préfixées pour le module melodi_geo."""

    COUNTRIES = f"{PREFIX_TABLE}countries"
    REGIONS = f"{PREFIX_TABLE}regions"
    CITIES = f"{PREFIX_TABLE}cities"
    ZONES = f"{PREFIX_TABLE}zones"
    ZONE_COUNTRIES = f"{PREFIX_TABLE}zone_countries"


class GeoConfig:
    """Paramètres d'exécution et bornes de pagination du module melodi_geo."""

    DEFAULT_LIMIT = 50
    MAX_LIMIT = 500
    DEFAULT_CURRENCY_CODE = "XAF"
