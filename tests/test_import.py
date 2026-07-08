"""Smoke tests: the package and its modules import cleanly."""

import openshift_automation
from openshift_automation import cli, models, oc_client, operators, orchestrator, templates


def test_version_is_set():
    assert openshift_automation.__version__ == "0.1.0"


def test_modules_expose_expected_symbols():
    assert hasattr(models, "ProjectSpec")
    assert hasattr(oc_client, "OcClient")
    assert hasattr(operators, "OperatorManager")
    assert hasattr(templates, "render_template")
    assert hasattr(orchestrator, "DeploymentOrchestrator")
    assert hasattr(cli, "main")
