from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
from urllib.parse import urlparse


def _time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None


def provider_probe_observation_violations(observations: object, *, now: datetime, maximum_age_seconds: int = 300) -> tuple[str, ...]:
    if now.tzinfo is None or now.utcoffset() is None or not isinstance(maximum_age_seconds, int) or isinstance(maximum_age_seconds, bool) or maximum_age_seconds < 1:
        raise ValueError('invalid observation policy')
    if not isinstance(observations, list) or not observations:
        return ('observations_must_be_a_non_empty_list',)
    violations: list[str] = []
    seen: set[str] = set()
    for position, observation in enumerate(observations):
        prefix = f'observation_{position}'
        if not isinstance(observation, dict):
            violations.append(f'{prefix}:observation_must_be_an_object')
            continue
        provider = observation.get('provider')
        if not isinstance(provider, str) or not provider.strip():
            violations.append(f'{prefix}:provider_is_required')
        elif provider in seen:
            violations.append(f'{prefix}:provider_must_be_unique')
        else:
            seen.add(provider)
        endpoint = observation.get('endpoint')
        parsed_endpoint = urlparse(endpoint) if isinstance(endpoint, str) else None
        if parsed_endpoint is None or parsed_endpoint.scheme != 'https' or not parsed_endpoint.netloc:
            violations.append(f'{prefix}:endpoint_must_be_https')
        elif parsed_endpoint.username or parsed_endpoint.password or parsed_endpoint.query or parsed_endpoint.fragment:
            violations.append(f'{prefix}:endpoint_must_not_contain_credentials_or_parameters')
        status = observation.get('status_code')
        if not isinstance(status, int) or isinstance(status, bool) or not 200 <= status < 600:
            violations.append(f'{prefix}:status_code_is_invalid')
        latency = observation.get('latency_ms')
        if not isinstance(latency, (int, float)) or isinstance(latency, bool) or not math.isfinite(latency) or latency < 0:
            violations.append(f'{prefix}:latency_must_be_finite_and_non_negative')
        observed_at = _time(observation.get('observed_at'))
        if observed_at is None or not 0 <= (now - observed_at).total_seconds() <= maximum_age_seconds:
            violations.append(f'{prefix}:observation_is_invalid_stale_or_future_dated')
    return tuple(violations)


def _load_observations(path: Path) -> list[object]:
    payload = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(payload, dict) or not isinstance(payload.get('observations'), list):
        raise ValueError('evidence.observations must be a JSON array')
    return payload['observations']


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Validate offline provider liveness observation evidence.'
    )
    parser.add_argument('evidence', type=Path, help='JSON provider observation evidence file')
    parser.add_argument(
        '--now',
        help='ISO-8601 policy evaluation time; defaults to the current UTC time',
    )
    parser.add_argument('--maximum-age-seconds', type=int, default=300)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        observations = _load_observations(args.evidence)
        now = datetime.now(timezone.utc) if args.now is None else _time(args.now)
        if now is None:
            raise ValueError('now must be a timezone-aware ISO-8601 timestamp')
        violations = provider_probe_observation_violations(
            observations,
            now=now,
            maximum_age_seconds=args.maximum_age_seconds,
        )
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(json.dumps({'error': str(error), 'status': 'error'}, sort_keys=True), file=sys.stderr)
        return 2

    report = {
        'maximum_age_seconds': args.maximum_age_seconds,
        'observation_count': len(observations),
        'status': 'pass' if not violations else 'fail',
        'violations': list(violations),
    }
    print(json.dumps(report, sort_keys=True))
    return 0 if not violations else 1


if __name__ == '__main__':
    raise SystemExit(main())
