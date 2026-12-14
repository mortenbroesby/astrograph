## 1. Queue cleanup

- [x] 1.1 Preserve all records, order, live claims, open proof and frozen inputs during the split.
- [x] 1.2 Verify selection, named diagnosis, duplicate rejection and receipt-based dependency outcomes.
- [x] 1.3 Document retirement, check historical readers and verify the merged queue against its original records.

## Merged verification

[PR #749](https://github.com/mortenbroesby/astrograph/pull/749) merged as `f77040a4`. Its tree matched the verified candidate. The original 204 contracts partitioned into 187 archived and 17 retained records in order. All six frozen reader inputs matched. The installed controller reported the migration as integrated, the retired citation task as archived and both pending #747 replay bindings intact. The closeout moves only the verified migration contract from that queue to the end of the archive.
