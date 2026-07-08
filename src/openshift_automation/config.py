"""Runtime configuration for openshift-automation.

Settings are sourced from environment variables (optionally loaded from a
``.env`` file) via ``pydantic-settings``. See ``.env.example`` at the
repository root for the full list of supported variables.
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class OpenShiftSettings(BaseSettings):
    """Connection and default-behavior settings for the OpenShift client.

    Attributes:
        api_url: Base URL of the OpenShift/Kubernetes API server, e.g.
            ``https://api.cluster.example.com:6443``.
        token_env_var: Name of the environment variable that holds the
            OpenShift API token. Kept as a name (rather than the token
            value) so the token itself never has to be logged or repr'd.
        default_project: Project (namespace) used when a command does not
            specify one explicitly.
        oc_binary: Path to (or name of) the ``oc`` executable on ``PATH``.
        insecure_skip_tls_verify: Whether to skip TLS verification when
            talking to the cluster. Intended for lab/dev clusters only.
        request_timeout_seconds: Timeout applied to each ``oc`` subprocess
            invocation.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENSHIFT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_url: str = Field(
        default="https://api.cluster.example.com:6443",
        description="Base URL of the OpenShift API server.",
    )
    token_env_var: str = Field(
        default="OPENSHIFT_TOKEN",
        description="Name of the environment variable holding the API token.",
    )
    default_project: str = Field(
        default="sample-app",
        description="Default OpenShift project/namespace for commands.",
    )
    oc_binary: str = Field(
        default="oc",
        description="Path or name of the oc CLI executable.",
    )
    insecure_skip_tls_verify: bool = Field(
        default=False,
        description="Skip TLS verification when contacting the cluster.",
    )
    request_timeout_seconds: int = Field(
        default=60,
        description="Timeout, in seconds, for each oc subprocess call.",
    )

    def resolve_token(self) -> str | None:
        """Look up the API token from the configured environment variable.

        Returns:
            The token value, or ``None`` if the environment variable is
            unset. Never raises on a missing token — callers decide whether
            an anonymous/unauthenticated operation is acceptable.
        """
        import os

        return os.environ.get(self.token_env_var)


def get_settings() -> OpenShiftSettings:
    """Build an :class:`OpenShiftSettings` instance from the environment."""
    return OpenShiftSettings()
