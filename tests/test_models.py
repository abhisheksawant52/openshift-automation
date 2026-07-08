"""Unit tests for the pydantic domain models."""

import pytest

from openshift_automation.models import (
    DeploymentResult,
    OperatorSubscription,
    ProjectSpec,
    ResourceStatus,
)


def test_project_spec_requires_name():
    spec = ProjectSpec(name="sample-app", display_name="Sample Application")
    assert spec.name == "sample-app"
    assert spec.description is None


def test_deployment_result_defaults_to_unknown_status():
    result = DeploymentResult(name="sample-app", namespace="sample-app")
    assert result.status is ResourceStatus.UNKNOWN


def test_operator_subscription_rejects_invalid_approval():
    with pytest.raises(ValueError):
        OperatorSubscription(
            name="openshift-pipelines-operator-rh",
            namespace="openshift-operators",
            install_plan_approval="Sometimes",
        )


def test_operator_subscription_defaults():
    subscription = OperatorSubscription(
        name="openshift-pipelines-operator-rh", namespace="openshift-operators"
    )
    assert subscription.channel == "stable"
    assert subscription.source == "redhat-operators"
