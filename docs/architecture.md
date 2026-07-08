# Architecture

## Overview

`openshift-automation` is a thin automation layer over the `oc` CLI. It does
not talk to the Kubernetes/OpenShift REST API directly; instead it shells out
to `oc`, which handles authentication, kubeconfig management, and API
version negotiation. This mirrors how most platform teams already operate
`oc` in CI pipelines and keeps the Python dependency surface small.

```mermaid
flowchart LR
    CLI[ocauto CLI] --> ORCH[DeploymentOrchestrator]
    ORCH --> OC[OcClient]
    ORCH --> OPS[OperatorManager]
    ORCH --> TPL[templates.render_template]
    OC -->|oc login / new-project / apply / get / rollout status| CLUSTER[(OpenShift Cluster)]
    OPS -->|Subscription / OperatorGroup CRs| CLUSTER
    TPL -->|rendered manifests| OC
```

## Modules

| Module | Responsibility |
| --- | --- |
| `config.py` | Loads cluster URL, token env var name, and defaults via `pydantic-settings`. |
| `logging_config.py` | Configures a single, consistent logging format for CLI and library use. |
| `models.py` | Typed request/response models (`ProjectSpec`, `DeploymentResult`, `OperatorSubscription`, `ResourceStatus`). |
| `oc_client.py` | Subprocess wrapper around `oc login`, `new-project`, `apply`, `get`, and `rollout status`. |
| `templates.py` | Loads an OpenShift Template and performs `${PARAM}` substitution, without needing a live cluster. |
| `operators.py` | Builds and applies OperatorGroup/Subscription objects for OLM-managed operators. |
| `orchestrator.py` | Composes the above into "ensure project", "deploy template/manifest", "install operator" workflows. |
| `cli.py` | The `ocauto` Click application exposing `project`, `deploy`, `operator`, and `status` subcommands. |

## Design notes

- **No implicit cluster calls at import time.** Every cluster interaction is
  triggered explicitly by a CLI subcommand or an orchestrator method call.
- **Structured over stringly-typed.** `OcClient` methods return
  `CommandResult` or parsed JSON rather than raw text, so callers do not
  need to parse `oc` output themselves.
- **Template rendering is local.** `templates.py` reimplements the
  `${PARAM}` substitution `oc process` performs server-side, so templates
  can be validated and unit-tested without a cluster connection.
