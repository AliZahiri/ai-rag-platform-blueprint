from __future__ import annotations

from datetime import datetime
import math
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
