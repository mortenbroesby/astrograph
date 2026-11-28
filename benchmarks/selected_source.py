"""Acceptance scenario for selected-source reads. Observations are Python values, independent of transport."""
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory


@dataclass(frozen=True)
class Selection:
    path: str
    start_byte: int
    end_byte: int
    handle: object


@dataclass(frozen=True)
class Read:
    status: str
    path: str | None = None
    start_byte: int | None = None
    end_byte: int | None = None
    excerpt: bytes | None = None


FIRST = "lib/first.ts"
SECOND = "src/second.ts"
FIRST_DECL = b"function price() { return 1; }"
SECOND_DECL = 'function price() {\r\n  return "🍐";\r\n}'.encode()
RENAMED_DECL = 'function total() {\r\n  return "🍎";\r\n}'.encode()


def _coordinates(observation, start, end):
    if (type(observation.start_byte) is not int or type(observation.end_byte) is not int
            or (observation.start_byte, observation.end_byte) != (start, end)):
        raise ValueError(f"wrong byte range for {observation.path}, expected [{start}, {end})")


def _lookup(adapter, name, expected):
    matches = list(adapter.lookup(name))
    if sorted(item.path for item in matches) != sorted(expected):
        raise ValueError(f"wrong exact lookup paths for {name}")
    for item in matches:
        _coordinates(item, *expected[item.path])
    return {item.path: item.handle for item in matches}


def _current(adapter, handle, path, start, end, source):
    read = adapter.read(handle)
    if read.status != "current" or read.path != path:
        raise ValueError(f"expected current read from {path}")
    _coordinates(read, start, end)
    if type(read.excerpt) is not bytes or read.excerpt != source:
        raise ValueError(f"wrong excerpt bytes for {path}")


def _stale(adapter, handle):
    read = adapter.read(handle)
    if read.status != "stale" or read.excerpt is not None:
        raise ValueError("expected stale read without excerpt")


def run_selected_source(open_adapter):
    """Run against a temporary checkout; raise ValueError on a contract mismatch.

    open_adapter(root: Path) returns a context manager for one adapter. lookup(name)
    returns Selection observations of the current files, refreshing an index before
    discovery if needed. read(handle) returns a Read and must validate the original
    selection even when no refresh or lookup has occurred since an edit. Normalize
    relative paths to POSIX spelling, offsets to half-open byte ranges and current
    excerpts to bytes. Preserve any excerpt supplied on a stale response.
    """
    with TemporaryDirectory(prefix="astrograph-selected-") as directory:
        root = Path(directory).resolve()
        first = root / FIRST
        second = root / SECOND
        first.parent.mkdir()
        second.parent.mkdir()
        first.write_bytes("// café\r\n".encode() + FIRST_DECL + b"\r\n")
        before = "// 🍐 A\r\nconst before = 1; ".encode()
        after = b" const after = 2;\r\n"
        second.write_bytes(before + SECOND_DECL + after)

        with open_adapter(root) as adapter:
            both = {FIRST: (10, 40), SECOND: (29, 68)}
            initial = _lookup(adapter, "price", both)
            _current(adapter, initial[FIRST], FIRST, 10, 40, FIRST_DECL)
            _current(adapter, initial[SECOND], SECOND, 29, 68, SECOND_DECL)

            edited_prefix = before.replace(b" A", b" B")
            second.write_bytes(edited_prefix + SECOND_DECL + after)
            _stale(adapter, initial[SECOND])
            refreshed = _lookup(adapter, "price", both)
            _current(adapter, refreshed[SECOND], SECOND, 29, 68, SECOND_DECL)

            second.write_bytes(edited_prefix + RENAMED_DECL + after)
            _stale(adapter, refreshed[SECOND])
            remaining = _lookup(adapter, "price", {FIRST: (10, 40)})
            _current(adapter, remaining[FIRST], FIRST, 10, 40, FIRST_DECL)
            renamed = _lookup(adapter, "total", {SECOND: (29, 68)})
            _current(adapter, renamed[SECOND], SECOND, 29, 68, RENAMED_DECL)
