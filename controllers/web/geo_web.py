from __future__ import annotations

from core.page_builder import Component, Page
from core.routing import Request, Response
from core.routing.decorator import require_permission
from base.components import admin_layout


class GeoWebController:
    """Contrôleur Web SPA pour MELODI Géographie (/admin/melodi_geo/).
    Aucune requête DB ici : Jinja2 sert uniquement le squelette HTML rapide.
    """

    @staticmethod
    @require_permission("melodi_geo.geo:read")
    async def index(request: Request, response: Response):
        content = Component(module_name="melodi_geo", name="geo_shell")
        content.add_template("spa/geo_shell.html")
        page = Page("MELODI Géographie", admin_layout(content))
        return await response.render_page(page)
