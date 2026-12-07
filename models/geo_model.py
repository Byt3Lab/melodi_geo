"""
modules/melodi_geo/models/geo_model.py
======================================
Modèles de persistance du référentiel géographique MELODI.

Hiérarchie intra-module : Country → Region → City
Zone commerciale virtuelle : GeographicZone ←M2M→ Country

Toutes les contraintes et index sont préfixés dynamiquement via `GeoTables`.
Aucune clé étrangère SQL physique inter-modules n'est définie ici.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    Column,
    ForeignKey as SAFK,
    Index,
    Integer as SAInteger,
    String as SAString,
    Table,
    UniqueConstraint,
)
from core.orm.model import (
    BaseModel,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Mapped,
    String,
    Text,
    mapped_column,
    relationship,
)
from modules.melodi_geo.config import GeoTables


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ─── Table d'association M2M intra-module : Zone ↔ Country ───────────────────
geo_zone_country_rel_table = Table(
    GeoTables.ZONE_COUNTRIES,
    BaseModel.metadata,
    Column(
        "zone_id",
        SAInteger,
        SAFK(
            f"{GeoTables.ZONES}.id",
            name=f"fk_{GeoTables.ZONE_COUNTRIES}_zone_id",
            ondelete="CASCADE",
        ),
        primary_key=True,
        nullable=False,
    ),
    Column(
        "country_id",
        SAString(3),
        SAFK(
            f"{GeoTables.COUNTRIES}.code_iso",
            name=f"fk_{GeoTables.ZONE_COUNTRIES}_country_id",
            ondelete="CASCADE",
        ),
        primary_key=True,
        nullable=False,
    ),
)


class CountryModel(BaseModel):
    """Pays — entité racine du référentiel géographique (PK = code ISO alpha-3)."""

    __tablename__ = GeoTables.COUNTRIES
    __table_args__ = (
        UniqueConstraint("name", name=f"uq_{GeoTables.COUNTRIES}_name"),
        Index(f"ix_{GeoTables.COUNTRIES}_active", "is_active"),
        Index(f"ix_{GeoTables.COUNTRIES}_iso2", "code_iso2"),
    )

    code_iso: Mapped[str] = mapped_column(String(3), primary_key=True)
    code_iso2: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone_code: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    # Identifiant logique vers melodi_currency (pas de FK SQL physique inter-modules)
    default_currency_code: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    regions: Mapped[List["RegionModel"]] = relationship(
        "RegionModel",
        back_populates="country",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def to_dict(self, include_counts: bool = False) -> dict:
        data = {
            "id": self.code_iso,
            "code_iso": self.code_iso,
            "code_iso2": self.code_iso2,
            "name": self.name,
            "phone_code": self.phone_code,
            "default_currency_code": self.default_currency_code,
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_counts:
            data["regions_count"] = len(self.regions or [])
        return data


class RegionModel(BaseModel):
    """Région / Province / État — second niveau hiérarchique."""

    __tablename__ = GeoTables.REGIONS
    __table_args__ = (
        UniqueConstraint(
            "country_id", "name", name=f"uq_{GeoTables.REGIONS}_country_name"
        ),
        Index(f"ix_{GeoTables.REGIONS}_country_active", "country_id", "is_active"),
    )

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    country_id: Mapped[str] = mapped_column(
        String(3),
        ForeignKey(
            f"{GeoTables.COUNTRIES}.code_iso",
            name=f"fk_{GeoTables.REGIONS}_country_id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    country: Mapped["CountryModel"] = relationship(
        "CountryModel",
        back_populates="regions",
        lazy="selectin",
    )
    cities: Mapped[List["CityModel"]] = relationship(
        "CityModel",
        back_populates="region",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def to_dict(self, include_counts: bool = False) -> dict:
        data = {
            "id": self.id,
            "code": self.code or self.id,
            "country_id": self.country_id,
            "country_name": self.country.name if getattr(self, "country", None) else None,
            "name": self.name,
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_counts:
            data["cities_count"] = len(self.cities or [])
        return data


class CityModel(BaseModel):
    """Ville / Commune — troisième niveau hiérarchique."""

    __tablename__ = GeoTables.CITIES
    __table_args__ = (
        UniqueConstraint(
            "region_id", "name", name=f"uq_{GeoTables.CITIES}_region_name"
        ),
        Index(f"ix_{GeoTables.CITIES}_region_active", "region_id", "is_active"),
    )

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    region_id: Mapped[str] = mapped_column(
        String(100),
        ForeignKey(
            f"{GeoTables.REGIONS}.id",
            name=f"fk_{GeoTables.CITIES}_region_id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    postal_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    region: Mapped["RegionModel"] = relationship(
        "RegionModel",
        back_populates="cities",
        lazy="selectin",
    )

    def to_dict(self) -> dict:
        region = getattr(self, "region", None)
        return {
            "id": self.id,
            "region_id": self.region_id,
            "region_name": region.name if region else None,
            "country_id": region.country_id if region else None,
            "name": self.name,
            "postal_code": self.postal_code,
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class GeographicZoneModel(BaseModel):
    """Zone géographique / commerciale regroupant plusieurs pays (ex: CEMAC, UEMOA, UE)."""

    __tablename__ = GeoTables.ZONES
    __table_args__ = (
        UniqueConstraint("code", name=f"uq_{GeoTables.ZONES}_code"),
        UniqueConstraint("name", name=f"uq_{GeoTables.ZONES}_name"),
        Index(f"ix_{GeoTables.ZONES}_active", "is_active"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    countries: Mapped[List["CountryModel"]] = relationship(
        "CountryModel",
        secondary=geo_zone_country_rel_table,
        lazy="selectin",
    )

    def to_dict(self) -> dict:
        country_list = self.countries or []
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "is_active": bool(self.is_active),
            "country_ids": [c.code_iso for c in country_list],
            "countries": [c.to_dict() for c in country_list],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
