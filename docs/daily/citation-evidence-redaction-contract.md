# Add citation evidence redaction contract

<!-- daily-pr-task: citation-evidence-redaction-contract -->

Citation evidence should prove source traceability without copying sensitive source content into logs or release artifacts. This offline contract validates unique citation and source identifiers and rejects snippet, prompt, or response-body fields. It checks metadata only and does not inspect a corpus.

## Portfolio Value

Protects citation traceability from becoming an accidental source-content exfiltration path in logs and evaluation artifacts.

## Validation

Run python3 -m unittest discover -s tests and confirm metadata-only citations pass while duplicate, missing, or content-bearing records fail.
