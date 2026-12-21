# Changelog

All notable changes to this project are documented in this file.

The project follows Semantic Versioning for public release snapshots. Policy
helpers and manifest schemas remain experimental unless their documentation
states otherwise.

## [Unreleased]

- Added the offline `provider-probe-observation` release gate, including a
  structured CLI, example evidence, and schema integration. It validates
  reviewed HTTPS probe metadata without contacting providers.
- Added an opt-in GPU node probe with bounded `nvidia-smi` execution and
  metadata-only output; default CI remains offline.

## [0.4.2] - 2026-11-24

### Added

- An offline GPU node readiness gate that validates runtime evidence, immutable
  model and rollback images, rollback readiness, and evidence freshness in the
  unified release manifest.

### Changed

- GPU readiness now rejects a fleet whose valid node observations reference
  different model or rollback image digests, preventing mixed-image promotion.

## [0.4.1] - 2026-11-19

### Fixed

- Citation freshness validation now rejects malformed source review dates
  instead of silently ignoring them.
- Source freshness policy now rejects `datetime` values where a date-only
  review value is required, avoiding invalid freshness calculations.

### Compatibility

- The release-check manifest remains at schema version `1`; no CLI entry points
  or manifest fields changed. Invalid date evidence now fails explicitly or is
  reported as missing instead of being silently accepted.

## [0.4.0] - 2026-11-03

### Added

- A retrieval evaluation release gate with deterministic metric contracts and
  evaluation decision-record checks.
- LiteLLM fallback workload contracts for validating route behavior against
  representative workloads before release.
- A platform readiness collector that records service readiness evidence for
  operational review.
- An isolated Qdrant restore drill that validates backup recovery without
  modifying the active vector store.
- Retrieval source lifecycle gates for ownership coverage, change budgets,
  deprecation, and supersession.

### Changed

- Stack readiness checks now fail when required services are stopped or their
  health checks are missing or unhealthy.
- Qdrant health checks use commands supported by the configured image.

### Compatibility

- The release-check manifest remains at schema version `1`; new checks are
  additive and existing gate entry points remain available.

[0.4.0]: https://github.com/AliZahiri/ai-rag-platform-blueprint/compare/v0.3.0...v0.4.0
[0.4.1]: https://github.com/AliZahiri/ai-rag-platform-blueprint/compare/v0.4.0...v0.4.1
[0.4.2]: https://github.com/AliZahiri/ai-rag-platform-blueprint/compare/v0.4.1...v0.4.2

## [0.3.0] - 2026-10-06

### Added

- Offline evaluation-regression and response-safety CLIs with deterministic
  JSON reports and policy-versus-execution exit codes.
- Evaluation and response-safety evidence examples in the unified release
  manifest, so default CI now enforces both controls without provider calls.

### Compatibility

- The release-check manifest remains at schema version `1`; the allowlist adds
  two gate names without changing existing gate arguments or entry points.

## [0.2.0] - 2026-09-16

### Added

- A versioned, allowlisted offline RAG release-check manifest and aggregate
  runner with deterministic JSON output, bounded execution time, and distinct
  policy-rejection and execution-error exit codes.
- Release gates for LiteLLM route readiness, citation freshness, chat-history
  retention, vector backup coverage, and vector-index replica consistency.
- Offline controls for retrieval quality, citation traceability, evaluation
  integrity, privacy, response safety, token and cost budgets, provider
  reliability, index lifecycle, and restore evidence.
- Structured validation for corpus, embedding-model, index, evaluation, and
  provider evidence bindings.
- Tests for malformed UTF-8, unsafe Unicode arguments, invalid numeric values,
  timeout behavior, policy rejection, and partial gate failure.

### Changed

- GitHub Actions now uses the unified release manifest as the release-readiness
  check and declares read-only repository permissions explicitly.
- Daily portfolio automation now validates generated paths and isolates
  validation in a temporary worktree before proposing changes.
- GitHub Actions dependencies were upgraded to their Node 24-compatible major
  versions.

### Security

- Release checks execute only allowlisted Python entry points without a shell.
- Default validation remains offline and never requires provider credentials or
  paid API calls; provider liveness probing remains explicitly opt-in.
- Secret references, PII handling, data residency, fallback privacy, prompt
  injection evidence, and response redaction have dedicated policy controls.

### Compatibility

- The release-check manifest remains at schema version `1`.
- Existing documented CLI entry points and Docker Compose examples remain
  backward compatible with `v0.1.0`.
- No migration is required. Operators should review and version their release
  manifest before adopting the unified runner.

[0.3.0]: https://github.com/AliZahiri/ai-rag-platform-blueprint/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/AliZahiri/ai-rag-platform-blueprint/compare/v0.1.0...v0.2.0
