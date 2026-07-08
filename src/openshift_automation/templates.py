"""Render OpenShift Templates (and plain manifests) with parameter substitution.

OpenShift's ``template.openshift.io/v1`` Template kind lets a set of
objects be parameterized and instantiated multiple times (e.g. once per
environment). ``oc process`` does this substitution server-side; this
module implements the same ``${PARAM}`` substitution client-side so
templates can be rendered and inspected without a live cluster connection,
then handed to :class:`~openshift_automation.oc_client.OcClient.apply`.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from .logging_config import get_logger

logger = get_logger(__name__)

_PARAM_PATTERN = re.compile(r"\$\{([A-Za-z0-9_]+)\}")


def load_template(path: str | Path) -> dict:
    """Load an OpenShift Template (or plain manifest) from a YAML file.

    Args:
        path: Path to a ``template.openshift.io/v1`` Template document.

    Returns:
        The parsed YAML document as a dict.
    """
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _default_parameters(template: dict) -> dict[str, str]:
    """Extract ``name -> value``/``generate`` defaults from a Template's parameters."""
    defaults: dict[str, str] = {}
    for param in template.get("parameters", []):
        name = param.get("name")
        if not name:
            continue
        if "value" in param:
            defaults[name] = str(param["value"])
    return defaults


def _substitute(value: Any, parameters: dict[str, str]) -> Any:
    """Recursively substitute ``${PARAM}`` placeholders in strings/collections."""
    if isinstance(value, str):
        def _replace(match: re.Match[str]) -> str:
            key = match.group(1)
            return parameters.get(key, match.group(0))

        return _PARAM_PATTERN.sub(_replace, value)
    if isinstance(value, dict):
        return {k: _substitute(v, parameters) for k, v in value.items()}
    if isinstance(value, list):
        return [_substitute(item, parameters) for item in value]
    return value


def render_template(template: dict, parameters: dict[str, str] | None = None) -> list[dict]:
    """Render the ``objects`` of a Template, substituting parameters.

    Args:
        template: A parsed ``template.openshift.io/v1`` Template document,
            as returned by :func:`load_template`.
        parameters: Values to substitute for named parameters. Any
            parameter not supplied here falls back to its declared
            ``value`` default (if any); parameters with neither are left
            as literal ``${PARAM}`` placeholders.

    Returns:
        A list of rendered object manifests (dicts), in declaration order.

    Raises:
        ValueError: If *template* is not a Template kind.
    """
    if template.get("kind") != "Template":
        raise ValueError(f"expected kind 'Template', got {template.get('kind')!r}")

    merged_parameters = _default_parameters(template)
    merged_parameters.update(parameters or {})

    objects = template.get("objects", [])
    rendered = [_substitute(obj, merged_parameters) for obj in objects]
    logger.debug("Rendered %d object(s) from template %s", len(rendered), template.get("metadata", {}).get("name"))
    return rendered


def render_template_file(path: str | Path, parameters: dict[str, str] | None = None) -> list[dict]:
    """Load a Template from disk and render it in one step.

    Args:
        path: Path to the Template YAML file.
        parameters: Values to substitute; see :func:`render_template`.

    Returns:
        A list of rendered object manifests.
    """
    return render_template(load_template(path), parameters)


def dump_objects(objects: list[dict]) -> str:
    """Serialize a list of rendered objects back into a multi-document YAML string."""
    return "---\n".join(yaml.safe_dump(obj, sort_keys=False) for obj in objects)
