import { async_mode_flag } from "./k-8ec48a0fe44ac6663d31.mjs";
import { hydrating } from "./k-017dac34ad713df689c0.mjs";
import * as w from "./k-f121caaa335e792938b7.mjs";
import * as e from "./k-2d018ac3e49392f6959f.mjs";
import { DEV } from "./k-f0a51d4956f4751ef041.mjs";

/**
 * @template T
 * @param {string} key
 * @param {() => T} fn
 * @returns {T}
 */
export function hydratable(key, fn) {
	if (!async_mode_flag) {
		e.experimental_async_required('hydratable');
	}

	if (hydrating) {
		const store = window.__svelte?.h;

		if (store?.has(key)) {
			return /** @type {T} */ (store.get(key));
		}

		if (DEV) {
			e.hydratable_missing_but_required(key);
		} else {
			w.hydratable_missing_but_expected(key);
		}
	}

	return fn();
}
