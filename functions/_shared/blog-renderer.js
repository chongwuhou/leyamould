// Compatibility facade for the canonical Blog modules.
// Keep this stable public surface while ownership is explicit:
//   blog-content.js -> article body, evidence and editable fields
//   blog-cards.js   -> listing cards and D1 order reconciliation
//   blog-page.js    -> document metadata and main-region composition
//   blog-repository.js -> D1 persistence and normalization
export {ensureBlogSchema,normalizeBlogPost,listBlogPosts,findBlogPost,findEditableBlogPost} from "./blog-repository.js";
export {
  esc,
  actualPublishedDate,
  contentModifiedDate,
  reviewedBlogParagraphNote,
  reviewedBlogRelatedAtEnd,
  renderDepthEvidence,
  renderBuyerDecisionTable,
  renderEditableParagraph,
  blogHtml
} from "./blog-content.js";
export {blogCard,sortLocalizedBlogIndexByD1Order} from "./blog-cards.js";
export {composePage} from "./blog-page.js";

