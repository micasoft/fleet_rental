import base64
from datetime import timedelta

from lxml import etree

from odoo import fields
from odoo.tests import Form, tagged

from .common import FleetRentalCommon

PNG = base64.b64encode(b'\x89PNG\r\n\x1a\n')
PICKUP_SEARCH = 'fleet_rental.car_rental_contract_pickup_search'
DROPOFF_SEARCH = 'fleet_rental.car_rental_contract_dropoff_search'


@tagged('post_install', '-at_install', 'fleet_rental')
class TestViews(FleetRentalCommon):
    """Every screen loads for the people who use it."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        me = cls.user_limited.partner_id
        cls.contract = cls.make_contract(cls, handle_pickup=me.id, handle_dropoff=me.id)
        cls.contract.action_confirm()

    def action_views(self, xmlid, user):
        action = self.env.ref(xmlid)
        views = [(view.view_id.id, view.view_mode) for view in action.view_ids] \
            or [(False, mode) for mode in action.view_mode.split(',')]
        views.append((action.search_view_id.id, 'search'))
        result = self.env[action.res_model].with_user(user).get_views(
            views, {'load_filters': True, 'action_id': action.id})
        return action, result

    # -- pickup / drop-off (phone) ------------------------------------------------

    def test_staff_actions_load_for_limited_user(self):
        for xmlid in ('fleet_rental.action_car_rental_contract_pickup',
                      'fleet_rental.action_car_rental_contract_dropoff'):
            with self.subTest(action=xmlid):
                action, result = self.action_views(xmlid, self.user_limited)
                self.assertEqual(action.view_mode.split(',')[0], 'kanban')
                self.assertIn('kanban', result['views'])
                self.assertIn('search', result['views'])

    def test_pickup_form_as_limited_user(self):
        with Form(self.contract.with_user(self.user_limited),
                  view='fleet_rental.car_rental_contract_pickup_form') as form:
            form.meters_pickup_value = 12000
            form.signature_pickup = PNG
        self.assertEqual(self.contract.meters_pickup_value, 12000)

    def test_dropoff_form_as_limited_user(self):
        self.contract.action_run()
        with Form(self.contract.with_user(self.user_limited),
                  view='fleet_rental.car_rental_contract_dropoff_form') as form:
            form.meters_dropoff_value = 12500
        self.assertEqual(self.contract.meters_dropoff_value, 12500)

    def test_contact_phones(self):
        """The staff see the customer's and driver's numbers, to call them."""
        self.customer.mobile = '+351 912 000 000'
        contract = self.contract.with_user(self.user_limited)
        self.assertEqual((contract.customer_phone, contract.customer_mobile),
                         ('+351 111 111 111', '+351 912 000 000'))
        self.assertFalse(contract.driver_phone)

    def form_arch(self, xmlid):
        view = self.env.ref(xmlid)
        arch = self.env['car.rental.contract'].with_user(self.user_limited).get_views(
            [(view.id, 'form')])['views']['form']['arch']
        return etree.fromstring(arch)

    def test_handover_forms_for_phone(self):
        """Phone layout: Complete button in the page (not folded in the header),
        fuel slider, numeric km, tap-to-call numbers shown only when set."""
        for xmlid, button, km, fuel, state in (
                ('fleet_rental.car_rental_contract_pickup_form', 'action_complete_pickup',
                 'meters_pickup_value', 'fuel_tunk_pickup', 'reserved'),
                ('fleet_rental.car_rental_contract_dropoff_form', 'action_complete_dropoff',
                 'meters_dropoff_value', 'fuel_tunk_dropoff', 'running')):
            with self.subTest(form=xmlid):
                arch = self.form_arch(xmlid)
                self.assertIn('o_fleet_rental_handover', arch.get('class'))
                self.assertFalse(arch.xpath(f"//header//button[@name='{button}']"))
                [complete] = arch.xpath(f"//sheet//button[@name='{button}']")
                self.assertIn('btn-lg', complete.get('class'))
                self.assertIn(state, complete.get('invisible'))
                self.assertEqual(arch.xpath(f"//field[@name='{fuel}']")[0].get('widget'),
                                 'fleet_rental_fuel_slider')
                self.assertIn("'type': 'number'",
                              arch.xpath(f"//field[@name='{km}']")[0].get('options'))
                for phone in ('customer_phone', 'customer_mobile', 'driver_phone', 'driver_mobile'):
                    [node] = arch.xpath(f"//field[@name='{phone}']")
                    self.assertEqual(node.get('widget'), 'phone')
                    self.assertIn(phone, node.get('invisible'))

    def test_handover_time_widget(self):
        """Picked up at / Dropped off at: the phone's own picker plus a Now button."""
        for xmlid, field in (('fleet_rental.car_rental_contract_pickup_form', 'rent_pickup_date'),
                             ('fleet_rental.car_rental_contract_dropoff_form', 'rent_dropoff_date')):
            with self.subTest(form=xmlid):
                [node] = self.form_arch(xmlid).xpath(f"//field[@name='{field}']")
                self.assertEqual(node.get('widget'), 'fleet_rental_handover_datetime')

    def test_pickup_form_records_fuel(self):
        with Form(self.contract.with_user(self.user_limited),
                  view='fleet_rental.car_rental_contract_pickup_form') as form:
            form.fuel_tunk_pickup = 75
        self.assertEqual(self.contract.fuel_tunk_pickup, 75)

    def test_staff_today_filters(self):
        now = fields.Datetime.now().replace(hour=12, minute=0, second=0)
        today = self.make_contract(vehicle_id=self.vehicle2.id, rent_start_date=now,
                                   rent_end_date=now + timedelta(days=3))
        tomorrow = self.make_contract(vehicle_id=self.vehicle2.id,
                                      rent_start_date=now + timedelta(days=4, hours=-12),
                                      rent_end_date=now + timedelta(days=6))
        Contract = self.env['car.rental.contract']
        pickups = Contract.search(self.filter_domain(PICKUP_SEARCH, 'pickup_today'))
        self.assertIn(today, pickups)
        self.assertNotIn(tomorrow, pickups)
        returns = Contract.search(self.filter_domain(DROPOFF_SEARCH, 'dropoff_today'))
        self.assertNotIn(today, returns)

    # -- back office (desktop) ---------------------------------------------------

    def test_contract_action_views_load(self):
        action, result = self.action_views('fleet_rental.action_car_rental_contract', self.user_normal)
        for view_type in ('list', 'kanban', 'calendar', 'form', 'search'):
            self.assertIn(view_type, result['views'])

    def test_contract_form_opens(self):
        with Form(self.contract.with_user(self.user_normal),
                  view='fleet_rental.car_rental_contract_form') as form:
            form.notes = 'Customer asked for a baby seat'
        self.assertEqual(self.contract.notes, 'Customer asked for a baby seat')

    def test_contract_form_creates(self):
        with Form(self.env['car.rental.contract'].with_user(self.user_normal),
                  view='fleet_rental.car_rental_contract_form') as form:
            form.customer_id = self.customer
            form.driver_id = self.driver
            form.vehicle_id = self.vehicle2
            form.rent_start_date = fields.Datetime.to_datetime('2026-05-02 10:00:00')
            form.rent_end_date = fields.Datetime.to_datetime('2026-05-04 10:00:00')
            form.pickup_location = 'Porto'
            form.dropoff_location = 'Porto'
        self.assertEqual(form.record.rent_cost, 120)

    def test_contract_search_filters(self):
        search = 'fleet_rental.car_rental_contract_search'
        draft = self.make_contract(vehicle_id=self.vehicle2.id)
        Contract = self.env['car.rental.contract']
        self.assertIn(draft, Contract.search(self.filter_domain(search, 'filter_quote')))
        reserved = Contract.search(self.filter_domain(search, 'filter_reserved'))
        self.assertIn(self.contract, reserved)
        self.assertNotIn(draft, reserved)
        self.contract.action_run()
        self.assertIn(self.contract, Contract.search(self.filter_domain(search, 'filter_running')))
        self.contract.force_checking()
        self.assertIn(self.contract, Contract.search(self.filter_domain(search, 'filter_to_check')))
        mine = Contract.with_user(self.user_normal).search(
            self.filter_domain(search, 'filter_mine', self.user_normal))
        self.assertNotIn(self.contract, mine)

    # -- other screens -----------------------------------------------------------

    def test_settings_form_loads(self):
        Form(self.env['res.config.settings'])
        arch = self.env['res.config.settings'].get_views([(False, 'form')])['views']['form']['arch']
        self.assertIn('<app ', arch)
        self.assertIn('name="fleet_rental"', arch)

    def test_partner_vehicle_tools_forms_open(self):
        with Form(self.driver) as form:
            form.license = 'P-123456'
        self.assertEqual(self.driver.license, 'P-123456')
        with Form(self.vehicle) as form:
            form.deposit = 500
        with Form(self.tool_once.with_user(self.user_normal)) as form:
            form.price = 12

    def test_analysis_action_has_graph(self):
        action = self.env.ref('fleet_rental.action_fleet_rental_analysis')
        self.assertEqual(action.view_mode.split(',')[0], 'graph')
        self.env['report.fleet.rental'].with_user(self.user_normal).get_views(
            [(False, 'graph'), (False, 'pivot')])
