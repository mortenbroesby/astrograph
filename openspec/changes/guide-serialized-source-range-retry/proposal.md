## Why

Source reads have separate limits for exact source bytes and the serialized response. Existing retry guidance covers EOF and the source excerpt cap. A read whose exact source fits that cap can still fail after encoding, with no guidance for the next request.

At a 4,000-byte response limit, the retargeted Restart component rejects lines 1–120 in both adapters. Exact lines 1–109 fit in MCP and 1–116 fit in CLI. A quoted UTF-8/CRLF fixture also produces different endpoints. A raw-source limit or a shared estimate therefore cannot determine both retries.

## What changes

Return the longest whole-line prefix that can be read under the same adapter's serialized response budget. Keep the requested start and preserve the rejected response's reason. The caller requests the suggested range explicitly. Omit coordinates when no complete first line fits.

## Impact

Keep successful source responses and existing bounded handler evidence. This change improves recovery when the response encoding is the limiting factor. Complete ordinary Restart citations remain an open acceptance criterion.
