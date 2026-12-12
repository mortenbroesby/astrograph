## Context

The live package resolver validates the installed workspace link, package scope and membership, and one literal export mapping. The call-chain comparator reads committed source from one pinned revision and rechecks live inputs before publishing. The manifest-only fixture shows why comparing caller bytes alone misses a real redirect.

## Goals / Non-Goals

Compare a single named call through a supported local workspace subpath when its package directory can be established on both sides. Keep the existing public arguments. Conditional and wildcard exports, external installed packages, changed installation topology, and transitive cross-file comparison remain outside this slice.

## Decisions

- Reuse the current binding checks and literal workspace export validation. Check the actual live installed link and same-checkout target. Establish historical package scope, identity and membership from the pinned committed sources. Use the validated current checkout placement as a bounded anchor only where committed evidence identifies the same workspace package. Report partial coverage when that relationship is ambiguous or cannot be established.
- Read historical caller, target and export evidence at one revision. Apply historical source eligibility in that revision. Recheck live caller, target, manifests, eligibility and installed link before emitting a verified redirect. Historical evidence describes the committed workspace mapping. A Git commit does not record the prior state of ignored installation symlinks.
- Reuse existing response bounds and exact coordinates. A change to an unrelated export or destination body without a binding change does not constitute a redirect.

## TypeScript package export mode

Read the applicable configuration from each retained snapshot. Report partial coverage when TypeScript disables export-map resolution, since the current workspace installation does not establish a compiler binding through that export. The verified direct relative comparison retains its existing configuration scope. [Compiler trace baseline](exports-disabled-baseline.json)

## Delivery verification

Pre-merge acceptance qualifies the exact candidate and its locked installation.
The read-only verifier can independently run the retained compiler and adapter
fixtures before authorizing integration. After integration, the delivery owner
must replay the locked installation from the actual merged revision. The
OpenSpec archive requires that measured post-merge evidence and the updated
parity inventory.

## Risks / Trade-offs

The package map is an extra source file that can change without altering either the caller or the declaration. Bound the observed files and make uncertainty explicit. The focused jCodeMunch 1.108.501 comparison identified the modified `exports` declaration in the same manifest edit. The Node fixture and the stale-target regression are the independent destination oracle.
