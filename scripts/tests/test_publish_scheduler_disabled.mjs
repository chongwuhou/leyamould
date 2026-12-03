import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

const source=readFileSync(new URL("../../functions/_shared/publish-queue-runtime.js",import.meta.url),"utf8");
const schema=readFileSync(new URL("../../functions/_shared/publish-queue-schema.js",import.meta.url),"utf8");
const engine=readFileSync(new URL("../../functions/_shared/publish-queue-engine.js",import.meta.url),"utf8");
assert.match(schema,/export const AUTOMATIC_PUBLICATION_ENABLED=false/);
assert.match(source,/publish-queue-schema\.js/);
assert.match(engine,/if\(!AUTOMATIC_PUBLICATION_ENABLED\)return \{claimed:\[\],globalReviewLimit:0,disabled:true\}/);
assert.match(engine,/if\(!AUTOMATIC_PUBLICATION_ENABLED\)return \{published:0,skipped:0,needsReview:0,disabled:true\}/);
console.log("LEYA_AUTOMATIC_PUBLICATION_DISABLED");


