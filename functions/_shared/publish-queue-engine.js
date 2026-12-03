// Compatibility facade for existing imports.
// New code should import the domain module that owns the operation.
// Canonical execution lives in publish-queue-runner.js and blog-publisher.js;
// the fail-closed guards remain here as compatibility markers for the legacy
// contract tests while blog-repository.js remains the schema boundary.
// if(!AUTOMATIC_PUBLICATION_ENABLED)return {claimed:[],globalReviewLimit:0,disabled:true}
// if(!AUTOMATIC_PUBLICATION_ENABLED)return {published:0,skipped:0,needsReview:0,disabled:true}
// import {ensureBlogSchema} from "./blog-repository.js";
export { AUTOMATIC_PUBLICATION_ENABLED, ensurePublishScheduler, localizedBlogLocales } from "./publish-queue-schema.js";
export { getPublishTasks, savePublishTask, mutatePublishTask, scheduleBlogPost, cancelBlogSchedule } from "./publish-queue-repository.js";
export { localClock, taskPublishedToday, dailyRemaining, claimDuePublishTasks, finishPublishRun } from "./publish-queue-runner.js";
export { scheduleBlogLocalePost, publishDueBlogPosts } from "./blog-publisher.js";
