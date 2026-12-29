from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

from scripts.rag_release_check import (
    GATE_SCRIPTS,
    ManifestError,
    load_manifest,
    main,
    manifest_sha256,
    run_release_checks,
    validate_manifest,
)


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_MANIFEST = ROOT / "examples" / "release-checks.example.json"
MANIFEST_SCHEMA = ROOT / "schemas" / "rag-release-check-manifest.v1.schema.json"


class ReleaseCheckManifestTests(unittest.TestCase):
    def test_example_manifest_is_valid_and_normalized(self):
        manifest = load_manifest(EXAMPLE_MANIFEST)

        self.assertEqual(1, manifest["schema_version"])
        self.assertEqual(len(GATE_SCRIPTS), len(manifest["checks"]))
        self.assertEqual(
            set(GATE_SCRIPTS),
            {check["gate"] for check in manifest["checks"]},
        )

    def test_schema_gate_allowlist_matches_runner(self):
        schema = json.loads(MANIFEST_SCHEMA.read_text(encoding="utf-8"))
        schema_gates = schema["properties"]["checks"]["items"]["properties"][
            "gate"
        ]["enum"]

        self.assertEqual(set(GATE_SCRIPTS), set(schema_gates))

    def test_unknown_gate_and_duplicate_ids_are_rejected(self):
        with self.assertRaisesRegex(ManifestError, "must be one of"):
            validate_manifest(
                {
                    "schema_version": 1,
                    "checks": [{"id": "unsafe", "gate": "arbitrary-command"}],
                }
            )

        with self.assertRaisesRegex(ManifestError, "duplicate check id"):
            validate_manifest(
                {
                    "schema_version": 1,
                    "checks": [
                        {"id": "routes", "gate": "litellm-preflight"},
                        {"id": "routes", "gate": "vector-backup"},
                    ],
                }
            )

    def test_unsupported_version_and_unknown_fields_are_rejected(self):
        with self.assertRaisesRegex(ManifestError, "schema_version must be 1"):
            validate_manifest({"schema_version": 2, "checks": []})

        with self.assertRaisesRegex(ManifestError, "unsupported fields"):
            validate_manifest(
                {
                    "schema_version": 1,
                    "checks": [{"id": "routes", "gate": "litellm-preflight"}],
                    "command": "python arbitrary.py",
                }
            )

    def test_unicode_surrogate_argument_returns_structured_manifest_error(self):
        manifest = {
            "schema_version": 1,
            "checks": [
                {
                    "id": "invalid-unicode",
                    "gate": "litellm-preflight",
                    "args": ["\ud800"],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as temp_directory:
            manifest_path = Path(temp_directory) / "release-checks.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            error = StringIO()
            with redirect_stderr(error):
                exit_code = main([str(manifest_path)])

        report = json.loads(error.getvalue())
        self.assertEqual(2, exit_code)
        self.assertEqual("error", report["status"])
        self.assertIn("Unicode surrogate", report["error"])

    def test_invalid_utf8_returns_structured_manifest_error(self):
        with tempfile.TemporaryDirectory() as temp_directory:
            manifest_path = Path(temp_directory) / "release-checks.json"
            manifest_path.write_bytes(b"\xff\xfe")
            error = StringIO()
            with redirect_stderr(error):
                exit_code = main([str(manifest_path)])

        report = json.loads(error.getvalue())
        self.assertEqual(2, exit_code)
        self.assertEqual("error", report["status"])
        self.assertEqual("manifest is not valid UTF-8", report["error"])

    def test_non_ascii_argument_remains_valid(self):
        manifest = validate_manifest(
            {
                "schema_version": 1,
                "checks": [
                    {
                        "id": "unicode-path",
                        "gate": "litellm-preflight",
                        "args": ["داده.json"],
                    }
                ],
            }
        )

        self.assertEqual("داده.json", manifest["checks"][0]["args"][0])


class ReleaseCheckRunnerTests(unittest.TestCase):
    def test_example_runs_all_offline_gates(self):
        output = StringIO()
        with redirect_stdout(output):
            exit_code = main([str(EXAMPLE_MANIFEST)])

        report = json.loads(output.getvalue())
        self.assertEqual(0, exit_code)
        self.assertEqual("pass", report["status"])
        self.assertEqual(
            {
                "errors": 0,
                "failed": 0,
                "passed": len(GATE_SCRIPTS),
                "total": len(GATE_SCRIPTS),
            },
            report["summary"],
        )
        self.assertEqual(
            manifest_sha256(load_manifest(EXAMPLE_MANIFEST)),
            report["manifest_sha256"],
        )
        self.assertEqual(30, report["timeout_seconds"])
        self.assertTrue(
            all(
                isinstance(check["duration_ms"], (int, float))
                and check["duration_ms"] >= 0
                for check in report["checks"]
            )
        )

    def test_manifest_fingerprint_is_stable_when_json_formatting_changes(self):
        manifest = validate_manifest(
            {
                "schema_version": 1,
                "checks": [
                    {
                        "id": "routes",
                        "gate": "litellm-preflight",
                        "args": ["configs/litellm-routes.example.json"],
                    }
                ],
            }
        )
        reformatted = json.loads(json.dumps(manifest, indent=4))

        self.assertEqual(manifest_sha256(manifest), manifest_sha256(reformatted))

    def test_policy_rejection_returns_one(self):
        manifest = {
            "schema_version": 1,
            "checks": [{"id": "backup", "gate": "vector-backup", "args": ["--json"]}],
        }
        with tempfile.TemporaryDirectory() as temp_directory:
            manifest_path = Path(temp_directory) / "release-checks.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            output = StringIO()
            with redirect_stdout(output):
                exit_code = main([str(manifest_path)])

        report = json.loads(output.getvalue())
        self.assertEqual(1, exit_code)
        self.assertEqual("fail", report["status"])
        self.assertEqual(1, report["summary"]["failed"])

    def test_timeout_is_an_execution_error(self):
        runner = Mock(side_effect=subprocess.TimeoutExpired(["python"], 3))
        manifest = validate_manifest(
            {
                "schema_version": 1,
                "checks": [{"id": "routes", "gate": "litellm-preflight"}],
            }
        )

        report = run_release_checks(
            manifest,
            manifest_directory=ROOT,
            timeout_seconds=3,
            runner=runner,
        )

        self.assertEqual("error", report["status"])
        self.assertEqual(1, report["summary"]["errors"])
        self.assertEqual(3, report["timeout_seconds"])
        self.assertGreaterEqual(report["checks"][0]["duration_ms"], 0)
        command = runner.call_args.args[0]
        self.assertEqual("litellm_preflight.py", Path(command[1]).name)
        self.assertNotIn("shell", runner.call_args.kwargs)

    def test_timeout_is_bounded_before_running_any_gate(self):
        manifest = validate_manifest(
            {
                "schema_version": 1,
                "checks": [{"id": "routes", "gate": "litellm-preflight"}],
            }
        )
        runner = Mock()

        with self.assertRaisesRegex(ValueError, "between 1 and 300"):
            run_release_checks(
                manifest,
                manifest_directory=ROOT,
                timeout_seconds=301,
                runner=runner,
            )

        runner.assert_not_called()

    def test_invalid_route_limit_rejects_release_and_keeps_other_results(self):
        valid_config_path = ROOT / "configs" / "litellm-routes.example.json"
        config = json.loads(valid_config_path.read_text(encoding="utf-8"))
        config["routes"][0]["limits"]["cost_cap_usd"] = True
        with tempfile.TemporaryDirectory() as temp_directory:
            config_path = Path(temp_directory) / "routes.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            manifest_path = Path(temp_directory) / "release-checks.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "checks": [
                            {
                                "id": "invalid-routes",
                                "gate": "litellm-preflight",
                                "args": ["--config", "routes.json", "--json"],
                            },
                            {
                                "id": "valid-routes",
                                "gate": "litellm-preflight",
                                "args": ["--config", str(valid_config_path), "--json"],
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            output = StringIO()
            with redirect_stdout(output):
                exit_code = main([str(manifest_path)])

        report = json.loads(output.getvalue())
        self.assertEqual(1, exit_code)
        self.assertEqual("fail", report["status"])
        self.assertEqual(
            {"errors": 0, "failed": 1, "passed": 1, "total": 2},
            report["summary"],
        )
        self.assertIn(
            "rag-default: limits.cost_cap_usd must be a finite non-negative number",
            report["checks"][0]["report"]["errors"],
        )
        self.assertEqual("pass", report["checks"][1]["status"])

    def test_invalid_manifest_returns_structured_error(self):
        with tempfile.TemporaryDirectory() as temp_directory:
            manifest_path = Path(temp_directory) / "release-checks.json"
            manifest_path.write_text('{"schema_version": 99}', encoding="utf-8")
            error = StringIO()
            with redirect_stderr(error):
                exit_code = main([str(manifest_path)])

        report = json.loads(error.getvalue())
        self.assertEqual(2, exit_code)
        self.assertEqual("error", report["status"])
        self.assertIn("schema_version", report["error"])


if __name__ == "__main__":
    unittest.main()
