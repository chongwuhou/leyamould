"""Canonical brand/contact state domain for the LEYA renderer."""
from __future__ import annotations

from typing import Any

TOPBAR_ICONS = {
    "email": "M20 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4l-8 5-8-5V6l8 5 8-5v2z",
    "phone": "M6.62 10.79a15.05 15.05 0 006.59 6.59l2.2-2.2a1 1 0 011.01-.24 11.36 11.36 0 003.58.57 1 1 0 011 1V20a1 1 0 01-1 1A17 17 0 013 4a1 1 0 011-1h3.5a1 1 0 011 1 11.36 11.36 0 00.57 3.58 1 1 0 01-.25 1.01l-2.2 2.2z",
    "pin": "M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5S10.62 6.5 12 6.5s2.5 1.12 2.5 2.5S13.38 11.5 12 11.5z",
}


def topbar_icon(name: str) -> str:
    return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + TOPBAR_ICONS[name] + '" fill="currentColor"></path></svg>'


def _first_contact(contact_config: dict) -> dict:
    contacts = contact_config.get("contacts", []) if isinstance(contact_config, dict) else []
    return next(
        (row for row in contacts if isinstance(row, dict) and row.get("enabled", True) and row.get("isDefault")),
        None,
    ) or next(
        (row for row in contacts if isinstance(row, dict) and row.get("enabled", True)),
        {},
    )


def snapshot_brand_configs(state: dict) -> tuple[dict, dict]:
    """Extract brand and contact records without exposing snapshot internals."""
    brand = state.get("brand") if isinstance(state.get("brand"), dict) else {}
    contacts = state.get("contacts") if isinstance(state.get("contacts"), dict) else {}
    return brand, contacts


def resolve_brand_state(brand_config: dict, contact_config: dict) -> dict[str, Any]:
    identity = brand_config.get("identity", {}) if isinstance(brand_config, dict) else {}
    brand_contact = brand_config.get("contact", {}) if isinstance(brand_config, dict) else {}
    default_contact = _first_contact(contact_config)
    address = str(brand_contact.get("address") or "4-55,Xicheng New Village,Huangyan Taizhou,Zhejiang Province, China")
    email = str(brand_contact.get("email") or default_contact.get("email") or "amyhu@leyamould.com")
    whatsapp = str(
        brand_contact.get("phoneDisplay") or brand_contact.get("phoneE164")
        or default_contact.get("phoneDisplay") or default_contact.get("phoneE164")
        or "+8613606727715"
    )
    candidate = str(
        brand_contact.get("whatsappShortUrl") or brand_contact.get("whatsappUrl")
        or default_contact.get("whatsappUrl") or "https://wa.me/8613606727715"
    )
    return {
        "_brand_identity": identity,
        "_brand_contact": brand_contact,
        "_default_contact": default_contact,
        "ADDRESS": address,
        "EMAIL": email,
        "WHATSAPP": whatsapp,
        "WA_URL": candidate if candidate.startswith(("https://", "http://")) else "https://wa.me/8613606727715",
        "BRAND_DISPLAY": str(identity.get("displayName") or "LEYA MOULD"),
        "BRAND_LEGAL": str(identity.get("legalName") or "LEYA MOULD Co.,Ltd"),
    }


__all__ = ["TOPBAR_ICONS", "resolve_brand_state", "snapshot_brand_configs", "topbar_icon"]

