import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { Component } from "@odoo/owl";

/**
 * Fuel level (0-100 %) as a thumb-sized slider, for the pickup and drop-off
 * screens used on a phone. Moves in steps of 5; the readout shows the stored
 * value, so an old 73 reads 73 % until the slider is moved.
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

    onInput(ev) {
        this.props.record.update({ [this.props.name]: Number(ev.target.value) });
    }
}

export const fuelSliderField = {
    component: FuelSliderField,
    supportedTypes: ["float", "integer"],
};

registry.category("fields").add("fleet_rental_fuel_slider", fuelSliderField);
