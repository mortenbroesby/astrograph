// Original Astrograph fixture: café 🍐.
export function pack(value) { return String(value); }
const render = pack;
export function jsDirect(value) { return pack(value); }
export function jsAlias(value) { return render(value); }
export function jsShadow(pack) { return pack(1); }
export function jsProperty(object) { return object.pack(1); }
