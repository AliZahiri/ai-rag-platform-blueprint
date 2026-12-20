from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from datetime import datetime, timezone

from scripts.provider_probe_observation import main, provider_probe_observation_violations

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

    def test_credentials_and_query_parameters_are_rejected(self):
        observation = {
            'provider': 'primary',
            'endpoint': 'https://user:password@provider.example/health?token=secret',
            'status_code': 200,
            'latency_ms': 10,
            'observed_at': '2026-10-19T11:59:00Z',
        }
        violations = provider_probe_observation_violations([observation], now=NOW)
        self.assertEqual(
            ('observation_0:endpoint_must_not_contain_credentials_or_parameters',),
            violations,
        )

    def test_cli_emits_structured_pass_report(self):
        payload = {'observations': [{'provider': 'primary', 'endpoint': 'https://provider.example/health', 'status_code': 200, 'latency_ms': 10, 'observed_at': '2026-10-19T11:59:00Z'}]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'evidence.json'
            path.write_text(json.dumps(payload), encoding='utf-8')
            output = StringIO()
            with redirect_stdout(output):
                exit_code = main([str(path), '--now', NOW.isoformat()])

        self.assertEqual(0, exit_code)
        self.assertEqual({'maximum_age_seconds': 300, 'observation_count': 1, 'status': 'pass', 'violations': []}, json.loads(output.getvalue()))

    def test_cli_returns_error_for_invalid_evidence_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'evidence.json'
            path.write_text('[]', encoding='utf-8')
            error = StringIO()
            with redirect_stderr(error):
                exit_code = main([str(path)])

        self.assertEqual(2, exit_code)
        self.assertEqual('error', json.loads(error.getvalue())['status'])

    def test_invalid_policy_fails_fast(self):
        with self.assertRaises(ValueError):
            provider_probe_observation_violations([], now=NOW, maximum_age_seconds=0)
