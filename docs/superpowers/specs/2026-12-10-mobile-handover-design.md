# Pickup and drop-off screens for phones — design

Date: 2026-12-10 · Follows `2026-11-27-odoo18-ux-design.md`

## Intent

Staff do pickups and drop-offs on a phone, standing at the car. Today the two
screens are the desktop form squeezed into one column: the booking details are
hard to read, the km and fuel fields are hard to tap, and **Complete pickup /
drop-off** is folded by Odoo into the header's dropdown on small screens, so
staff can't find it. The fuel field is in practice unused (125 of 126
contracts in the production copy have fuel 0).

## Goals

1. The booking is readable at a glance on a phone.
2. Km and fuel are quick to enter with a thumb.
3. Completing is one obvious, large tap.
4. The same improvements on the Pickup and the Drop-off screens.

## Non-goals

- No step-by-step assistant, no page outside the Odoo form (approaches 2 and 3).
- No change to the data (fields, units, states), the rights or the server checks
  of `action_complete_pickup` / `action_complete_dropoff`.
- The back-office contract form is untouched.

## Anti-goals

- A screen that needs horizontal scrolling or zoom on a phone.
- Making the desktop use of these screens worse.

## Approaches

1. **Rework the existing Odoo forms for phones** — larger, readable layout, a
   fuel slider widget, a big Complete button. **Picked**: least code, fixes
   everything named, keeps Odoo's menus, rights and checks.
2. Custom full-screen OWL page — total control, several times the code and
   upkeep, rewritten on Odoo upgrades. Rejected.
3. Separate web page outside the back office — own login and checks,
   duplicates the server rules. Rejected.

## Design

### Both screens (`views/car_rental_contract_pickup_views.xml`)

- **Booking card** on top, large type:
  - vehicle and plate as title, contract number under it;
  - when and where (pickup: start date + pickup location; drop-off: end date +
    drop-off location) prominent;
  - customer and driver (and extra driver if any) with their phone/mobile as
    tap-to-call links;
  - accessories; on pickup the deposit; on drop-off the km and fuel recorded
    at pickup, for reference.
- **Km**: large input that opens the numeric keypad.
- **Fuel** (decided: slider): a new field widget `fleet_rental_fuel_slider` on
  the existing float (0–100 %): a full-width range slider with a large thumb,
  a big live value (e.g. "75 %") and E / ½ / F marks under it. *My call:* steps
  of 5 %, so a thumb lands on round values. Read-only it shows the same gauge,
  not movable.
- **Photos**: a large full-width "Add photo" button (on a phone it offers the
  camera) and larger delete targets on the thumbnails. *My call:* not raised as
  a pain point, but same screen, same problem.
- **Complete pickup / drop-off**: a full-width large button at the bottom of
  the form, kept in view (sticky at the bottom of the screen on phones), shown
  only in the right state as today. It replaces the header button, so it no
  longer gets folded away. The status bar stays in the header.
- Styling scoped to these two forms (a CSS class on the form), so no other
  screen changes.

### Left to the builder

- Exact sizes, spacing and colours, within Odoo 18's look.
- How the read-only booking is laid out (fields vs a small card template), as
  long as it reads well at 360 px wide.

## Testing

- Python: both forms load for a pickup user and contain the Complete button
  and the fuel widget; existing handover tests stay green.
- JS (Hoot): the slider writes the chosen value, steps by 5, is not movable
  read-only.
- By hand on a phone-sized browser (360 px): no horizontal scroll, button
  always visible, km opens the keypad.
- `i18n/pt.po` updated for new strings.
