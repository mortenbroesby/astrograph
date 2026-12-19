#![no_main]
use libfuzzer_sys::fuzz_target;
#[path = "../../src/source_range/selection.rs"]
mod selection;

fuzz_target!(|data: &[u8]| {
    if data.len() < 2 || data.len() > 8200 {
        return;
    }
    let Ok(source) = std::str::from_utf8(&data[2..]) else {
        return;
    };
    let first = data[0] as usize;
    let last = data[1] as usize;
    let mut starts = vec![0];
    for (i, b) in source.bytes().enumerate() {
        if b == b'\n' && i + 1 < source.len() {
            starts.push(i + 1);
        }
    }
    if source.is_empty() {
        starts.clear();
    }
    let expected = if first == 0 || last < first {
        Err(("expected a positive, ordered line range", None))
    } else {
        let mut end = if first <= starts.len() {
            starts[first - 1]
        } else {
            source.len()
        };
        let start = end;
        let mut error = None;
        for n in first..=last {
            let retry = (n > first).then_some(n - 1);
            if n > starts.len() {
                error = Some(("line range exceeds source", retry));
                break;
            }
            let next = starts.get(n).copied().unwrap_or(source.len());
            if next - start > 4096 {
                error = Some(("range exceeds source excerpt limit", retry));
                break;
            }
            end = next;
        }
        match error {
            Some(e) => Err(e),
            None => Ok((start, end)),
        }
    };
    let actual = selection::select(source, first, last, 4096);
    assert_eq!(actual, expected, "byte coordinate mismatch");
    if let Ok((start, end)) = actual {
        let excerpt: String = source
            .split_inclusive('\n')
            .skip(first - 1)
            .take(last - first + 1)
            .collect();
        assert_eq!(&source[start..end], excerpt);
    }
});
