# Pickup and drop-off screens for phones — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Pickup and Drop-off forms usable on a phone: readable booking card, thumb-friendly km and fuel, an always-visible Complete button.

**Architecture:** Rework the two existing form views (`views/car_rental_contract_pickup_views.xml`), add one OWL field widget for fuel, scope all styling to a form class. The model only gains four non-stored related phone fields for tap-to-call.

**Tech Stack:** Odoo 18 (Python, QWeb view XML, OWL 2), plain CSS. Tests: Odoo Python tests via `make test`.

**Spec:** `docs/superpowers/specs/2026-12-10-mobile-handover-design.md`

## Global Constraints

- No change to stored data, states, rights, or `action_complete_pickup` / `action_complete_dropoff` checks.
- The back-office contract form is untouched.
- All styling scoped under the form class `o_fleet_rental_handover`.
- Fuel slider: 0–100, step 5, on the existing float fields `fuel_tunk_pickup` / `fuel_tunk_dropoff`.
- Must work at 360 px wide with no horizontal scroll.
- New/changed UI strings translated in `i18n/pt.po`.
- **Deviation from spec:** the spec asks for a Hoot JS test of the slider; the `odoo:18` image has no headless browser, so `make test` cannot run JS tests. The slider is checked by hand in Task 4 instead.

## Review Focus

1. A contract whose fuel is not a multiple of 5 (e.g. 73): the readout must show 73 until the user moves the thumb — Task 2 renders the record value, not the input's snapped value; checked by hand in Task 4.
2. A customer or driver without phone/mobile: no empty call link — `invisible` on each phone field; asserted in Task 3's arch test.
3. Read-only state (contract no longer reserved/running): slider not movable, Complete button hidden — Task 2 `disabled` when `props.readonly`; Task 3 asserts the button's `invisible`.
4. Pickup user (limited group) saving km and fuel through the reworked form — Task 3 Form test as `user_limited`.
5. Desktop: the sticky button must not cover the last field — Task 3 CSS adds bottom padding to the sheet; checked by hand in Task 4.

---

### Task 1: Phone numbers for tap-to-call

**Files:**
- Modify: `models/car_rental_contract.py` (fields section, near `customer_id` / `driver_id`)
- Test: `tests/test_views.py`

**Interfaces:**
- Produces: `car.rental.contract` fields `customer_phone`, `customer_mobile`, `driver_phone`, `driver_mobile` — `Char`, `related='customer_id.phone'` etc., `readonly=True`, not stored, labels "Customer phone", "Customer mobile", "Driver phone", "Driver mobile".

- [ ] **Step 1: Write the failing test** in `TestViews`:

```python
def test_contact_phones(self):
    self.customer.mobile = '+351 912 000 000'
    contract = self.contract.with_user(self.user_limited)
    self.assertEqual((contract.customer_phone, contract.customer_mobile),
                     ('+351 111 111 111', '+351 912 000 000'))
    self.assertFalse(contract.driver_phone)
```

- [ ] **Step 2:** `make test TAGS=/fleet_rental:TestViews` — expected: `test_contact_phones` errors (no field).
- [ ] **Step 3:** Add the four related fields.
- [ ] **Step 4:** Same command — expected: pass.
- [ ] **Step 5:** Commit `Pickup/drop-off: contact phone fields for tap-to-call`.

### Task 2: Fuel slider widget

**Files:**
- Create: `static/src/js/fuel_slider.js`, `static/src/xml/fuel_slider.xml`, `static/src/css/handover.css`
- Modify: `__manifest__.py` (`web.assets_backend`: add the three files)

**Interfaces:**
- Produces: field widget registered as `fleet_rental_fuel_slider` (registry `fields`), `supportedTypes: ["float", "integer"]`, component `FuelSliderField` with `standardFieldProps`.

- [ ] **Step 1: Implement `FuelSliderField`**: template `fleet_rental.FuelSliderField` renders
  - a big readout `Math.round(value) + " %"` from `props.record.data[props.name]`;
  - `<input type="range" min="0" max="100" step="5" class="form-range o_fuel_slider">`, `disabled` when `props.readonly`, `t-on-input` → `props.record.update({ [props.name]: Number(ev.target.value) })`;
  - a marks row: `E`, `½`, `F` (left, centre, right).
- [ ] **Step 2: CSS** in `handover.css`, under `.o_fleet_rental_handover`: slider full width, thumb ≥ 32 px (both `::-webkit-slider-thumb` and `::-moz-range-thumb`), readout ~2rem bold.
- [ ] **Step 3:** `make update` then restart (`make down && make up`); open a Pickup in the browser with the widget temporarily on the field (done for real in Task 3) — or go straight to Task 3 and check there. No automated test (see Global Constraints).
- [ ] **Step 4:** Commit `Fuel slider widget for the pickup and drop-off screens`.

### Task 3: Rework the Pickup and Drop-off forms

**Files:**
- Modify: `views/car_rental_contract_pickup_views.xml` (`car_rental_contract_pickup_form`, `car_rental_contract_dropoff_form`)
- Modify: `static/src/css/handover.css`, `static/src/xml/attachment_preview.xml` (button text "Add photo", larger delete target class)
- Test: `tests/test_views.py`

**Interfaces:**
- Consumes: Task 1's phone fields; Task 2's `fleet_rental_fuel_slider`.

Layout, both forms (form `class="o_fleet_rental_handover"`):
- Header keeps only the `state` statusbar.
- Title: vehicle (h1) + contract number.
- Booking card (`div.o_handover_card`): date + location (pickup: `rent_start_date`, `pickup_location`; drop-off: `rent_end_date`, `dropoff_location`) in large type; customer, driver, extra driver (if any) each followed by their `*_phone` / `*_mobile` with `widget="phone"` and `invisible="not <field>"`; `list_line_tools`; pickup: `car_deposit`; drop-off: pickup km + pickup fuel read-only (`fleet_rental_fuel_slider`, readonly).
- Km: `meters_*_value` with `options="{'type': 'number', 'digits': [7, 0]}"`, class `o_handover_km` (large input).
- Fuel: `fuel_tunk_*` with `widget="fleet_rental_fuel_slider"`.
- Photos, signature, notes as today.
- Last in the sheet: `div.o_handover_complete` holding `<button name="action_complete_pickup|dropoff" type="object" class="btn btn-primary btn-lg w-100" invisible="state != 'reserved'|'running'"/>`; CSS makes it `position: sticky; bottom: 0` with a background, and the sheet gets bottom padding.

- [ ] **Step 1: Write the failing tests** in `TestViews`:

```python
def form_arch(self, xmlid):
    view = self.env.ref(xmlid)
    arch = self.env['car.rental.contract'].with_user(self.user_limited).get_views(
        [(view.id, 'form')])['views']['form']['arch']
    return etree.fromstring(arch)

def test_handover_forms_for_phone(self):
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
            self.assertIn("'type': 'number'", arch.xpath(f"//field[@name='{km}']")[0].get('options'))
            for phone in ('customer_phone', 'customer_mobile', 'driver_phone', 'driver_mobile'):
                [node] = arch.xpath(f"//field[@name='{phone}']")
                self.assertEqual(node.get('widget'), 'phone')
                self.assertIn(phone, node.get('invisible'))

def test_pickup_form_records_fuel(self):
    with Form(self.contract.with_user(self.user_limited),
              view='fleet_rental.car_rental_contract_pickup_form') as form:
        form.fuel_tunk_pickup = 75
    self.assertEqual(self.contract.fuel_tunk_pickup, 75)
```

(`from lxml import etree` at the top of the file.)

- [ ] **Step 2:** `make test TAGS=/fleet_rental:TestViews` — expected: `test_handover_forms_for_phone` fails (no class / button in header).
- [ ] **Step 3:** Rework both forms and CSS as laid out above; attachment template: button text `Add photo`, delete target ≥ 32 px.
- [ ] **Step 4:** Same command — expected: pass. Then `make test-check` — expected: 0 failed.
- [ ] **Step 5:** Commit `Pickup and drop-off forms for phones`.

### Task 4: Translations and phone check

**Files:**
- Modify: `i18n/pt.po`

- [ ] **Step 1:** Add `pt` entries for every new string: field labels from Task 1, "Add photo", "E"/"F" marks if marked translatable, any new group/section titles from Task 3. Fuel marks in pt: `V` (vazio) / `½` / `C` (cheio).
- [ ] **Step 2:** `make update`, restart, then in a browser at 360 × 740 open a Pickup and a Drop-off as a Pickup/Dropoff user and check: no horizontal scroll; Complete button visible without scrolling and completes; km opens the numeric keypad (on a real phone or device emulation); slider moves in 5 % steps and the readout follows; a fuel of 73 reads 73 %; customer without phone shows no call link; on desktop the button does not cover the notes.
- [ ] **Step 3:** `make test-check` — expected: 0 failed.
- [ ] **Step 4:** Commit `Pickup and drop-off for phones: translations`.
