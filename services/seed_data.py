"""
modules/melodi_geo/services/seed_data.py
========================================
Jeu de données géographique de démarrage (idempotent) pour MELODI ERP.
Couvre la zone CEMAC, l'Afrique de l'Ouest francophone et les principaux pays partenaires.
"""
from __future__ import annotations

DEFAULT_COUNTRIES: list[dict] = [
    {"code_iso": "CMR", "code_iso2": "CM", "name": "Cameroun", "phone_code": "+237", "default_currency_code": "XAF"},
    {"code_iso": "GAB", "code_iso2": "GA", "name": "Gabon", "phone_code": "+241", "default_currency_code": "XAF"},
    {"code_iso": "COG", "code_iso2": "CG", "name": "République du Congo", "phone_code": "+242", "default_currency_code": "XAF"},
    {"code_iso": "TCD", "code_iso2": "TD", "name": "Tchad", "phone_code": "+235", "default_currency_code": "XAF"},
    {"code_iso": "CAF", "code_iso2": "CF", "name": "République Centrafricaine", "phone_code": "+236", "default_currency_code": "XAF"},
    {"code_iso": "GNQ", "code_iso2": "GQ", "name": "Guinée Équatoriale", "phone_code": "+240", "default_currency_code": "XAF"},
    {"code_iso": "CIV", "code_iso2": "CI", "name": "Côte d'Ivoire", "phone_code": "+225", "default_currency_code": "XOF"},
    {"code_iso": "SEN", "code_iso2": "SN", "name": "Sénégal", "phone_code": "+221", "default_currency_code": "XOF"},
    {"code_iso": "BEN", "code_iso2": "BJ", "name": "Bénin", "phone_code": "+229", "default_currency_code": "XOF"},
    {"code_iso": "TGO", "code_iso2": "TG", "name": "Togo", "phone_code": "+228", "default_currency_code": "XOF"},
    {"code_iso": "FRA", "code_iso2": "FR", "name": "France", "phone_code": "+33", "default_currency_code": "EUR"},
    {"code_iso": "BEL", "code_iso2": "BE", "name": "Belgique", "phone_code": "+32", "default_currency_code": "EUR"},
    {"code_iso": "CHE", "code_iso2": "CH", "name": "Suisse", "phone_code": "+41", "default_currency_code": "CHF"},
    {"code_iso": "CAN", "code_iso2": "CA", "name": "Canada", "phone_code": "+1", "default_currency_code": "CAD"},
]

DEFAULT_REGIONS: list[dict] = [
    {"id": "cmr_centre", "country_id": "CMR", "code": "CE", "name": "Centre"},
    {"id": "cmr_littoral", "country_id": "CMR", "code": "LT", "name": "Littoral"},
    {"id": "cmr_ouest", "country_id": "CMR", "code": "OU", "name": "Ouest"},
    {"id": "cmr_nord", "country_id": "CMR", "code": "NO", "name": "Nord"},
    {"id": "cmr_extreme_nord", "country_id": "CMR", "code": "EN", "name": "Extrême-Nord"},
    {"id": "cmr_adamaoua", "country_id": "CMR", "code": "AD", "name": "Adamaoua"},
    {"id": "cmr_est", "country_id": "CMR", "code": "ES", "name": "Est"},
    {"id": "cmr_sud", "country_id": "CMR", "code": "SU", "name": "Sud"},
    {"id": "cmr_nord_ouest", "country_id": "CMR", "code": "NW", "name": "Nord-Ouest"},
    {"id": "cmr_sud_ouest", "country_id": "CMR", "code": "SW", "name": "Sud-Ouest"},
    {"id": "gab_estuaire", "country_id": "GAB", "code": "ES", "name": "Estuaire"},
    {"id": "civ_abidjan", "country_id": "CIV", "code": "AB", "name": "District Autonome d'Abidjan"},
    {"id": "sen_dakar", "country_id": "SEN", "code": "DK", "name": "Dakar"},
    {"id": "fra_idf", "country_id": "FRA", "code": "IDF", "name": "Île-de-France"},
]

DEFAULT_CITIES: list[dict] = [
    {"id": "cmr_centre_yaounde", "region_id": "cmr_centre", "name": "Yaoundé", "postal_code": "00237"},
    {"id": "cmr_littoral_douala", "region_id": "cmr_littoral", "name": "Douala", "postal_code": "00237"},
    {"id": "cmr_ouest_bafoussam", "region_id": "cmr_ouest", "name": "Bafoussam", "postal_code": None},
    {"id": "cmr_nord_garoua", "region_id": "cmr_nord", "name": "Garoua", "postal_code": None},
    {"id": "cmr_sud_ouest_buea", "region_id": "cmr_sud_ouest", "name": "Buéa", "postal_code": None},
    {"id": "cmr_sud_ouest_limbe", "region_id": "cmr_sud_ouest", "name": "Limbé", "postal_code": None},
    {"id": "cmr_sud_kribi", "region_id": "cmr_sud", "name": "Kribi", "postal_code": None},
    {"id": "gab_estuaire_libreville", "region_id": "gab_estuaire", "name": "Libreville", "postal_code": None},
    {"id": "civ_abidjan_abidjan", "region_id": "civ_abidjan", "name": "Abidjan", "postal_code": None},
    {"id": "sen_dakar_dakar", "region_id": "sen_dakar", "name": "Dakar", "postal_code": None},
    {"id": "fra_idf_paris", "region_id": "fra_idf", "name": "Paris", "postal_code": "75000"},
]

DEFAULT_ZONES: list[dict] = [
    {
        "code": "CEMAC",
        "name": "Zone CEMAC",
        "description": "Communauté Économique et Monétaire de l'Afrique Centrale (XAF).",
        "country_ids": ["CMR", "GAB", "COG", "TCD", "CAF", "GNQ"],
    },
    {
        "code": "UEMOA",
        "name": "Zone UEMOA",
        "description": "Union Économique et Monétaire Ouest-Africaine (XOF).",
        "country_ids": ["CIV", "SEN", "BEN", "TGO"],
    },
    {
        "code": "EUROPE",
        "name": "Europe Francophone",
        "description": "Pays partenaires européens francophones.",
        "country_ids": ["FRA", "BEL", "CHE"],
    },
]
