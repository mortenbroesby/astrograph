"""Check live source bytes and hash the ordered hits and reported coverage."""
import hashlib
import json


class GradeError(ValueError):
    """A public diagnostic without source text or local paths."""


def graded_hits(reply, root):
    try:
        result = reply["result"]
        if result.get("isError"):
            raise GradeError("server returned error")
        hits = json.loads(result["content"][0]["text"])
        if not isinstance(hits, list) or not hits:
            raise GradeError("empty or invalid hits")
        checkout = root.resolve()
        for hit in hits:
            path = (checkout / hit["path"]).resolve()
            if not path.is_relative_to(checkout):
                raise GradeError("citation outside source")
            source = path.read_bytes()
            start, stop = hit["start_byte"], hit["end_byte"]
            if not (type(start) is type(stop) is int and 0 <= start < stop <= len(source)
                    and source[start:stop] == hit["excerpt"].encode()
                    and hit["start_line"] == 1 + source[:start].count(b"\n")
                    and hit["end_line"] == 1 + source[:stop-1].count(b"\n")):
                raise GradeError("wrong citation")
        identity = dict(hits=hits, coverage=result["structuredContent"]["source_coverage"])
    except GradeError:
        raise
    except (TypeError, AttributeError, KeyError, IndexError, ValueError, OSError) as error:
        raise GradeError("malformed response or unavailable cited source") from error
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest(), hits
