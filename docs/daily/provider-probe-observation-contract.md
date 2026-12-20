# Add provider probe observation contract

<!-- daily-pr-task: provider-probe-observation-contract -->

Provider liveness results should be bounded evidence rather than an unqualified boolean. This offline contract validates an HTTPS endpoint, an HTTP status, a finite latency, a unique provider, and a recent timezone-aware observation. It records metadata only and never stores response bodies or credentials.

## Portfolio Value

Turns provider liveness into reviewable, time-bounded evidence and reinforces the repository's opt-in, metadata-only probe model.

## Validation

Run `python3 scripts/provider_probe_observation.py examples/provider-probe-observation.example.json --now 2026-09-05T12:00:00Z` or `python3 scripts/rag_release_check.py examples/release-checks.example.json`. Confirm recent HTTPS observations pass while stale, duplicate, malformed, credential-bearing, and non-finite observations fail. The gate is offline and records metadata only; it never performs the probe itself.
