"""Historical import shim for the canonical News/article domain."""
from renderer_domains import news as _implementation

__all__ = [name for name in dir(_implementation) if not name.startswith("__")]


def __getattr__(name):
    return getattr(_implementation, name)


def __dir__():
    return sorted(set(globals()) | set(dir(_implementation)))
