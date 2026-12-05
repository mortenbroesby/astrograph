// Original Astrograph fixture: UTF-8 café 🍐 precedes the call sites.
export function encode(value: unknown) { return String(value); }
const render = encode;
export function direct(value: unknown) { return encode(value); }
export function aliased(value: unknown) { return render(value); }
export function shadow(encode: (v: unknown) => string) { return encode(1); }
export function property(value: unknown) { return JSON.stringify(value); }
let mutable = encode;
export function uncertain(value: unknown) { return mutable(value); }
