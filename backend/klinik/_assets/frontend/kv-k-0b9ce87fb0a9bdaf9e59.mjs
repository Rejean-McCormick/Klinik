import * as e from "./k-2d018ac3e49392f6959f.mjs";
import { component_context } from "./k-ddbfa1e5916cb9ed0c84.mjs";
import { FILENAME } from "./k-14ea1b548182f6b76542.mjs";

/** @param {Function & { [FILENAME]: string }} target */
export function check_target(target) {
	if (target) {
		e.component_api_invalid_new(target[FILENAME] ?? 'a component', target.name);
	}
}

export function legacy_api() {
	const component = component_context?.function;

	/** @param {string} method */
	function error(method) {
		e.component_api_changed(method, component[FILENAME]);
	}

	return {
		$destroy: () => error('$destroy()'),
		$on: () => error('$on(...)'),
		$set: () => error('$set(...)')
	};
}
