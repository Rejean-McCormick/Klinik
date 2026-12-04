import { render_effect } from "./k-184da8878103ab72b479.mjs";
import { hydrating, set_hydrate_node } from "./k-017dac34ad713df689c0.mjs";
import { get_first_child } from "./k-09ae330904be60cd211b.mjs";

/**
 * @param {HTMLDivElement | SVGGElement} element
 * @param {() => Record<string, string>} get_styles
 * @returns {void}
 */
export function css_props(element, get_styles) {
	if (hydrating) {
		set_hydrate_node(get_first_child(element));
	}

	render_effect(() => {
		var styles = get_styles();

		for (var key in styles) {
			var value = styles[key];

			if (value == null || value === '') {
				element.style.removeProperty(key);
			} else {
				element.style.setProperty(key, value);
			}
		}
	});
}
