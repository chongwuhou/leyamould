"""Historical import shim for canonical site-page domains."""
from renderer_domains import site_pages as _implementation
import sys

__all__ = [name for name in dir(_implementation) if not name.startswith("__")]


def __getattr__(name):
    return getattr(_implementation, name)


def __dir__():
    return sorted(set(vars(sys.modules[__name__])) | set(dir(_implementation)))

