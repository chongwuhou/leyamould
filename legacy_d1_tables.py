"""Single Python view of the historical LEYA D1 table identifiers.

The physical ``xuyi_*`` names are retained for database compatibility.  New
Python code imports this mapping instead of embedding those identifiers in
release metadata or renderer logic.  The JavaScript runtime counterpart is
``functions/_shared/table-names.js``.
"""
from __future__ import annotations

LEGACY_D1_TABLES = {
    "translationSources": "xuyi_translation_sources",
    "translationOverrides": "xuyi_translation_overrides",
    "translationJobs": "translation_jobs",
    "blogPosts": "xuyi_blog_posts",
    "blogDrafts": "xuyi_blog_drafts",
    "blogSchedule": "xuyi_blog_schedule",
    "blogLocaleSchedule": "xuyi_blog_locale_schedule",
    "pageContent": "xuyi_page_content",
    "productContent": "xuyi_product_content",
    "productSeo": "xuyi_product_seo",
    "productReviews": "xuyi_product_reviews",
    "mediaAlt": "xuyi_media_alt",
    "reviewLedger": "xuyi_review_publication_ledger",
    "reviewLedgerV2": "xuyi_review_publication_ledger_v2",
    "publishTasks": "xuyi_publish_tasks",
    "publishRuns": "xuyi_publish_runs",
}

__all__ = ["LEGACY_D1_TABLES"]
