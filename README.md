# AI RAG Platform Blueprint

Reference architecture for running an internal AI, LLM, and RAG platform on production-oriented infrastructure.

This repository focuses on the platform layer around AI systems: gateway, routing, model serving, vector storage, databases, observability, deployment boundaries, and operational notes. It is not a model training project.

See the [changelog](CHANGELOG.md) and the
[v0.4.1 release notes](docs/releases/v0.4.1.md) for the current release
scope, compatibility contract, validation procedure, and known limitations.

## Architecture

```text
Client / Internal App
        |
        v
API Gateway / Reverse Proxy
        |
        v
RAG Orchestrator
        |
        v
LLM Router
        |
        v
GPU Inference Backend

Supporting services:
PostgreSQL, Redis, Vector DB, object/artifact storage, monitoring, logs, backups
```

See [docs/architecture.md](docs/architecture.md) and [diagrams/request-flow.mmd](diagrams/request-flow.mmd).
See [docs/litellm-preflight.md](docs/litellm-preflight.md) for the LiteLLM fail-fast validation checklist.

## Components

- **Gateway:** public/internal entrypoint, timeouts, request limits, access logs, and routing policy
- **RAG Orchestrator:** Dify or similar workflow layer for chat, knowledge base, prompt workflow, and retrieval
- **LLM Router:** LiteLLM-style routing layer for model abstraction and future multi-backend support
- **Inference:** vLLM-style OpenAI-compatible model serving on GPU nodes
- **State:** PostgreSQL for metadata and conversation state, Redis for queues/cache
- **Vector DB:** Qdrant, Milvus, Weaviate, pgvector, or another validated vector store
- **Observability:** Prometheus, Grafana, logs, health checks, latency and error tracking

## Repository Structure

```text
.
├── compose/                 # Docker Compose blueprint
├── diagrams/                # Mermaid architecture diagrams
├── docs/                    # Architecture and operations notes
├── env/                     # Environment examples
├── monitoring/              # Prometheus starter config
└── scripts/                 # Operational helper scripts
```

## Quick Start

This is a blueprint. Review and pin images before using it outside a lab.

```bash
cp env/.env.example .env
docker compose -f compose/docker-compose.yml --env-file .env config
docker compose -f compose/docker-compose.yml --env-file .env up -d
./scripts/check-stack.sh
```

Citation metadata can be checked with a deterministic release gate before an answer is exposed:

```bash
python3 scripts/citation_freshness_release.py citation-sources.json --today 2026-07-28 --max-age-days 90
```

The command prints a JSON report and exits non-zero when source identity, status, or review freshness fails.

Chat-history retention policies can use the same offline release-gate approach:

```bash
python3 scripts/chat_retention_policy_gate.py retention-policy.json
```

See [the retention policy gate](docs/chat-retention-policy-gate.md) for its JSON
contract, deterministic output, and CI use.

Run the core offline gates together from a reviewed, versioned manifest. Each
gate is bounded to 30 seconds by default (configurable up to 300 seconds):

```bash
python3 scripts/rag_release_check.py examples/release-checks.example.json
```

The command emits one aggregate JSON report and preserves the distinction
between a policy rejection and an execution or manifest error. See the
[unified release-check contract](docs/rag-release-check.md).

The same manifest runs in CI on every push and pull request. It must cover
every gate allowlisted by the unified runner; the test suite rejects incomplete
release manifests when the allowlist changes.

After Compose starts, collect live, credential-safe readiness evidence for the
local dependencies:

```bash
STRICT=true ./scripts/check-stack.sh
```

The command writes a structured JSON report for Qdrant, Prometheus, Grafana,
and optional LiteLLM. See the [platform readiness collector](docs/platform-readiness.md)
for its strict-mode behavior and LiteLLM profile integration.

Run an isolated Qdrant snapshot restore drill and produce release-gate evidence:

```bash
python3 scripts/qdrant_restore_drill.py --collection knowledge --output qdrant-restore-observation.json
```

See [the Qdrant restore drill](docs/qdrant-restore-drill.md) for the required
isolated Compose profile, safety checks, and evidence validation command.

## Offline Release Gates

The repository includes executable, provider-free gates for CI and release
workflows. They validate configuration or supplied evidence without contacting a
model provider by default.

| Gate | Entry point | Operational decision |
| --- | --- | --- |
| LiteLLM route preflight | `scripts/litellm_preflight.py` | Route, fallback, capability, secret-reference, and observability readiness |
| LiteLLM route contract | `scripts/litellm_route_contract.py` | Workload capability and context guarantees across every fallback route |
| Citation freshness | `scripts/citation_freshness_release.py` | Whether cited sources are identifiable and recently reviewed |
| Compose image pinning | `scripts/compose_image_pinning.py` | Whether defaults and reviewed overrides resolve to the same immutable image digest |
| Chat retention | `scripts/chat_retention_policy_gate.py` | Whether retention policy fields and review controls are complete |
| Evaluation provenance | `scripts/rag_evaluation_dataset_provenance.py` | Whether evaluation cases are traceable to recent, immutable source evidence |
| Evaluation regression | `scripts/rag_evaluation_regression.py` | Whether groundedness, citation precision, and answer relevance remain within the approved regression budget |
| GPU node readiness | `scripts/gpu_node_readiness.py` | Whether inference-node evidence covers runtime readiness, consistent immutable fleet images, rollback, and freshness |
| Opt-in GPU node probe | `scripts/gpu_node_probe.py --enabled` | Bounded host metadata for an operational GPU observation; never runs by default |
| Retrieval evaluation | `scripts/retrieval_evaluation.py` | Whether ranked retrieval evidence meets explicit Recall@k and MRR@k release thresholds |
| Retrieval prompt injection | `scripts/retrieval_prompt_injection.py` | Whether instruction-bearing untrusted chunks are quarantined before model context |
| Response safety | `scripts/response_safety_classification.py` | Whether release decisions match sufficiently confident safety classifications |
| Vector backup coverage | `scripts/rag_backup_plan.py` | Whether backup targets and restore checks cover the RAG data plane |
| Vector restore evidence | `scripts/vector_restore_observation.py` | Whether a recent restore matches record count, vector dimension, manifest digest, and a similarity-query check |
| Index replica consistency | `scripts/index_replica_consistency.py` | Whether fresh replicas match the approved generation, count, and digest |
| Unified release check | `scripts/rag_release_check.py` | Whether every gate selected by a versioned, allowlisted manifest passes |

Each command documents its arguments through `--help`; the related operational
contracts live under `docs/`. Provider liveness remains explicitly opt-in.
See [immutable Compose image pinning](docs/compose-image-pinning.md) for the
current lock set and controlled upgrade procedure.

## Production Notes

- Default Compose images are digest-pinned; review and pin every production
  override before use.
- Keep model files, secrets, and customer data outside Git.
- Separate GPU inference nodes from application and database nodes when capacity grows.
- Measure both time-to-first-token and full response time.
- Treat `200 concurrent users` and `200 concurrent generations` as different sizing inputs.
- Add backups for PostgreSQL, vector storage, uploaded files, and model configuration.
- Add centralized logs before production support begins.
- Validate LiteLLM route integrity, fallback chains, secret presence, capabilities, and observability before traffic reaches model routes.

## Security Notes

- Do not commit API keys, model tokens, database passwords, or private documents.
- Put gateway auth, rate limiting, and request size limits in front of the RAG layer.
- Restrict admin UIs and model-serving APIs to trusted networks.
- Document retention rules for chat history and uploaded knowledge-base files.

## Next Iterations

- Use the live, opt-in GPU node probe to collect host evidence when an operational environment is available.
