"""Compatibility facade for the split company-page domains.

Each page has an independent module so route-specific copy and markup can be
reviewed without opening an unrelated page.  The facade preserves the public
imports used by ``site_pages`` and the release builder.
"""
from __future__ import annotations
from . import about_page as _about
from . import capabilities_page as _capabilities
from . import service_page as _service
from . import contact_page as _contact
from . import faq_page as _faq
from .about_page import about_page
from .capabilities_page import capabilities_page
from .service_page import service_page
from .contact_page import contact_page
from .faq_page import faq_page

def configure(context) -> None:
    """Pass one immutable runtime context to each page domain."""
    _about.configure(context)
    _capabilities.configure(context)
    _service.configure(context)
    _contact.configure(context)
    _faq.configure(context)

def set_context(context) -> None:
    """Historical alias; new runtime binding uses :func:`configure`."""
    configure(context)

__all__ = ["about_page", "capabilities_page", "service_page", "contact_page", "faq_page", "configure", "set_context"]
