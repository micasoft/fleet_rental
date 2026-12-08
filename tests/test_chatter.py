from freezegun import freeze_time

from odoo.tests import tagged

from .common import FleetRentalCommon


@tagged('post_install', '-at_install', 'fleet_rental')
class TestChatter(FleetRentalCommon):
    """Every e-mail sent to the customer, the salesperson or the pick-up and
    drop-off handlers stays on the contract's chatter, also once sent."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pickup_partner = cls.user_limited.partner_id
        cls.dropoff_partner = cls.user_normal.partner_id

    def set_param(self, key, value=True):
        self.env['ir.config_parameter'].sudo().set_param(key, value)

    def make(self, **vals):
        vals.setdefault('handle_pickup', self.pickup_partner.id)
        vals.setdefault('handle_dropoff', self.dropoff_partner.id)
        return self.make_contract(**vals)

    def send_queue(self):
        """Send the queued e-mails, as the mail queue cron does."""
        self.env['mail.mail'].sudo().search([('state', '=', 'outgoing')]).send()

    def logged(self, contract, subject_prefix):
        """Messages of the contract's chatter whose subject starts with the prefix."""
        contract.invalidate_recordset(['message_ids'])
        return contract.message_ids.filtered(lambda m: (m.subject or '').startswith(subject_prefix))

    def cron_model(self):
        return self.env['car.rental.contract'].with_user(self.env.ref('base.user_root'))

    # -- customer ---------------------------------------------------------------

    def test_quote_logged(self):
        contract = self.make()
        contract.action_send_quote()
        self.send_queue()
        message = self.logged(contract, 'Rental quote for')
        self.assertEqual(len(message), 1)
        self.assertIn(self.customer, message.partner_ids)
        self.assertEqual(message.author_id, self.company.partner_id)

    def test_reservation_logged(self):
        self.set_param('fleet_rental_send_booking')
        contract = self.confirm(self.make())
        self.send_queue()
        message = self.logged(contract, 'Reservation %s' % contract.name)
        self.assertEqual(len(message), 1)
        self.assertIn(self.customer, message.partner_ids)

    def test_recurring_reminder_logged(self):
        self.set_param('fleet_rental_send_recurring_reminder')
        contract = self.confirm(self.make(cost_frequency='daily', cost_generated=100))
        contract.action_run()
        with freeze_time('2026-03-02 12:00:00'):
            self.cron_model().fleet_scheduler()
        self.send_queue()
        message = self.logged(contract, 'Payment reminder for')
        self.assertEqual(len(message), 1)
        self.assertIn(self.customer, message.partner_ids)

    def test_first_payment_logged(self):
        contract = self.confirm(self.make())
        contract.action_run()
        contract.action_invoice_create()
        invoice = contract.first_payment_inv
        invoice.action_post()
        self.env['account.payment.register'].with_context(
            active_model='account.move', active_ids=invoice.ids,
        ).create({}).action_create_payments()
        self.send_queue()
        message = self.logged(contract, 'Payment Received')
        self.assertEqual(len(message), 1)
        self.assertEqual(message.author_id, self.company.partner_id)

    # -- pick-up and drop-off handlers -------------------------------------------

    def test_next_pickup_logged(self):
        contract = self.confirm(self.make())
        with freeze_time('2026-03-01 12:00:00'):
            self.cron_model().next_event()
        self.send_queue()
        message = self.logged(contract, 'Pickup tomorrow')
        self.assertEqual(len(message), 1)
        self.assertEqual(message.author_id, self.company.partner_id)  # not OdooBot
        self.assertIn(self.pickup_partner, message.partner_ids)

    def test_next_dropoff_logged(self):
        contract = self.confirm(self.make())
        contract.action_run()
        with freeze_time('2026-03-04 12:00:00'):
            self.cron_model().next_event()
        self.send_queue()
        message = self.logged(contract, 'Drop-off tomorrow')
        self.assertEqual(len(message), 1)
        self.assertIn(self.dropoff_partner, message.partner_ids)

    # -- calendar ---------------------------------------------------------------

    def calendar_notes(self, contract):
        contract.invalidate_recordset(['message_ids'])
        return contract.message_ids.filtered(lambda m: 'calendar' in (m.body or ''))

    def test_calendar_events_logged(self):
        """Creating the events logs who they are for."""
        self.set_param('fleet_rental_calendar_sync')
        contract = self.confirm(self.make())
        bodies = ' '.join(self.calendar_notes(contract).mapped('body'))
        self.assertIn('Pick up', bodies)
        self.assertIn('Drop off', bodies)
        for partner in (contract.sales_person, self.pickup_partner, self.dropoff_partner):
            self.assertIn(partner.name, bodies)

    def test_calendar_update_logged(self):
        """Moving the drop-off logs the updated event; an unchanged save logs nothing."""
        self.set_param('fleet_rental_calendar_sync')
        contract = self.confirm(self.make())
        before = len(self.calendar_notes(contract))
        contract.notes = contract.notes  # no change of the events
        self.assertEqual(len(self.calendar_notes(contract)), before)
        contract.handle_dropoff = self.user_manager.partner_id
        notes = self.calendar_notes(contract)
        self.assertEqual(len(notes), before + 1)
        self.assertIn(self.user_manager.partner_id.name, notes[0].body)
