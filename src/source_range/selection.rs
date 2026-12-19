pub(crate) fn select(
    source: &str,
    first: usize,
    last: usize,
    limit: usize,
) -> Result<(usize, usize), (&'static str, Option<usize>)> {
    if first == 0 || last < first {
        return Err(("expected a positive, ordered line range", None));
    }
    let mut lines = source.split_inclusive('\n');
    let start: usize = lines.by_ref().take(first - 1).map(str::len).sum();
    let mut end = start;
    for next_line in first..=last {
        let retry = || (next_line > first).then_some(next_line - 1);
        let Some(line) = lines.next() else {
            return Err(("line range exceeds source", retry()));
        };
        end += line.len();
        if end - start > limit {
            return Err(("range exceeds source excerpt limit", retry()));
        }
    }
    Ok((start, end))
}
