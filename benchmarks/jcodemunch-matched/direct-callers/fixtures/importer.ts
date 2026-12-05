import { encode as localEncode } from './target.ts';
export function imported(value: unknown) { return localEncode(value); }
export function shadowed(localEncode: (v: unknown) => string) { return localEncode(1); }
