import { STATE_SYMBOL } from "./k-5df2811034a4f76e8122.mjs";
import { sanitize_location } from "./k-9a4dda7de179501b0cc0.mjs";
import { untrack } from "./k-80c4b8acf812ebfef970.mjs";
import * as w from "./k-f121caaa335e792938b7.mjs";

/**
 *
 * @param {any} a
 * @param {any} b
 * @param {string} property
 * @param {string} location
 */
function compare(a, b, property, location) {
	if (a !== b && typeof b === 'object' && STATE_SYMBOL in b) {
		w.assignment_value_stale(property, /** @type {string} */ (sanitize_location(location)));
	}

	return a;
}

/**
 * @param {any} object
 * @param {string} property
 * @param {string} operator
 * @param {any} rhs
 * @param {string} location
 */
export function assign(object, property, operator, rhs, location) {
	return compare(
		operator === '='
			? (object[property] = rhs)
			: operator === '&&='
				? (object[property] &&= rhs())
				: operator === '||='
					? (object[property] ||= rhs())
					: operator === '??='
						? (object[property] ??= rhs())
						: null,
		untrack(() => object[property]),
		property,
		location
	);
}

/**
 * @param {any} object
 * @param {string} property
 * @param {string} operator
 * @param {any} rhs
 * @param {string} location
 */
export async function assign_async(object, property, operator, rhs, location) {
	return compare(
		operator === '='
			? (object[property] = await rhs)
			: operator === '&&='
				? (object[property] &&= await rhs())
				: operator === '||='
					? (object[property] ||= await rhs())
					: operator === '??='
						? (object[property] ??= await rhs())
						: null,
		untrack(() => object[property]),
		property,
		location
	);
}
