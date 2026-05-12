"""
Adapter package.

Importing this module side-effects: each adapter module registers its
implementations with the registry in base.py. Order matters only for
predictable error messages — registry is keyed by name.
"""

from adapters import base  # noqa: F401
from adapters import prices  # noqa: F401
from adapters import calendar  # noqa: F401
from adapters import transcripts  # noqa: F401

__all__ = ["base", "prices", "calendar", "transcripts"]
