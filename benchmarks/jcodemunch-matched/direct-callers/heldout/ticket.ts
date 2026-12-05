import { charge as subtotal } from './charge';
export function receipt() { return subtotal(7); }
export function unrelated(subtotal: () => number) { return subtotal(); }
