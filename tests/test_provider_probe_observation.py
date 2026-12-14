import unittest
from datetime import datetime, timezone

from scripts.provider_probe_observation import provider_probe_observation_violations

NOW = datetime(2026, 10, 19, 12, tzinfo=timezone.utc)


class ProviderProbeObservationTests(unittest.TestCase):
    def test_recent_https_observation_passes(self):
        observation = {'provider': 'primary', 'endpoint': 'https://provider.example/health', 'status_code': 200, 'latency_ms': 42.5, 'observed_at': '2026-10-19T11:59:00Z'}
        self.assertEqual((), provider_probe_observation_violations([observation], now=NOW))

    def test_unsafe_stale_and_duplicate_observations_fail(self):
        observation = {'provider': 'primary', 'endpoint': 'http://provider.example/health', 'status_code': 0, 'latency_ms': float('nan'), 'observed_at': '2025-01-01T00:00:00Z'}
        violations = provider_probe_observation_violations([observation, observation], now=NOW)
        self.assertIn('observation_0:endpoint_must_be_https', violations)
        self.assertIn('observation_0:status_code_is_invalid', violations)
        self.assertIn('observation_0:latency_must_be_finite_and_non_negative', violations)
        self.assertIn('observation_0:observation_is_invalid_stale_or_future_dated', violations)
        self.assertIn('observation_1:provider_must_be_unique', violations)

    def test_invalid_policy_fails_fast(self):
        with self.assertRaises(ValueError):
            provider_probe_observation_violations([], now=NOW, maximum_age_seconds=0)
