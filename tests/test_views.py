import base64
from datetime import timedelta

from lxml import etree

from odoo import Command, fields
from odoo.osv import expression
from odoo.tests import Form, tagged
from odoo.tools import file_open

from .common import FleetRentalCommon

PNG = base64.b64encode(b'\x89PNG\r\n\x1a\n')
HANDOVER_ACTION = 'fleet_rental.action_car_rental_contract_handover'
HANDOVER_FORM = 'fleet_rental.car_rental_contract_handover_form'
HANDOVER_SEARCH = 'fleet_rental.car_rental_contract_handover_search'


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

    # -- handovers (phone) -------------------------------------------------------

    def test_handover_action_loads_for_limited_user(self):
        action, result = self.action_views(HANDOVER_ACTION, self.user_limited)
        self.assertEqual(action.view_mode.split(',')[0], 'kanban')
        self.assertIn('kanban', result['views'])
        self.assertIn('search', result['views'])
        self.assertEqual(action.domain, "[('state', 'in', ['reserved', 'running', 'checking'])]")
        for default in ('today', 'reserved', 'running'):
            self.assertIn(f"'search_default_{default}': 1", action.context)
        self.assertNotIn('search_default_checking', action.context)

    def test_one_handover_screen(self):
        """The separate pickup and drop-off screens are gone."""
        for xmlid in ('action_car_rental_contract_pickup', 'action_car_rental_contract_dropoff',
                      'menu_car_rental_contract_pickup', 'menu_car_rental_contract_dropoff',
                      'car_rental_contract_pickup_form', 'car_rental_contract_dropoff_form',
                      'car_rental_contract_pickup_search', 'car_rental_contract_dropoff_search',
                      'car_rental_contract_pickup_kanban', 'car_rental_contract_dropoff_kanban',
                      'car_rental_contract_pickup_list', 'car_rental_contract_dropoff_list'):
            with self.subTest(xmlid=xmlid):
                self.assertFalse(self.env.ref(f'fleet_rental.{xmlid}', raise_if_not_found=False))
        menu = self.env.ref('fleet_rental.menu_car_rental_contract_handover')
        self.assertEqual(menu.action, self.env.ref(HANDOVER_ACTION))

    def test_pickup_form_as_limited_user(self):
        with Form(self.contract.with_user(self.user_limited), view=HANDOVER_FORM) as form:
            form.meters_pickup_value = 12000
            form.signature_pickup = PNG
        self.assertEqual(self.contract.meters_pickup_value, 12000)

    def test_dropoff_form_as_limited_user(self):
        self.contract.action_run()
        with Form(self.contract.with_user(self.user_limited), view=HANDOVER_FORM) as form:
            form.meters_dropoff_value = 12500
        self.assertEqual(self.contract.meters_dropoff_value, 12500)

    def test_handover_date(self):
        """The date the staff act on: the start while reserved, then the end."""
        self.assertEqual(self.contract.handover_date, self.contract.rent_start_date)
        self.contract.action_run()
        self.assertEqual(self.contract.handover_date, self.contract.rent_end_date)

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

    def test_handover_form_for_phone(self):
        """Phone layout: Complete buttons in the page (not folded in the header),
        fuel sliders, numeric km, tap-to-call numbers shown only when set."""
        arch = self.form_arch(HANDOVER_FORM)
        self.assertIn('o_fleet_rental_handover', arch.get('class'))
        for button, km, fuel, state in (
                ('action_complete_pickup', 'meters_pickup_value', 'fuel_tunk_pickup', 'reserved'),
                ('action_complete_dropoff', 'meters_dropoff_value', 'fuel_tunk_dropoff', 'running')):
            with self.subTest(button=button):
                self.assertFalse(arch.xpath(f"//header//button[@name='{button}']"))
                [complete] = arch.xpath(f"//sheet//button[@name='{button}']")
                self.assertIn('btn-lg', complete.get('class'))
                self.assertIn(state, complete.get('invisible'))
                for node in arch.xpath(f"//field[@name='{fuel}']"):
                    self.assertEqual(node.get('widget'), 'fleet_rental_fuel_slider')
                self.assertTrue(any("'type': 'number'" in (node.get('options') or '')
                                    for node in arch.xpath(f"//field[@name='{km}']")))
        for phone in ('customer_phone', 'customer_mobile', 'driver_phone', 'driver_mobile'):
            [node] = arch.xpath(f"//field[@name='{phone}']")
            self.assertEqual(node.get('widget'), 'phone')
            self.assertIn(phone, node.get('invisible'))

    def test_handover_form_shows_deposit_currency(self):
        """The deposit reads "500,00 €": the form loads the currency it needs."""
        view = self.env.ref(HANDOVER_FORM)
        result = self.env['car.rental.contract'].with_user(self.user_limited).get_views(
            [(view.id, 'form')])
        self.assertIn('company_currency_id', result['models']['car.rental.contract']['fields'])
        self.assertTrue(self.form_arch(HANDOVER_FORM).xpath("//field[@name='company_currency_id']"))

    def test_handover_widgets_accessible(self):
        """Screen readers get a name for the fuel slider, the time input and
        the Now button; the slider does not snap an old 73 % to 75 %."""
        for path, xpaths in (
                ('fleet_rental/static/src/xml/fuel_slider.xml', ["//input[@type='range']"]),
                ('fleet_rental/static/src/xml/handover_datetime.xml',
                 ["//input[@type='datetime-local']", "//button"])):
            with file_open(path, 'rb') as f:
                templates = etree.fromstring(f.read())
            for xpath in xpaths:
                with self.subTest(path=path, node=xpath):
                    [node] = templates.xpath(xpath)
                    self.assertTrue(node.get('aria-label') or node.get('t-att-aria-label'))
        with file_open('fleet_rental/static/src/xml/fuel_slider.xml', 'rb') as f:
            [slider] = etree.fromstring(f.read()).xpath("//input[@type='range']")
        self.assertEqual(slider.get('step'), 'any')

    def test_handover_time_widget(self):
        """Picked up at / Dropped off at: the phone's own picker plus a Now button."""
        arch = self.form_arch(HANDOVER_FORM)
        for field in ('rent_pickup_date', 'rent_dropoff_date'):
            with self.subTest(field=field):
                [node] = arch.xpath(f"//field[@name='{field}']")
                self.assertEqual(node.get('widget'), 'fleet_rental_handover_datetime')

    def test_pickup_form_records_fuel(self):
        with Form(self.contract.with_user(self.user_limited), view=HANDOVER_FORM) as form:
            form.fuel_tunk_pickup = 75
        self.assertEqual(self.contract.fuel_tunk_pickup, 75)

    def handovers(self, *filters, user=None):
        """Contracts the handover screen shows with `filters` on (OR within a
        group, as the web client does for filters without separator)."""
        domain = [('state', 'in', ['reserved', 'running', 'checking'])]
        for group in filters:
            names = group if isinstance(group, tuple) else (group,)
            domain = expression.AND([domain, expression.OR(
                [self.filter_domain(HANDOVER_SEARCH, name, user) for name in names])])
        Contract = self.env['car.rental.contract']
        return (Contract.with_user(user) if user else Contract).search(domain)

    def car(self, plate):
        return self.env['fleet.vehicle'].create({
            'model_id': self.model.id, 'owner': self.owner.id, 'license_plate': plate,
            'company_id': self.company.id,
            'rental_cost': [Command.create({'day_from': 1, 'day_to': 400, 'cost_per_day': 60})]})

    def handover_contract(self, plate, start, end, state):
        contract = self.make_contract(vehicle_id=self.car(plate).id,
                                      rent_start_date=start, rent_end_date=end)
        contract.action_confirm()
        if state == 'running':
            contract.action_run()
        return contract

    def test_handover_filters(self):
        now = fields.Datetime.now().replace(hour=12, minute=0, second=0)
        day = timedelta(days=1)
        pickup_today = self.handover_contract('HO-01', now, now + 3 * day, 'reserved')
        pickup_later = self.handover_contract('HO-02', now + 4 * day, now + 6 * day, 'reserved')
        return_today = self.handover_contract('HO-03', now - 3 * day, now, 'running')
        late = self.handover_contract('HO-04', now - 10 * day, now - 5 * day, 'running')

        default = self.handovers('today', ('reserved', 'running'))
        self.assertIn(pickup_today, default)
        self.assertIn(return_today, default)
        self.assertNotIn(pickup_later, default)
        self.assertNotIn(late, default)
        self.assertIn(pickup_later, self.handovers('week'))
        self.assertNotIn(pickup_today, self.handovers('tomorrow'))
        self.assertEqual(self.handovers('late') & (pickup_today | late), late)
        self.assertEqual(self.handovers('running') & (pickup_today | return_today), return_today)
        return_today.write({'meters_dropoff_value': 99999})
        return_today.action_complete_dropoff()
        self.assertIn(return_today, self.handovers('checking'))
        self.assertNotIn(return_today, self.handovers('today', ('reserved', 'running')))

    def test_handover_mine_filter(self):
        mine = self.handovers('mine', user=self.user_limited)
        self.assertIn(self.contract, mine)
        self.contract.handle_pickup = self.user_normal.partner_id
        self.assertIn(self.contract, self.handovers('mine', user=self.user_limited))
        self.assertNotIn(self.contract, self.handovers('mine', user=self.user_manager))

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
