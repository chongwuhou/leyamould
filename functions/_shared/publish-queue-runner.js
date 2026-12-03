// Queue claiming and quota accounting. Automatic publication is disabled by
// contract; these exports are retained for authenticated queue diagnostics.
export {
  AUTOMATIC_PUBLICATION_ENABLED,
  localClock,
  taskPublishedToday,
  dailyRemaining,
  claimDuePublishTasks,
  finishPublishRun,
} from "./publish-queue-engine.js";
