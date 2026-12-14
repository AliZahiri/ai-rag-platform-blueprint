from __future__ import annotations


def citation_evidence_redaction_violations(records: object) -> tuple[str, ...]:
    if not isinstance(records, list) or not records:
        return ('citation_records_must_be_a_non_empty_list',)
    violations: list[str] = []
    seen: set[str] = set()
    forbidden = {'snippet', 'prompt', 'response_body'}
    for position, record in enumerate(records):
        prefix = f'record_{position}'
        if not isinstance(record, dict):
            violations.append(f'{prefix}:record_must_be_an_object')
            continue
        citation_id, source_id = record.get('citation_id'), record.get('source_id')
        if not isinstance(citation_id, str) or not citation_id.strip():
            violations.append(f'{prefix}:citation_id_is_required')
        elif citation_id in seen:
            violations.append(f'{prefix}:citation_id_must_be_unique')
        else:
            seen.add(citation_id)
        if not isinstance(source_id, str) or not source_id.strip():
            violations.append(f'{prefix}:source_id_is_required')
        leaked = sorted(forbidden.intersection(record))
        if leaked:
            violations.append(f'{prefix}:evidence_contains_forbidden_content_fields')
    return tuple(violations)
