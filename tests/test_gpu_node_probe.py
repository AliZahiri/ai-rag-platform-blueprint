import subprocess
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock

from scripts.gpu_node_probe import probe_gpu_node


NOW = datetime(2026, 12, 21, 8, 0, tzinfo=timezone.utc)


class GpuNodeProbeTests(unittest.TestCase):
    def test_probe_is_skipped_without_executing_command(self):
        runner = Mock()

        report = probe_gpu_node(runner=runner)

        self.assertEqual({"reason": "probe_is_opt_in", "status": "skipped"}, report)
        runner.assert_not_called()

    def test_enabled_probe_returns_bounded_metadata(self):
        runner = Mock(
            return_value=subprocess.CompletedProcess(
                args=[],
                returncode=0,
                stdout="550.90.07, NVIDIA A100\n550.90.07, NVIDIA A100\n",
                stderr="",
            )
        )

        report = probe_gpu_node(
            enabled=True,
            runner=runner,
            hostname=lambda: "gpu-node-01",
            clock=lambda: NOW,
        )

        self.assertEqual("healthy", report["status"])
        self.assertEqual(2, report["gpu_count"])
        self.assertEqual(["550.90.07"], report["driver_versions"])
        self.assertNotIn("serial", str(report).lower())
        runner.assert_called_once()
        self.assertEqual(5.0, runner.call_args.kwargs["timeout"])

    def test_timeout_is_reported_without_network_or_secret_details(self):
        runner = Mock(side_effect=subprocess.TimeoutExpired(["nvidia-smi"], 5))

        report = probe_gpu_node(enabled=True, runner=runner)

        self.assertEqual({"error_type": "TimeoutExpired", "status": "unavailable"}, report)

    def test_invalid_timeout_is_rejected(self):
        with self.assertRaises(ValueError):
            probe_gpu_node(enabled=True, timeout_seconds=31)


if __name__ == "__main__":
    unittest.main()
