# Opt-in GPU node probe

`scripts/gpu_node_probe.py` collects bounded GPU metadata from a host with
`nvidia-smi`. It is deliberately opt-in: without `--enabled`, the command does
not execute anything and returns a structured `skipped` report.

```bash
python3 scripts/gpu_node_probe.py
python3 scripts/gpu_node_probe.py --enabled --timeout-seconds 5
```

The enabled probe records the node name, driver versions, GPU count, model names,
and a timezone-aware observation timestamp. It does not collect serial numbers,
environment variables, credentials, or command output. The command has a
bounded timeout and returns `1` for unavailable or malformed probe results.

This is supplemental evidence for the offline GPU readiness gate. It does not
replace release evidence for model-cache readiness, health checks, metrics,
immutable model images, or rollback readiness. Default CI must continue to use
the offline evidence example and must not enable this probe.
