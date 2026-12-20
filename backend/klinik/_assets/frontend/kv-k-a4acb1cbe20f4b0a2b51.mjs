import * as e from "./k-2d018ac3e49392f6959f.mjs";
/**
 * @param {Node} anchor
 * @param {...(()=>any)[]} args
 */
export function validate_snippet_args(anchor, ...args) {
	if (typeof anchor !== 'object' || !(anchor instanceof Node)) {
		e.invalid_snippet_arguments();
	}

	for (let arg of args) {
		if (typeof arg !== 'function') {
			e.invalid_snippet_arguments();
		}
	}
}
