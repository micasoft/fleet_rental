"""The phone app (Add to Home Screen) shows the rental icon and name, not Odoo's.

The icons are drawn by dev/make-app-icons.
"""
import json

from odoo import http
from odoo.http import request
from odoo.addons.web.controllers.webmanifest import WebManifest

MODULE = 'fleet_rental'
COLOR = '#1F4E79'      # the icon background
ICON_192 = f'/{MODULE}/static/img/app-icon-192.png'
ICON_512 = f'/{MODULE}/static/img/app-icon-512.png'
ICON_IOS = f'/{MODULE}/static/img/app-icon-ios.png'


def _icons():
    return [{'src': src, 'sizes': size, 'type': 'image/png', 'purpose': 'any maskable'}
            for src, size in ((ICON_192, '192x192'), (ICON_512, '512x512'))]


class FleetRentalWebManifest(WebManifest):

    def _get_webmanifest(self):
        manifest = super()._get_webmanifest()
        name = request.env['ir.config_parameter'].sudo().get_param('web.web_app_name')
        manifest.update(
            name=name or request.env.company.name,
            icons=_icons(),
            background_color=COLOR,
            theme_color=COLOR,
        )
        return manifest

    def _icon_path(self):
        return ICON_192.lstrip('/')

    def _get_scoped_app_icons(self, app_id):
        if app_id != MODULE:
            return super()._get_scoped_app_icons(app_id)
        # First the iPhone one: /scoped_app_icon_png serves the first icon.
        return [{'src': ICON_IOS, 'sizes': '180x180', 'type': 'image/png', 'purpose': 'any'}] + _icons()

    @http.route()
    def scoped_app_manifest(self, app_id, path, app_name=''):
        response = super().scoped_app_manifest(app_id, path, app_name)
        if app_id == MODULE:
            manifest = json.loads(response.data)
            manifest.update(background_color=COLOR, theme_color=COLOR)
            response.data = json.dumps(manifest)
        return response
