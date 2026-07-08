"""High-level deployment orchestration built on top of the lower-level clients.

:class:`DeploymentOrchestrator` composes :class:`~openshift_automation.oc_client.OcClient`,
:mod:`~openshift_automation.templates`, and
:class:`~openshift_automation.operators.OperatorManager` into the workflows a
human operator (or CI job) actually wants: "make sure this project exists",
"deploy this template with these parameters", "install this operator".
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from .logging_config import get_logger
from .models import DeploymentResult, OperatorSubscription, ProjectSpec, ResourceStatus
from .oc_client import OcClient
from .operators import OperatorManager
from .templates import dump_objects, render_template_file

logger = get_logger(__name__)


class DeploymentOrchestrator:
    """Coordinates project setup, template deployment, and operator installs."""

    def __init__(self, oc_client: OcClient | None = None) -> None:
        """Create an orchestrator, defaulting to a fresh :class:`OcClient`."""
        self.oc_client = oc_client or OcClient()
        self.operators = OperatorManager(self.oc_client)

    def ensure_project(self, spec: ProjectSpec) -> ProjectSpec:
        """Create the project if needed and return the spec unchanged.

        Args:
            spec: Desired project name/display name/description.

        Returns:
            The same :class:`ProjectSpec`, once the project exists.

        Notes:
            This calls ``oc new-project`` unconditionally; in practice
            operators typically wrap this call and swallow "already exists"
            errors, since ``oc`` has no built-in idempotent create.
        """
        logger.info("Ensuring project %s exists", spec.name)
        self.oc_client.new_project(spec)
        return spec

    def deploy_template(
        self,
        template_path: str | Path,
        parameters: dict[str, str] | None,
        *,
        namespace: str,
        app_name: str,
    ) -> DeploymentResult:
        """Render a Template and apply its objects into a namespace.

        Args:
            template_path: Path to the OpenShift Template YAML file (e.g.
                ``manifests/template.yaml``).
            parameters: Template parameter overrides.
            namespace: Target project/namespace.
            app_name: Name of the primary workload object, used to check
                rollout status afterward.

        Returns:
            A :class:`DeploymentResult` summarizing the outcome.
        """
        objects = render_template_file(template_path, parameters)
        with tempfile.TemporaryDirectory() as tmp_dir:
            rendered_path = Path(tmp_dir) / "rendered.yaml"
            rendered_path.write_text(dump_objects(objects), encoding="utf-8")
            logger.info("Applying %d rendered object(s) to %s", len(objects), namespace)
            self.oc_client.apply(rendered_path, namespace=namespace)

        status = self._safe_rollout_status(app_name, namespace)
        return DeploymentResult(
            name=app_name,
            namespace=namespace,
            status=status,
            message=f"Applied {len(objects)} object(s) from {Path(template_path).name}",
        )

    def deploy_manifest(self, manifest_path: str | Path, *, namespace: str, app_name: str) -> DeploymentResult:
        """Apply a plain (non-Template) manifest file into a namespace.

        Args:
            manifest_path: Path to a Deployment/Service/Route manifest, or a
                multi-document file containing several of them.
            namespace: Target project/namespace.
            app_name: Name of the primary workload object, used to check
                rollout status afterward.

        Returns:
            A :class:`DeploymentResult` summarizing the outcome.
        """
        self.oc_client.apply(manifest_path, namespace=namespace)
        status = self._safe_rollout_status(app_name, namespace)
        return DeploymentResult(
            name=app_name,
            namespace=namespace,
            status=status,
            message=f"Applied manifest {Path(manifest_path).name}",
        )

    def install_operator(self, subscription: OperatorSubscription) -> None:
        """Install an operator via :class:`~openshift_automation.operators.OperatorManager`."""
        self.operators.install(subscription)

    def _safe_rollout_status(self, name: str, namespace: str) -> ResourceStatus:
        """Best-effort rollout status lookup that never raises."""
        try:
            return self.oc_client.rollout_status("deployment", name, namespace=namespace)
        except Exception:  # noqa: BLE001 - status is advisory, never fatal
            logger.debug("Could not determine rollout status for %s/%s", namespace, name)
            return ResourceStatus.UNKNOWN
