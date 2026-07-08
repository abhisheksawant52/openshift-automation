"""Manage Operator Lifecycle Manager (OLM) subscriptions on OpenShift.

Installing an operator from OperatorHub is, at the API level, a matter of
creating a ``Namespace``, an ``OperatorGroup``, and a ``Subscription``
object and letting OLM reconcile a ``ClusterServiceVersion`` (CSV) for you.
This module renders those objects from an :class:`OperatorSubscription` and
applies them with :class:`~openshift_automation.oc_client.OcClient`.

See ``operators/`` at the repository root for standalone YAML examples of
the objects this module generates.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import yaml

from .logging_config import get_logger
from .models import OperatorSubscription
from .oc_client import OcClient

logger = get_logger(__name__)


def build_operator_group(namespace: str, name: str = "og-single-namespace") -> dict:
    """Build an OperatorGroup object scoped to a single namespace.

    Args:
        namespace: Namespace the OperatorGroup (and its member operators)
            will target.
        name: Name of the OperatorGroup object.

    Returns:
        A dict ready to be dumped as YAML/JSON and applied to the cluster.
    """
    return {
        "apiVersion": "operators.coreos.com/v1",
        "kind": "OperatorGroup",
        "metadata": {"name": name, "namespace": namespace},
        "spec": {"targetNamespaces": [namespace]},
    }


def build_subscription(subscription: OperatorSubscription) -> dict:
    """Build a Subscription object from an :class:`OperatorSubscription`.

    Args:
        subscription: Desired operator package, channel, and catalog
            source.

    Returns:
        A dict ready to be dumped as YAML/JSON and applied to the cluster.
    """
    return {
        "apiVersion": "operators.coreos.com/v1alpha1",
        "kind": "Subscription",
        "metadata": {
            "name": subscription.name,
            "namespace": subscription.namespace,
        },
        "spec": {
            "channel": subscription.channel,
            "name": subscription.name,
            "source": subscription.source,
            "sourceNamespace": subscription.source_namespace,
            "installPlanApproval": subscription.install_plan_approval,
        },
    }


class OperatorManager:
    """High-level operations for installing and inspecting OLM operators."""

    def __init__(self, oc_client: OcClient) -> None:
        """Create a manager bound to an :class:`OcClient`."""
        self.oc_client = oc_client

    def install(
        self, subscription: OperatorSubscription, *, create_operator_group: bool = True
    ) -> None:
        """Install an operator by applying its OperatorGroup and Subscription.

        Args:
            subscription: Operator package, channel, and catalog source to
                subscribe to.
            create_operator_group: Whether to also create a single-namespace
                OperatorGroup alongside the Subscription. Skip this if the
                target namespace already has one.
        """
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            if create_operator_group:
                og_path = tmp_path / "operatorgroup.yaml"
                og_path.write_text(
                    yaml.safe_dump(build_operator_group(subscription.namespace)),
                    encoding="utf-8",
                )
                logger.info("Applying OperatorGroup for namespace %s", subscription.namespace)
                self.oc_client.apply(og_path, namespace=subscription.namespace)

            sub_path = tmp_path / "subscription.yaml"
            sub_path.write_text(
                yaml.safe_dump(build_subscription(subscription)), encoding="utf-8"
            )
            logger.info(
                "Applying Subscription %s in namespace %s",
                subscription.name,
                subscription.namespace,
            )
            self.oc_client.apply(sub_path, namespace=subscription.namespace)

    def get_subscription_status(self, name: str, namespace: str) -> dict:
        """Return the raw status block of a Subscription, or ``{}`` if unset.

        Args:
            name: Name of the Subscription object.
            namespace: Namespace the Subscription lives in.
        """
        document = self.oc_client.get_json("subscription", name, namespace=namespace)
        return document.get("status", {})

    def list_subscriptions(self, namespace: str) -> list[dict]:
        """List all Subscriptions in a namespace.

        Args:
            namespace: Namespace to query.

        Returns:
            A list of Subscription items (raw dicts from the API).
        """
        document = self.oc_client.get_json("subscription", namespace=namespace)
        return document.get("items", [])
