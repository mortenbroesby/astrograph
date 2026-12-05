export function tally(cents: number) { return cents + 3; }
const combine = tally;
export function checkout(cents: number) { return combine(cents); }
export function cancel(tally: (x: number) => number) { return tally(0); }
export function fallback(api: {tally: () => number}) { return api.tally(); }
