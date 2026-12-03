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

export async function bumpPublishRevision(db, options = {}) {
  await ensureLeyaSystemSchema(db);
  const row = await db.prepare("SELECT value FROM site_state WHERE key='publish_revision'").first();
  const revision = Number(row?.value || 0) + 1;
  const now = new Date().toISOString();
  await db.batch([
    db.prepare(`INSERT INTO site_state(key,value,updated_at) VALUES('publish_revision',?,CURRENT_TIMESTAMP)
      ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=CURRENT_TIMESTAMP`).bind(String(revision)),
    db.prepare(`INSERT INTO site_state(key,value,updated_at) VALUES('publish_requested_at',?,CURRENT_TIMESTAMP)
      ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=CURRENT_TIMESTAMP`).bind(now)
  ]);
  return { revision, requestedAt: now };
}


