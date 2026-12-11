import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { Component } from "@odoo/owl";

/**
 * Fuel level (0-100 %) as a thumb-sized slider, for the pickup and drop-off
 * screens used on a phone. Dragging stores steps of 5; the input itself has
 * no step, so an old 73 shows the thumb at 73, matching the readout.
 */
export class FuelSliderField extends Component {
    static template = "fleet_rental.FuelSliderField";
    static props = { ...standardFieldProps };

    get value() {
        return this.props.record.data[this.props.name] || 0;
    }

    get label() {
        return `${Math.round(this.value)} %`;
    }

    get ariaLabel() {
        return this.props.record.fields[this.props.name].string;
    }

    onInput(ev) {
        const value = Math.round(Number(ev.target.value) / 5) * 5;
        this.props.record.update({ [this.props.name]: value });
    }
}

export const fuelSliderField = {
    component: FuelSliderField,
    supportedTypes: ["float", "integer"],
};

registry.category("fields").add("fleet_rental_fuel_slider", fuelSliderField);
