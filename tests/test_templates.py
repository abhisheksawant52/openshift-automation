"""Unit tests for OpenShift Template parameter rendering."""

from pathlib import Path

from openshift_automation.templates import load_template, render_template, render_template_file

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = REPO_ROOT / "manifests" / "template.yaml"


def test_load_template_reads_kind_template():
    template = load_template(TEMPLATE_PATH)
    assert template["kind"] == "Template"
    assert template["apiVersion"] == "template.openshift.io/v1"


def test_render_template_substitutes_parameters():
    template = load_template(TEMPLATE_PATH)
    objects = render_template(
        template,
        {"APP_NAME": "demo", "NAMESPACE": "demo-ns", "IMAGE": "quay.io/example/demo:1.0"},
    )
    deployment_config = next(obj for obj in objects if obj["kind"] == "DeploymentConfig")
    assert deployment_config["metadata"]["name"] == "demo"
    assert deployment_config["metadata"]["namespace"] == "demo-ns"
    assert deployment_config["spec"]["template"]["spec"]["containers"][0]["image"] == (
        "quay.io/example/demo:1.0"
    )


def test_render_template_falls_back_to_declared_defaults():
    objects = render_template_file(TEMPLATE_PATH)
    route = next(obj for obj in objects if obj["kind"] == "Route")
    assert route["metadata"]["name"] == "sample-app"
