"""Typed wrapper around the ``oc`` command-line client.

This module shells out to the ``oc`` binary rather than talking to the
Kubernetes/OpenShift REST API directly. That keeps the dependency surface
small and lets the wrapper reuse whatever kubeconfig/login session is already
configured on the host, which is how most platform teams operate ``oc`` in
CI and locally.

None of the methods here execute automatically at import time; they are only
invoked when explicitly called (e.g. from :mod:`openshift_automation.cli`).
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .config import OpenShiftSettings
from .logging_config import get_logger
from .models import ProjectSpec, ResourceStatus

logger = get_logger(__name__)


@dataclass(frozen=True)
class CommandResult:
    """Result of invoking the ``oc`` CLI once.

    Attributes:
        args: The full argument vector that was executed.
        returncode: Process exit code.
        stdout: Captured standard output.
        stderr: Captured standard error.
    """

    args: list[str]
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        """Whether the command exited successfully."""
        return self.returncode == 0


class OcCommandError(RuntimeError):
    """Raised when an ``oc`` invocation exits with a non-zero status."""

    def __init__(self, result: CommandResult) -> None:
        self.result = result
        super().__init__(
            f"command {' '.join(result.args)!r} failed with exit code "
            f"{result.returncode}: {result.stderr.strip()}"
        )


class OcClient:
    """A thin, typed wrapper around the ``oc`` CLI.

    Every public method builds an argument vector and delegates to
    :meth:`_run`. Methods return structured data (``CommandResult`` or
    parsed JSON) rather than raw strings wherever practical, so callers
    higher up the stack (see :mod:`openshift_automation.orchestrator`) do
    not need to know about ``oc``'s text output formats.
    """

    def __init__(self, settings: OpenShiftSettings | None = None) -> None:
        """Create a client bound to the given settings (or defaults)."""
        self.settings = settings or OpenShiftSettings()

    def _run(self, args: list[str], *, check: bool = True) -> CommandResult:
        """Run ``oc`` with *args* and return a :class:`CommandResult`.

        Args:
            args: Arguments to pass to the ``oc`` binary, excluding the
                binary name itself.
            check: If ``True`` (default), raise :class:`OcCommandError` on
                a non-zero exit code.

        Returns:
            The captured result of the subprocess invocation.

        Raises:
            OcCommandError: If ``check`` is ``True`` and the command fails.
        """
        full_args = [self.settings.oc_binary, *args]
        logger.debug("Running: %s", " ".join(full_args))
        completed = subprocess.run(
            full_args,
            capture_output=True,
            text=True,
            timeout=self.settings.request_timeout_seconds,
            check=False,
        )
        result = CommandResult(
            args=full_args,
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
        if check and not result.ok:
            raise OcCommandError(result)
        return result

    def login(self, *, token: str | None = None) -> CommandResult:
        """Log in to the configured cluster.

        Args:
            token: API token to authenticate with. Falls back to the value
                resolved from ``settings.token_env_var`` when omitted.

        Returns:
            The result of ``oc login``.
        """
        resolved_token = token or self.settings.resolve_token()
        args = ["login", self.settings.api_url]
        if resolved_token:
            args += ["--token", resolved_token]
        if self.settings.insecure_skip_tls_verify:
            args.append("--insecure-skip-tls-verify")
        return self._run(args)

    def new_project(self, spec: ProjectSpec) -> CommandResult:
        """Create a new OpenShift project from a :class:`ProjectSpec`.

        Args:
            spec: Desired project name, display name, and description.

        Returns:
            The result of ``oc new-project``.
        """
        args = ["new-project", spec.name]
        if spec.display_name:
            args += ["--display-name", spec.display_name]
        if spec.description:
            args += ["--description", spec.description]
        return self._run(args)

    def apply(self, manifest_path: str | Path, *, namespace: str | None = None) -> CommandResult:
        """Apply a manifest or Template-rendered file with ``oc apply -f``.

        Args:
            manifest_path: Path to a YAML/JSON manifest on disk.
            namespace: Namespace to apply into, if not already set on the
                manifest metadata.

        Returns:
            The result of ``oc apply``.
        """
        args = ["apply", "-f", str(manifest_path)]
        if namespace:
            args += ["-n", namespace]
        return self._run(args)

    def get(
        self,
        kind: str,
        name: str | None = None,
        *,
        namespace: str | None = None,
        output: str = "json",
    ) -> CommandResult:
        """Fetch a resource (or list of resources) with ``oc get``.

        Args:
            kind: Resource kind or shortname, e.g. ``"route"``, ``"dc"``.
            name: Specific resource name; omit to list all of *kind*.
            namespace: Namespace to query; defaults to the current context.
            output: Output format passed to ``-o`` (defaults to ``json``).

        Returns:
            The result of ``oc get``.
        """
        args = ["get", kind]
        if name:
            args.append(name)
        if namespace:
            args += ["-n", namespace]
        args += ["-o", output]
        return self._run(args)

    def get_json(
        self, kind: str, name: str | None = None, *, namespace: str | None = None
    ) -> dict:
        """Convenience wrapper around :meth:`get` that parses JSON output."""
        result = self.get(kind, name, namespace=namespace, output="json")
        return json.loads(result.stdout or "{}")

    def rollout_status(
        self, kind: str, name: str, *, namespace: str | None = None
    ) -> ResourceStatus:
        """Check rollout status for a Deployment or DeploymentConfig.

        Args:
            kind: ``"deployment"`` or ``"deploymentconfig"``/``"dc"``.
            name: Name of the resource to check.
            namespace: Namespace the resource lives in.

        Returns:
            A best-effort :class:`ResourceStatus` derived from ``oc
            rollout status``. Any failure to parse the command output
            results in ``ResourceStatus.UNKNOWN`` rather than raising.
        """
        args = ["rollout", "status", f"{kind}/{name}"]
        if namespace:
            args += ["-n", namespace]
        result = self._run(args, check=False)
        if not result.ok:
            return ResourceStatus.FAILED
        text = result.stdout.lower()
        if "successfully rolled out" in text:
            return ResourceStatus.AVAILABLE
        if "waiting" in text or "progressing" in text:
            return ResourceStatus.PROGRESSING
        return ResourceStatus.UNKNOWN
