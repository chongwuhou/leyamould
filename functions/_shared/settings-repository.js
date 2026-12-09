/** D1 persistence for site settings and publish revision. */
import { ensureLeyaSystemSchema } from "./leya-system.js";
export async function loadSiteSetting(db, key, fallback) {
  await ensureLeyaSystemSchema(db);
  await db.prepare(`CREATE TABLE IF NOT EXISTS site_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
  )`).run();
  const row = await db.prepare("SELECT value,updated_at FROM site_state WHERE key=?").bind(key).first();
  if (!row?.value) return { value: fallback, updatedAt: "" };
  try { return { value: JSON.parse(row.value), updatedAt: row.updated_at || "" }; }
  catch { return { value: fallback, updatedAt: row.updated_at || "" }; }
}

export async function saveSiteSetting(db, key, value, options = {}) {
  await ensureLeyaSystemSchema(db);
  const next = JSON.stringify(value);
  await db.prepare(`INSERT INTO site_state(key,value,updated_at) VALUES(?,?,CURRENT_TIMESTAMP)
    ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=CURRENT_TIMESTAMP`).bind(key, next).run();
}

// Match the snapshot reader's decimal syntax (including surrounding JS whitespace).
const revisionText = "trim(site_state.value,char(9,10,11,12,13,32,160,5760,8192,8193,8194,8195,8196,8197,8198,8199,8200,8201,8202,8232,8233,8239,8287,12288,65279))";

export async function bumpPublishRevision(db, { statements = [] } = {}) {
  await ensureLeyaSystemSchema(db);
  // Allocate inside the write, not in a prior SELECT. Only a missing row starts
  // at 1; invalid existing data must abort the entire batch, including owner writes.
  const revision = db.prepare(`INSERT INTO site_state(key,value,updated_at)
    VALUES('publish_revision','1',CURRENT_TIMESTAMP)
    ON CONFLICT(key) DO UPDATE SET value=CASE
      WHEN ${revisionText}<>'' AND instr(site_state.value,char(0))=0
       AND ${revisionText} NOT GLOB '*[^0-9]*'
       AND CAST(${revisionText} AS INTEGER)<9007199254740991
      THEN CAST(${revisionText} AS INTEGER)+1
      ELSE NULL END, updated_at=CURRENT_TIMESTAMP
    RETURNING value`);
  const requested = db.prepare(`INSERT INTO site_state(key,value,updated_at)
    VALUES('publish_requested_at',strftime('%Y-%m-%dT%H:%M:%fZ','now'),CURRENT_TIMESTAMP)
    ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=CURRENT_TIMESTAMP
    RETURNING value`);
  const results = await db.batch([...statements, revision, requested]);
  return { revision: Number(results[statements.length].results[0].value),
    requestedAt: results[statements.length + 1].results[0].value };
}
