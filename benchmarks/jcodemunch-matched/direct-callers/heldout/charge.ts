// Original measurement fixture, frozen before its first product replay.
// Café 🍐 deliberately changes character-to-byte coordinates.
export function charge(cents: number) { return cents + 3; }
const combine = charge;
const forward = combine;
export function invoice(cents: number) {
  return charge(cents) + forward(cents);
}
export function rebate(charge: (v: number) => number) { return charge(0); }
export function external(api: { charge: () => number }) { return api.charge(); }
