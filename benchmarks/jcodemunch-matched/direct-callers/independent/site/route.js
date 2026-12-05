function lookup(x) { return x; }
function direct(x) { return lookup(x); }
const forward = lookup;
function later(x) { return forward(x); }
function alternate(obj) { return obj.lookup(); }
