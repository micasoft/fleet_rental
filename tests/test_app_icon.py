import base64
from urllib.parse import parse_qs, urlsplit

from odoo.tests import HttpCase, tagged
from odoo.tools import file_open

ICON_192 = '/fleet_rental/static/img/app-icon-192.png'
ICON_512 = '/fleet_rental/static/img/app-icon-512.png'
ICON_IOS = '/fleet_rental/static/img/app-icon-ios.png'
BLUE = '#1F4E79'


@tagged('post_install', '-at_install', 'fleet_rental')
class TestAppIcon(HttpCase):
    """The phone app (Add to Home Screen) shows the rental icon, not Odoo's."""

    def manifest(self, url='/web/manifest.webmanifest'):
        res = self.url_open(url)
        self.assertEqual(res.status_code, 200)
        return res.json()

    def test_manifest_icons(self):
        manifest = self.manifest()
        self.assertEqual([i['src'] for i in manifest['icons']], [ICON_192, ICON_512])
        self.assertEqual([i['sizes'] for i in manifest['icons']], ['192x192', '512x512'])
        self.assertTrue(all(i['purpose'] == 'any maskable' for i in manifest['icons']))
        self.assertEqual(manifest['theme_color'], BLUE)
        self.assertEqual(manifest['background_color'], BLUE)

    def test_icons_are_served(self):
        for src in (ICON_192, ICON_512, ICON_IOS):
            res = self.url_open(src)
            self.assertEqual(res.status_code, 200, src)
            self.assertEqual(res.headers['Content-Type'], 'image/png', src)

    def test_manifest_name_defaults_to_company(self):
        params = self.env['ir.config_parameter'].sudo()
        params.set_param('web.web_app_name', False)
        self.assertEqual(self.manifest()['name'], self.env.company.name)
        params.set_param('web.web_app_name', 'PT Cars')
        self.assertEqual(self.manifest()['name'], 'PT Cars')

    def test_iphone_icon_in_web_client(self):
        self.authenticate('admin', 'admin')
        html = self.url_open('/odoo').text
        self.assertIn(f'<link rel="apple-touch-icon" href="{ICON_IOS}"/>', html)
        self.assertNotIn('odoo-icon-ios.png', html)
        self.assertIn(f'<meta name="theme-color" content="{BLUE}"/>', html)

    def test_offline_page_icon(self):
        with file_open(ICON_192.lstrip('/'), 'rb') as f:
            icon = base64.b64encode(f.read()).decode()
        self.assertIn(icon, self.url_open('/odoo/offline').text)

    def test_handover_app(self):
        """The Pickups & Drop-offs phone app uses the same icons."""
        manifest = self.manifest(
            '/web/manifest.scoped_app_manifest?app_id=fleet_rental&path=scoped_app/handovers')
        self.assertEqual([i['src'] for i in manifest['icons']], [ICON_IOS, ICON_192, ICON_512])
        self.assertEqual(manifest['theme_color'], BLUE)
        self.assertEqual(manifest['background_color'], BLUE)
        res = self.url_open('/scoped_app_icon_png?app_id=fleet_rental', allow_redirects=False)
        self.assertIn(res.status_code, (301, 302, 303))
        self.assertTrue(res.headers['Location'].endswith(ICON_IOS))

    def test_other_scoped_apps_keep_their_icon(self):
        manifest = self.manifest(
            '/web/manifest.scoped_app_manifest?app_id=fleet&path=scoped_app/fleet')
        self.assertEqual([i['src'] for i in manifest['icons']], ['/fleet/static/description/icon.svg'])
        self.assertNotEqual(manifest['theme_color'], BLUE)

    def test_handover_action_path(self):
        action = self.env.ref('fleet_rental.action_car_rental_contract_handover')
        self.assertEqual(action.path, 'handovers')

    def test_settings(self):
        arch = self.env['res.config.settings'].get_view()['arch']
        self.assertIn('name="web_app_name"', arch)
        self.assertIn('name="fleet_rental_handover_app_url"', arch)
        url = urlsplit(self.env['res.config.settings'].create({}).fleet_rental_handover_app_url)
        base = urlsplit(self.env['ir.config_parameter'].sudo().get_param('web.base.url'))
        self.assertEqual((url.scheme, url.netloc, url.path), (base.scheme, base.netloc, '/scoped_app'))
        query = parse_qs(url.query)
        self.assertEqual(query['app_id'], ['fleet_rental'])
        self.assertEqual(query['path'], ['scoped_app/handovers'])
        self.assertEqual(query['app_name'], ['Pickups & Drop-offs'])
        # The link opens the install page.
        res = self.url_open(f'/scoped_app?{url.query}')
        self.assertEqual(res.status_code, 200)
        self.assertIn('Pickups &amp; Drop-offs', res.text)

    def test_module_icon_matches_app_icon(self):
        """Odoo's app menu shows the same blue icon as the phone."""
        from PIL import Image
        with file_open('fleet_rental/static/description/icon.png', 'rb') as f:
            icon = Image.open(f)
            icon.load()
        self.assertEqual(icon.mode, 'RGB')
        self.assertEqual(icon.getpixel((2, 2)), (31, 78, 121))

    def test_browser_tab_icon(self):
        """The browser tab shows the rental icon, on the login page too."""
        favicon = '<link type="image/x-icon" rel="shortcut icon" href="/fleet_rental/static/img/favicon.ico"/>'
        self.assertIn(favicon, self.url_open('/web/login').text)
        self.authenticate('admin', 'admin')
        self.assertIn(favicon, self.url_open('/odoo').text)
        res = self.url_open('/fleet_rental/static/img/favicon.ico')
        self.assertEqual(res.status_code, 200)
