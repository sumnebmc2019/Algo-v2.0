"""Compatibility shim: re-export `state_manager` from `state_manager.py`.

Some modules import `from core.state import state_manager`. This file
re-exports the actual `state_manager` instance to preserve that API
without changing existing filenames.
"""

from .state_manager import state_manager

__all__ = ["state_manager"]
