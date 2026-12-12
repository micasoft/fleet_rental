#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2024-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Techno Solutions(<https://www.cybrosys.com>)
#
#    You can modify it under the terms of the GNU AFFERO
#    GENERAL PUBLIC LICENSE (AGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU AFFERO GENERAL PUBLIC LICENSE (AGPL v3) for more details.
#
#    You should have received a copy of the GNU AFFERO GENERAL PUBLIC LICENSE
#    (AGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################
{
    'name': 'Fleet Rental Management',
    'version': "18.0.2.0.0",
    'category': "Extra Tools",
    'summary': "Rent vehicles from your fleet: quotes, bookings, handovers and invoicing",
    'description': """
Vehicle rental on top of Odoo Fleet: quotes and reservations priced from each
vehicle's daily rates, pickups and drop-offs recorded by the staff on their
phone (km, fuel, photos, signature), and the rental invoiced through Accounting.
""",
    'author': 'Jorge Carneiro',
    'company': 'micasoft',
    'maintainer': 'micasoft',
    'website': "https://github.com/micasoft/fleet_rental",
    'depends': ['base', 'account', 'fleet', 'mail', 'contacts', 'calendar'],
    'data': [
        'security/fleet_rental_groups.xml',
        'security/fleet_rental_security.xml',
        'security/ir.model.access.csv',
        'data/fleet_rental_data.xml',
        'data/ir_cron_data.xml',
        'data/mail_template_data.xml',
        'views/car_rental_contract_views.xml',
        'views/car_rental_contract_handover_views.xml',
        'views/car_tools_views.xml',
        'views/res_config_settings_views.xml',
        'views/webclient_templates.xml',
        'views/res_partner_views.xml',
        'views/fleet_vehicle_views.xml',
        'reports/report_fleet_rental.xml',
        'reports/report_fleet_rental_contract.xml',
        'reports/report_fleet_rental_reserve.xml'
    ],
    'assets': {
        'web.assets_backend': [
            'fleet_rental/static/src/css/attachment_preview.css',
            'fleet_rental/static/src/js/many2many_preview.js',
            'fleet_rental/static/src/xml/attachment_preview.xml',
            'fleet_rental/static/src/css/handover.scss',
            'fleet_rental/static/src/js/fuel_slider.js',
            'fleet_rental/static/src/xml/fuel_slider.xml',
            'fleet_rental/static/src/js/handover_datetime.js',
            'fleet_rental/static/src/xml/handover_datetime.xml',
        ]
    },
    'images': ['static/description/banner.jpg'],
    'license': 'AGPL-3',
    'installable': True,
    'application': True,
    'auto_install': False
}
