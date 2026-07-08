# Usage

## Prerequisites

- Python 3.11+
- The [`oc` CLI](https://docs.openshift.com/container-platform/latest/cli_reference/openshift_cli/getting-started-cli.html)
  installed and on `PATH`.
- Access to an OpenShift cluster and an API token.

## Configuration

Copy `.env.example` to `.env` and fill in your cluster details:

```bash
cp .env.example .env
```

See the [Configuration](../README.md#configuration) section of the README
for the full list of environment variables.

## Creating a project

```bash
ocauto project create sample-app --display-name "Sample Application"
```

## Deploying from a Template

```bash
ocauto deploy --template manifests/template.yaml \
  --param APP_NAME=sample-app \
  --param IMAGE=quay.io/abhisheksawant52/sample-app:latest \
  --namespace sample-app
```

## Deploying a plain manifest

```bash
ocauto deploy --manifest manifests/deployment.yaml --namespace sample-app --app-name sample-app
oc apply -f manifests/service.yaml
oc apply -f manifests/route.yaml
```

## Installing an operator

```bash
ocauto operator install openshift-pipelines-operator-rh --namespace openshift-operators
ocauto operator list --namespace openshift-operators
```

## Checking rollout status

```bash
ocauto status sample-app --namespace sample-app
```
