"""``ocauto`` command-line interface.

Subcommands:
    project   Manage OpenShift projects (namespaces).
    deploy    Deploy an application from a Template or plain manifest.
    operator  Install/inspect OperatorHub subscriptions.
    status    Check rollout status of a workload.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from .config import get_settings
from .logging_config import configure_logging, get_logger
from .models import OperatorSubscription, ProjectSpec
from .oc_client import OcClient
from .orchestrator import DeploymentOrchestrator

logger = get_logger(__name__)


def _build_orchestrator() -> DeploymentOrchestrator:
    settings = get_settings()
    return DeploymentOrchestrator(OcClient(settings))


@click.group()
@click.option("--log-level", default=None, help="Override the log level (e.g. DEBUG, INFO).")
def main(log_level: str | None) -> None:
    """ocauto: automate OpenShift projects, deployments, and operators."""
    configure_logging(log_level)


@main.group()
def project() -> None:
    """Manage OpenShift projects (namespaces)."""


@project.command("create")
@click.argument("name")
@click.option("--display-name", default=None, help="Human-friendly display name.")
@click.option("--description", default=None, help="Short project description.")
def project_create(name: str, display_name: str | None, description: str | None) -> None:
    """Create a new OpenShift project named NAME."""
    orchestrator = _build_orchestrator()
    spec = ProjectSpec(name=name, display_name=display_name, description=description)
    orchestrator.ensure_project(spec)
    click.echo(f"Project '{name}' created (or already exists).")


@main.command("deploy")
@click.option("--template", "template_path", type=click.Path(path_type=Path), default=None,
              help="Path to an OpenShift Template YAML file.")
@click.option("--manifest", "manifest_path", type=click.Path(path_type=Path), default=None,
              help="Path to a plain manifest YAML file (alternative to --template).")
@click.option("--param", "params", multiple=True, help="Template parameter as KEY=VALUE.")
@click.option("--namespace", default=None, help="Target project/namespace.")
@click.option("--app-name", default=None, help="Name of the primary workload, for status checks.")
def deploy(
    template_path: Path | None,
    manifest_path: Path | None,
    params: tuple[str, ...],
    namespace: str | None,
    app_name: str | None,
) -> None:
    """Deploy an application from a Template or a plain manifest."""
    if not template_path and not manifest_path:
        raise click.UsageError("one of --template or --manifest is required")

    settings = get_settings()
    resolved_namespace = namespace or settings.default_project
    resolved_app_name = app_name or resolved_namespace
    orchestrator = _build_orchestrator()

    if template_path:
        parameters = dict(p.split("=", 1) for p in params)
        result = orchestrator.deploy_template(
            template_path, parameters, namespace=resolved_namespace, app_name=resolved_app_name
        )
    else:
        result = orchestrator.deploy_manifest(
            manifest_path, namespace=resolved_namespace, app_name=resolved_app_name
        )

    click.echo(result.model_dump_json(indent=2))


@main.group()
def operator() -> None:
    """Install and inspect OperatorHub subscriptions."""


@operator.command("install")
@click.argument("name")
@click.option("--namespace", required=True, help="Namespace to install the operator into.")
@click.option("--channel", default="stable", help="Subscription update channel.")
@click.option("--source", default="redhat-operators", help="CatalogSource providing the package.")
@click.option("--source-namespace", default="openshift-marketplace", help="Namespace of the CatalogSource.")
def operator_install(name: str, namespace: str, channel: str, source: str, source_namespace: str) -> None:
    """Install operator package NAME via an OLM Subscription."""
    orchestrator = _build_orchestrator()
    subscription = OperatorSubscription(
        name=name,
        namespace=namespace,
        channel=channel,
        source=source,
        source_namespace=source_namespace,
    )
    orchestrator.install_operator(subscription)
    click.echo(f"Subscription '{name}' applied in namespace '{namespace}'.")


@operator.command("list")
@click.option("--namespace", required=True, help="Namespace to list subscriptions in.")
def operator_list(namespace: str) -> None:
    """List OLM Subscriptions in a namespace."""
    orchestrator = _build_orchestrator()
    subscriptions = orchestrator.operators.list_subscriptions(namespace)
    click.echo(json.dumps(subscriptions, indent=2))


@main.command("status")
@click.argument("name")
@click.option("--kind", default="deployment", help="Resource kind, e.g. deployment or deploymentconfig.")
@click.option("--namespace", default=None, help="Namespace the resource lives in.")
def status(name: str, kind: str, namespace: str | None) -> None:
    """Check rollout status of workload NAME."""
    settings = get_settings()
    client = OcClient(settings)
    resolved_namespace = namespace or settings.default_project
    result = client.rollout_status(kind, name, namespace=resolved_namespace)
    click.echo(result.value)
    if result.value not in ("Available",):
        sys.exit(1)


if __name__ == "__main__":  # pragma: no cover
    main()
