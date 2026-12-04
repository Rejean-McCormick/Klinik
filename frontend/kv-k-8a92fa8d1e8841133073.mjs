import { PUBLIC_VERSION } from "./k-7a4217db91653fa8936f.mjs";

if (typeof window !== 'undefined') {
	// @ts-expect-error
	((window.__svelte ??= {}).v ??= new Set()).add(PUBLIC_VERSION);
}
