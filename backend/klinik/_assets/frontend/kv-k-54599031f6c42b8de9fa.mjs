/** @import { TemplateNode } from '#client' */
import { is_runes } from "./k-ddbfa1e5916cb9ed0c84.mjs";
import { block } from "./k-184da8878103ab72b479.mjs";
import { hydrate_next, hydrating } from "./k-017dac34ad713df689c0.mjs";
import { BranchManager } from "./k-4a6ed7a6ed6f048d3018.mjs";

const NAN = Symbol('NaN');

/**
 * @template V
 * @param {TemplateNode} node
 * @param {() => V} get_key
 * @param {(anchor: Node) => TemplateNode | void} render_fn
 * @returns {void}
 */
export function key(node, get_key, render_fn) {
	if (hydrating) {
		hydrate_next();
	}

	var branches = new BranchManager(node);

	var legacy = !is_runes();

	block(() => {
		var key = get_key();

		// NaN !== NaN, hence we do this workaround to not trigger remounts unnecessarily
		if (key !== key) {
			key = /** @type {any} */ (NAN);
		}

		// key blocks in Svelte <5 had stupid semantics
		if (legacy && key !== null && typeof key === 'object') {
			key = /** @type {V} */ ({});
		}

		branches.ensure(key, render_fn);
	});
}
