import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { Component } from "@odoo/owl";

const { DateTime } = luxon;
const INPUT_FORMAT = "yyyy-LL-dd'T'HH:mm";

/**
 * Pickup / drop-off time on a phone: the browser's own date-time picker
 * (large, native on phones) and a Now button for the usual case.
 * Values are luxon DateTimes in the user's time zone, like Odoo's own field.
 */
export class HandoverDatetimeField extends Component {
    static template = "fleet_rental.HandoverDatetimeField";
    static props = { ...standardFieldProps };

    get ariaLabel() {
        return this.props.record.fields[this.props.name].string;
    }

    get inputValue() {
        const value = this.props.record.data[this.props.name];
        return value ? value.toFormat(INPUT_FORMAT) : "";
    }

    onChange(ev) {
        const value = DateTime.fromFormat(ev.target.value, INPUT_FORMAT);
        if (value.isValid) {
            this.props.record.update({ [this.props.name]: value });
        }
    }

    setNow() {
        this.props.record.update({ [this.props.name]: DateTime.now().startOf("minute") });
    }
}

export const handoverDatetimeField = {
    component: HandoverDatetimeField,
    supportedTypes: ["datetime"],
};

registry.category("fields").add("fleet_rental_handover_datetime", handoverDatetimeField);
