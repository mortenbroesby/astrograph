// Original JavaScript measurement fixture: café 🍐.
export function lookup(key) { return key; }
const dispatch = lookup;
export function direct(key) { return lookup(key); }
export function later(key) { return dispatch(key); }
export function alternate(object) { return object.lookup(); }
export function shadow(lookup) { return lookup(1); }
