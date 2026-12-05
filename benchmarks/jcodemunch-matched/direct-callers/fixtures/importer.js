import { pack as localPack } from './target.js';
export function jsImported(value) { return localPack(value); }
export function jsShadowed(localPack) { return localPack(1); }
