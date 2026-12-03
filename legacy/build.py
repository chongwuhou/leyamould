"""Legacy compatibility module for the LEYA MOULD source build.

The copied water-cup project exposed a large set of helper functions that are
still imported by the shared-template regression test.  The canonical release
entry point is :mod:`leya_build`; new runtime code and release scripts must
not import ``build``.
"""
from __future__ import annotations

import html

from leya_renderer import CATALOG, generate, render_template


def sec(title, desc="", eyebrow="LEYA MOULD"):
    return '<div class="section__head"><div><span class="eyebrow">' + html.escape(str(eyebrow)) + '</span><h2 class="section__title">' + html.escape(str(title)) + '</h2><p class="copy-muted">' + html.escape(str(desc)) + '</p></div></div>'


def steps():
    rows = [("01", "Share the brief"), ("02", "Review feasibility"), ("03", "Approve the design"), ("04", "Trial and refine"), ("05", "Handover")]
    return '<div class="steps">' + ''.join('<article class="step"><strong>' + n + '</strong><h3>' + t + '</h3><p>Project-specific technical review.</p></article>' for n, t in rows) + '</div>'


def features():
    rows = [("Design review", "Review the drawing and intended process."), ("Project matching", "Record the mould family and machine interface."), ("Sample-led decisions", "Use approved samples and inspection points."), ("Clear communication", "Keep revisions and reference files together.")]
    return '<div class="grid grid--4">' + ''.join('<article class="benefit"><h3>' + t + '</h3><p>' + d + '</p></article>' for t, d in rows) + '</div>'


def contact():
    labels = {"FORM_ARIA": "Mould project enquiry form", "FORM_NAME": "Full Name", "FORM_PHONE": "Phone / WhatsApp", "FORM_COMPANY": "Company Name", "FORM_COMPANY_PLACEHOLDER": "Your company", "FORM_EMAIL": "Work Email", "FORM_CATEGORY": "Mould Category", "FORM_CATEGORY_PLACEHOLDER": "e.g. PET preform, bottle cap", "FORM_MINERAL_WATER": "Mineral water cap mould", "FORM_BEVERAGE": "Beverage / bottle cap mould", "FORM_EDIBLE_OIL": "Edible oil cap mould", "FORM_MEDICAL": "Medical cap mould", "FORM_COSMETIC": "Cosmetic cap mould", "FORM_FLIP_TOP": "Flip-top cap mould", "FORM_TAMPER": "Tamper-evident cap mould", "FORM_CUSTOM": "Custom mould project", "FORM_OTHER": "Other / to confirm", "FORM_REQUIREMENTS": "Your Requirements", "FORM_REQUIREMENTS_PLACEHOLDER": "Tell us about the part, material, cavities, machine and target output.", "FORM_PRIVACY_NOTE": "Your information is secure.", "FORM_PRIVACY": "privacy policy", "FORM_SUBMIT": "Send Project Enquiry →"}
    return '<section class="section"><div class="shell"><div class="contact-layout"><div><h2 class="section__title">Tell us about your mould project.</h2><p class="copy-muted">Share a drawing, sample or PDF and the target material.</p></div>' + render_template("contact-form", **labels) + '</div></div></section>'


def generate_site():
    return generate()


def catalog():
    """Render the historical XUYI catalog fixture used by regression audits.

    This is deliberately kept in the archived compatibility package.  The
    production mould catalog is rendered by ``leya_renderer`` and never calls
    this helper.
    """
    from legacy import site_renderer as site
    return '<main class="catalog">' + ''.join(site.product_card(item) for item in site.SERIES.values()) + '</main>'


if __name__ == "__main__":
    raise SystemExit("build.py is a legacy import surface; run scripts/release/build_release.py instead")








