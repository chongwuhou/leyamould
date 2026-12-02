// Legacy compatibility facade. Runtime code imports blog-renderer.js directly.
// Keep this filename read-only for historical integrations and tests.
export {
  esc,
  renderEditableParagraph,
  reviewedBlogParagraphNote,
  reviewedBlogRelatedAtEnd,
  renderDepthEvidence,
  renderBuyerDecisionTable,
  blogHtml,
  sortLocalizedBlogIndexByD1Order,
  blogCard,
  composePage,
} from "./blog-renderer.js";
export {normalizeBlogPost,ensureBlogSchema,listBlogPosts,findBlogPost,findEditableBlogPost} from "./blog-repository.js";
