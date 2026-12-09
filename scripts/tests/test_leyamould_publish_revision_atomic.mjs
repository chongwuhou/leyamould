import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { bumpPublishRevision } from "../../functions/_shared/settings-repository.js";
import { onRequestPost as saveBrand } from "../../functions/api/admin/brand-config.js";

// In-memory D1 adapter. Each batch is a single SQLite transaction; independent
// requests can interleave between awaited reads, writes and batches.
function fixture() {
  const sql = new DatabaseSync(":memory:");
  sql.exec("CREATE TABLE site_state (key TEXT PRIMARY KEY, value TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)");
  function prepared(query, params = []) {
    return {
      bind(...p) { return prepared(query, p); },
      async first() { return sql.prepare(query).get(...params) ?? null; },
      async run() { return {meta:sql.prepare(query).run(...params)}; },
      execute() { const st=sql.prepare(query); return st.columns().length
        ? {results:st.all(...params)} : {meta:st.run(...params),results:[]}; }
    };
  }
  return {sql, db:{prepare:prepared, async batch(stmts) {
    sql.exec("BEGIN");
    try { const result=stmts.map(s=>s.execute()); sql.exec("COMMIT");return result; }
    catch(err) {sql.exec("ROLLBACK");throw err;}
  }}};
}
const token="offline-admin";
const config=name=>({identity:{legalName:name,displayName:name},contact:{email:"owner@example.invalid",phoneE164:"+12025550123"},
  logos:{header:{src:"/test.svg"},footer:{src:"/test.svg"}}});
async function brand(db,name) {
  return saveBrand({env:{ADMIN_TOKEN:token,LEYA_DB:db},request:new Request("https://fixture.invalid/api/admin/brand-config",{
    method:"POST",headers:{authorization:"Bearer "+token,"content-type":"application/json"},
    body:JSON.stringify({config:config(name)})})});
}
const {db,sql}=fixture();
const read=key=>sql.prepare("SELECT value FROM site_state WHERE key=?").get(key)?.value;
const put=(key,value)=>sql.prepare("INSERT INTO site_state(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value").run(key,value);
try {
  let r=await bumpPublishRevision(db);
  assert.equal(r.revision,1,"missing revision bootstraps at one");
  assert.equal(r.requestedAt,read("publish_requested_at"));
  put("publish_revision","55");
  const eight=await Promise.all(Array.from({length:8},()=>bumpPublishRevision(db)));
  assert.deepEqual(eight.map(x=>x.revision).sort((a,b)=>a-b),[56,57,58,59,60,61,62,63],"distinct per-request revisions");
  assert.equal(read("publish_revision"),"63");
  put("publish_revision","0");assert.equal((await bumpPublishRevision(db)).revision,1);
  put("publish_revision"," 0055 ");assert.equal((await bumpPublishRevision(db)).revision,56);
  const brandResult=await brand(db,"Reviewed Brand");
  assert.equal(brandResult.status,200);
  const success=await brandResult.json();assert.equal(success.revision,57);assert.equal(success.requestedAt,read("publish_requested_at"));
  const originalBrand=read("brand_config");assert.equal(JSON.parse(originalBrand).identity.legalName,"Reviewed Brand");
  for(const invalid of [""," ","n/a","1.5","-1","5e1","55x","55\u0000x","9007199254740991","9007199254740992"]) {
    if (invalid.includes("\0")) {
      // Node 22 can truncate NUL-bearing TEXT on retrieval. Seed and compare
      // SQLite bytes directly so the fixture means the same on Node 22 and 24.
      sql.exec("UPDATE site_state SET value=CAST(X'35350078' AS TEXT) WHERE key='publish_revision'");
    } else put("publish_revision",invalid);
    const rawRevision = () => sql.prepare("SELECT hex(value) AS bytes FROM site_state WHERE key='publish_revision'").get().bytes;
    const expectedBytes = Buffer.from(invalid).toString("hex").toUpperCase();
    assert.equal(rawRevision(),expectedBytes);
    put("publish_requested_at","owner-original-time");
    await assert.rejects(()=>bumpPublishRevision(db));
    assert.notEqual((await brand(db,"Uncommitted Brand")).status,200,JSON.stringify(invalid));
    assert.equal(rawRevision(),expectedBytes);assert.equal(read("publish_requested_at"),"owner-original-time");
    assert.equal(read("brand_config"),originalBrand,"brand must roll back with the revision");
  }
  put("publish_revision","9007199254740990");
  assert.equal((await bumpPublishRevision(db)).revision,Number.MAX_SAFE_INTEGER);
  // A late D1 failure must also roll back BOTH the allocated revision and the brand.
  put("publish_revision","71");put("publish_requested_at","before-failure");
  sql.exec("CREATE TRIGGER fail_ts BEFORE UPDATE ON site_state WHEN OLD.key='publish_requested_at' BEGIN SELECT RAISE(ABORT,'test'); END");
  assert.notEqual((await brand(db,"Rolled Back")).status,200);
  assert.deepEqual([read("publish_revision"),read("publish_requested_at"),read("brand_config")],["71","before-failure",originalBrand]);
} finally {sql.close();}
console.log("LEYA_PUBLISH_REVISION_ATOMIC_OK 8 concurrent requests, fresh and zero, 10 invalid/exhausted, brand + timestamp rollback");
