# Unified RAG Release Check

The unified release check runs the repository's core offline policy gates from
one versioned manifest and emits one JSON result for CI, release evidence, or
operator review. It does not contact model providers.

## Run the example

From the repository root:

```bash
python3 scripts/rag_release_check.py examples/release-checks.example.json
```

Paths passed in each check's `args` are resolved from the manifest directory.
The example covers route validation, LiteLLM workload and fallback contracts, citation freshness, evaluation dataset
provenance, evaluation regression, retrieval prompt-injection containment,
response-safety classification, retention, provider probe observation evidence,
vector backup verification, and multi-replica index consistency.

## Manifest contract

Version 1 is described by
[`schemas/rag-release-check-manifest.v1.schema.json`](../schemas/rag-release-check-manifest.v1.schema.json).
Every check requires a unique lowercase `id`, an allowlisted `gate`, and the
gate's normal arguments. Unknown fields, unknown gates, duplicate IDs, and
unsupported schema versions fail before any gate runs. Arguments may contain
normal Unicode text, but null bytes and Unicode surrogate code points are
rejected before process creation so malformed JSON strings cannot crash the
runner while it encodes the child-process command.

The runner executes gates directly with the current Python interpreter; it does
not invoke a shell or accept executable paths from the manifest. Each gate has a
30-second timeout by default. `--timeout-seconds` can raise that value for a
slower environment, but is bounded to a maximum of 300 seconds per gate.

## Result and exit codes

The aggregate JSON contains every gate's exit code and parsed report, a summary,
the configured `timeout_seconds`, and `manifest_sha256`. Each gate result also
contains its observed `duration_ms`, including timeout and execution-error
paths. The timing fields make slow or timeout-prone gates visible in archived
release evidence. The fingerprint is calculated from the validated,
canonical JSON manifest, so insignificant whitespace or object-key formatting
does not change it. Store it with the report to bind release evidence to the
exact policy that was evaluated. Status precedence is `error`, then `fail`,
then `pass`:

- `0`: every gate passed;
- `1`: at least one policy gate rejected the release and no execution error occurred;
- `2`: the manifest was invalid, a gate timed out or failed to execute, or a gate did not emit a JSON object.

Archive the JSON output as release evidence. Treat manifests as reviewed
configuration: a manifest can select arguments such as input files or an
explicit live-probe option supported by a gate. The provided example stays
fully offline and does not require provider credentials.

Evaluation, retrieval, and response-safety inputs are evidence snapshots, not
live model calls. The evaluation provenance gate requires each case to identify
its immutable source snapshot, expected answer, source IDs, and a recent
timezone-aware review. The evaluation regression gate compares bounded baseline
and candidate scores for groundedness, citation precision, and answer relevance.
The retrieval gate requires untrusted chunks with instruction signals to be
quarantined and excluded from context. The response-safety gate requires every
releasable response to have a unique ID, a `safe` classification, a matching
release decision, and sufficient confidence.
