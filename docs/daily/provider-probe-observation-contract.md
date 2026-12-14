# Add provider probe observation contract

<!-- daily-pr-task: provider-probe-observation-contract -->

Provider liveness results should be bounded evidence rather than an unqualified boolean. This offline contract validates an HTTPS endpoint, an HTTP status, a finite latency, a unique provider, and a recent timezone-aware observation. It records metadata only and never stores response bodies or credentials.

## Portfolio Value

Turns provider liveness into reviewable, time-bounded evidence and reinforces the repository's opt-in, metadata-only probe model.

## Validation

Run python3 -m unittest discover -s tests and confirm recent HTTPS observations pass while stale, duplicate, malformed, and non-finite observations fail.
