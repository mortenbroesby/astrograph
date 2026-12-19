## Context

The binary owns private helpers. The harness needs the exact parser and line selection decisions without opening a user checkout.

## Goals / Non-Goals

Exercise configuration rejection and byte accuracy under bounded input mutation. Exclude new syntax, filesystem traversal, release packaging and long running services.

## Decisions

Share private source modules by path. Keep file access and relationship enrichment in existing callers. Use a separate Cargo workspace with its own lock so the stable graph stays unchanged. Existing example tests cover known cases. Coverage-guided mutation explores combinations while preserving a concrete replay input.

## Risks / Trade-offs

Nightly and C++ compilation cost time. Pin tools and isolate the job. A clean smoke run covers only a small sample. Check sensitivity with an intentionally shifted endpoint in a disposable copy. Remove the job and harness independently of public behavior if the cost proves excessive.
