"""Typed domain models shared across the openshift-automation package."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class ResourceStatus(str, Enum):
    """Coarse-grained lifecycle status for a cluster resource."""

    PENDING = "Pending"
    PROGRESSING = "Progressing"
    AVAILABLE = "Available"
    DEGRADED = "Degraded"
    FAILED = "Failed"
    UNKNOWN = "Unknown"


class ProjectSpec(BaseModel):
    """Desired state for an OpenShift project (namespace).

    Attributes:
        name: Project name; must be a valid Kubernetes namespace name.
        display_name: Human-friendly name shown in the OpenShift console.
        description: Short description of the project's purpose.
    """

    name: str = Field(..., min_length=1, max_length=63)
    display_name: str | None = None
    description: str | None = None


class DeploymentResult(BaseModel):
    """Outcome of a deploy operation performed by the orchestrator.

    Attributes:
        name: Name of the deployed application/resource.
        namespace: Project/namespace the resource was deployed into.
        status: Current rollout status.
        replicas: Number of replicas requested (if known).
        message: Optional human-readable detail (e.g. an error message).
    """

    name: str
    namespace: str
    status: ResourceStatus = ResourceStatus.UNKNOWN
    replicas: int | None = None
    message: str | None = None


class OperatorSubscription(BaseModel):
    """Parameters describing an OLM Subscription to create or inspect.

    Attributes:
        name: Name of the Subscription object, typically matching the
            package name (e.g. ``openshift-pipelines-operator-rh``).
        namespace: Namespace the Subscription (and its OperatorGroup) live
            in.
        channel: Update channel to subscribe to (e.g. ``latest``,
            ``stable``).
        source: Name of the CatalogSource providing the package (e.g.
            ``redhat-operators``).
        source_namespace: Namespace the CatalogSource is installed in
            (typically ``openshift-marketplace``).
        install_plan_approval: ``Automatic`` or ``Manual`` approval strategy
            for generated InstallPlans.
    """

    name: str
    namespace: str
    channel: str = "stable"
    source: str = "redhat-operators"
    source_namespace: str = "openshift-marketplace"
    install_plan_approval: str = Field(default="Automatic", pattern="^(Automatic|Manual)$")
