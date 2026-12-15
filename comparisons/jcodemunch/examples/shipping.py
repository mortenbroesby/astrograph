"""Generate disposable test inputs. Invoke only with a new directory."""

import sys
from pathlib import Path


def create(root, variant):
    files = {
        "domestic.ts": "export function quote() { return 17; }",
        "international.ts": "export function quote() { return 41; }",
        "checkout.ts": "import { quote as price } from './domestic';\nexport function checkout() { return price(); }",
        ".gitignore": "ignore.ts",
        "ignore.ts": "export function skipped() { return 131; }",
        "sub/extra.ts": "export function extra() { return 73; }",
        "notes.zzz": "outsideLanguage",
        "generated.ts": "// generated\nexport function computed() { return 43; }",
    }
    if variant == "edges":
        files.update(
            {
                "direct.ts": "import { quote } from './domestic';\nexport function direct() { return quote(); }",
                "barrel.ts": "export { quote } from './domestic';",
                "reader.ts": "import { quote } from './barrel';\nexport function reader() { return quote(); }",
                "note.ts": '// quote()\nexport const message = "quote";',
            }
        )
    elif variant == "unicode":
        files["prices.ts"] = (
            "// café 🚚\r\n"
            "export function charge(n: number): number;\r\n"
            "export function charge(n: string): string;\r\n"
            "export function charge(n: number|string) { return n; }\r\n"
            'export function describePrice() { return "Øresund 🚲"; }\r'
        )
    elif variant == "bounds":
        files["long.ts"] = (
            "export function tall() {\n"
            + "".join(f"  // segment {i}\n" for i in range(600))
            + "  return 83;\n}"
        )
        files["sub/package.json"] = '{"name":"rate-library","private":true}'
    elif variant != "base":
        raise ValueError(variant)
    root.mkdir()
    for name, body in files.items():
        path = root / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes((body + "\n").encode("utf-8"))


if __name__ == "__main__":
    create(Path(sys.argv[1]), sys.argv[2])
