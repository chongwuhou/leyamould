"""Generated Python view of the LEYA D1 compatibility table manifest.

DO NOT EDIT: update data/d1-table-manifest.json and regenerate.
"""
from __future__ import annotations

TABLES = {
    'translationSources': 'xuyi_translation_sources',
    'translationOverrides': 'xuyi_translation_overrides',
    'translationJobs': 'translation_jobs',
    'blogPosts': 'xuyi_blog_posts',
    'blogDrafts': 'xuyi_blog_drafts',
    'blogSchedule': 'xuyi_blog_schedule',
    'blogLocaleSchedule': 'xuyi_blog_locale_schedule',
    'pageContent': 'xuyi_page_content',
    'productContent': 'xuyi_product_content',
    'productSeo': 'xuyi_product_seo',
    'productReviews': 'xuyi_product_reviews',
    'mediaAlt': 'xuyi_media_alt',
    'reviewLedger': 'xuyi_review_publication_ledger',
    'reviewLedgerV2': 'xuyi_review_publication_ledger_v2',
    'publishTasks': 'xuyi_publish_tasks',
    'publishRuns': 'xuyi_publish_runs'
}
LEGACY_D1_TABLES = TABLES

__all__ = ["TABLES", "LEGACY_D1_TABLES"]
