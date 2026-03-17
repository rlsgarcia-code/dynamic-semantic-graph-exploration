"""Configuration schema and defaults for DSGE."""

from dsge.config.defaults import default_config, resolve_backend_policy, with_overrides
from dsge.config.schema import Backend, DSGEConfig

__all__ = [
    "Backend",
    "DSGEConfig",
    "default_config",
    "resolve_backend_policy",
    "with_overrides",
]
