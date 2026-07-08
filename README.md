# openshift-automation

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/abhisheksawant52/openshift-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/abhisheksawant52/openshift-automation/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![OpenShift](https://img.shields.io/badge/OpenShift-4.x-EE0000.svg)](https://www.openshift.com/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-1.28%2B-326CE5.svg)](https://kubernetes.io/)

A typed Python automation layer over the `oc` CLI for managing OpenShift
projects, deploying applications, and installing operators — shipped with
**`ocauto`**, a small command-line tool that wraps the common day-two
operations platform teams script by hand.

## Overview

Most OpenShift automation ends up as a pile of ad hoc shell scripts around
`oc` and `kubectl`. `openshift-automation` collects the common operations —
creating a project, deploying a parameterized Template or plain manifest,
subscribing to an operator, checking rollout status — behind a small,
typed Python API and a Click-based CLI, so they can be scripted, tested,
and reused consistently across pipelines.

It targets platform engineers and SREs who run application workloads on
OpenShift and want a lightweight, dependency-light automation layer rather
than a full GitOps controller. It intentionally shells out to the `oc`
binary instead of talking to the Kubernetes API directly, so it reuses
whatever authentication/kubeconfig setup already exists in CI or on an
operator's workstation.

## Architecture

```mermaid
flowchart LR
    CLI[ocauto CLI] --> ORCH[DeploymentOrchestrator]
    ORCH --> OC[OcClient]
    ORCH --> OPS[OperatorManager]
    ORCH --> TPL[templates.render_template]
    OC -->|login / new-project / apply / get / rollout status| CLUSTER[(OpenShift Cluster)]
    OPS -->|Subscription / OperatorGroup CRs| CLUSTER
    CLUSTER --> PROJ[Projects]
    CLUSTER --> DEPL[Deployments / Routes]
    CLUSTER --> OLM[OLM Operators]
```

Components:

- **`ocauto` CLI (`cli.py`)** — Click entrypoint exposing `project`,
  `deploy`, `operator`, and `status` subcommands.
- **`OcClient` (`oc_client.py`)** — typed subprocess wrapper around the
  `oc` binary (`login`, `new-project`, `apply`, `get`, `rollout status`).
- **`templates.py`** — loads an OpenShift Template and performs
  `${PARAM}` substitution locally, without needing a live cluster.
- **`OperatorManager` (`operators.py`)** — builds and applies
  OperatorGroup/Subscription objects for OLM-managed operators.
- **`DeploymentOrchestrator` (`orchestrator.py`)** — composes the above
  into "ensure project", "deploy template/manifest", and "install
  operator" workflows.

## Features

- Typed wrapper around `oc login`, `new-project`, `apply`, `get`, and
  `rollout status`.
- Local rendering of OpenShift Templates (`template.openshift.io/v1`)
  with parameter substitution and default fallbacks.
- Helpers for installing OperatorHub operators via OLM `Subscription` and
  `OperatorGroup` objects.
- Example manifests for a Deployment, Service, Route, and Project
  request, plus a full parameterized Template.
- Click-based `ocauto` CLI with structured JSON output for scripting.
- Multi-stage, non-root Dockerfile packaging the `ocauto` CLI.

## Tech Stack

Python 3.11+ · Click · Pydantic / pydantic-settings · PyYAML · kubernetes
(client library) · pytest · ruff · black · GitHub Actions · OpenShift 4.x

## Getting Started

### Prerequisites

- Python 3.11 or newer
- The [`oc` CLI](https://docs.openshift.com/container-platform/latest/cli_reference/openshift_cli/getting-started-cli.html)
  on `PATH` and logged in to a cluster (for commands that actually reach
  a cluster)
- `make` (optional, for convenience targets)

### Install

```bash
python -m venv .venv && source .venv/bin/activate
make install            # pip install -e .[dev]
```

### Configure

```bash
cp .env.example .env
# edit .env with your cluster URL and token
```

### Run

```bash
# Create a project
ocauto project create sample-app --display-name "Sample Application"

# Deploy from the bundled Template
ocauto deploy --template manifests/template.yaml \
  --param APP_NAME=sample-app \
  --param IMAGE=quay.io/abhisheksawant52/sample-app:latest \
  --namespace sample-app

# Install an operator
ocauto operator install openshift-pipelines-operator-rh --namespace openshift-operators

# Check rollout status
ocauto status sample-app --namespace sample-app
```

See [`docs/usage.md`](docs/usage.md) for the full walkthrough and
[`docs/architecture.md`](docs/architecture.md) for design notes.

## Project Structure

```
.
├── src/openshift_automation/   # ocauto implementation
│   ├── cli.py                  # Click entrypoint (project/deploy/operator/status)
│   ├── config.py                # pydantic-settings configuration
│   ├── logging_config.py        # logging setup
│   ├── models.py                 # ProjectSpec, DeploymentResult, OperatorSubscription, ResourceStatus
│   ├── oc_client.py              # typed subprocess wrapper around `oc`
│   ├── operators.py              # OLM Subscription/OperatorGroup management
│   ├── templates.py              # OpenShift Template parameter rendering
│   └── orchestrator.py           # high-level deploy/install workflows
├── manifests/                   # OpenShift Template + plain manifest set
│   ├── template.yaml             # parameterized DeploymentConfig+Service+Route
│   ├── namespace.yaml             # ProjectRequest
│   ├── deployment.yaml            # plain Deployment
│   ├── service.yaml                # Service
│   └── route.yaml                  # Route
├── operators/                    # OLM operator install example
│   ├── namespace.yaml
│   ├── operatorgroup.yaml
│   └── subscription.yaml
├── docs/                          # architecture and usage docs
├── tests/                         # pytest suite
└── .github/workflows/ci.yml       # this project's own pipeline
```

## Configuration

Environment variables (see [`.env.example`](.env.example)):

| Variable | Default | Description |
| --- | --- | --- |
| `OPENSHIFT_API_URL` | `https://api.cluster.example.com:6443` | Base URL of the OpenShift API server. |
| `OPENSHIFT_TOKEN_ENV_VAR` | `OPENSHIFT_TOKEN` | Name of the env var holding the API token. |
| `OPENSHIFT_TOKEN` | *(placeholder)* | The API token itself; keep out of version control. |
| `OPENSHIFT_DEFAULT_PROJECT` | `sample-app` | Default project/namespace for commands. |
| `OPENSHIFT_OC_BINARY` | `oc` | Path or name of the `oc` executable. |
| `OPENSHIFT_INSECURE_SKIP_TLS_VERIFY` | `false` | Skip TLS verification (lab/dev only). |
| `OPENSHIFT_REQUEST_TIMEOUT_SECONDS` | `60` | Timeout for each `oc` subprocess call. |
| `OCAUTO_LOG_LEVEL` | `INFO` | Log verbosity for the CLI and library. |

## Deployment

Apply the bundled assets directly with `oc`, or drive them through
`ocauto`:

```bash
oc apply -f manifests/namespace.yaml
oc process -f manifests/template.yaml -p APP_NAME=sample-app | oc apply -f -
oc apply -f operators/namespace.yaml
oc apply -f operators/operatorgroup.yaml
oc apply -f operators/subscription.yaml
```

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and our
[Code of Conduct](CODE_OF_CONDUCT.md).

## Security

Please report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## License

Released under the [MIT License](LICENSE).
