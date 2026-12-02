// D1 compatibility names. These are legacy-compatible identifiers, not a
// second data source. New shared modules import TABLES instead of repeating
// xuyi_* strings across SQL statements.
export const TABLES=Object.freeze({
 translationSources:"xuyi_translation_sources",
 translationOverrides:"xuyi_translation_overrides",
 translationJobs:"translation_jobs",
 blogPosts:"xuyi_blog_posts",
 blogDrafts:"xuyi_blog_drafts",
 blogSchedule:"xuyi_blog_schedule",
 blogLocaleSchedule:"xuyi_blog_locale_schedule",
 productContent:"xuyi_product_content",
 productSeo:"xuyi_product_seo",
 productReviews:"xuyi_product_reviews",
 mediaAlt:"xuyi_media_alt",
 reviewLedger:"xuyi_review_publication_ledger",
 reviewLedgerV2:"xuyi_review_publication_ledger_v2",
 publishTasks:"xuyi_publish_tasks",
 publishRuns:"xuyi_publish_runs"
});

