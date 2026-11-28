# Runner overlap test depended on laptop load

Foundation a500533, #168. A local runner test expected two processes to overlap within a four-second window. The first finished before the second acquired the lock. The same revision passed its hosted CI. The failing assertion measured scheduling in addition to exclusion.

Use a release latch to hold the first operation while checking rejection of the second. Test deadline expiry separately. Re-run the same runner suite locally and on hosted CI. Track future recurrence across runs before drawing throughput conclusions.
