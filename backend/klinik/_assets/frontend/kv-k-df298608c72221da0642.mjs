/** @import { Raf } from '#client' */
import { noop } from "./k-80fe9905289a1c92210f.mjs";

import { BROWSER } from "./k-f0a51d4956f4751ef041.mjs";

const now = BROWSER ? () => performance.now() : () => Date.now();

/** @type {Raf} */
export const raf = {
	// don't access requestAnimationFrame eagerly outside method
	// this allows basic testing of user code without JSDOM
	// bunder will eval and remove ternary when the user's app is built
	tick: /** @param {any} _ */ (_) => (BROWSER ? requestAnimationFrame : noop)(_),
	now: () => now(),
	tasks: new Set()
};
