"""AIOS Track 2 project package.

Organizer-provided models and economic code are integrated through adapters and
are never copied into this project-owned package.
"""

from .config import load_local_env

load_local_env()

__version__ = "0.1.0"
