/** Form storage schema and fail-closed inquiry readiness. */
const clean = (value, max = 4000) => String(value ?? "").replace(/\0/g, "").trim().slice(0, max);
const headerSafe = (value, max = 300) => clean(value, max).replace(/[\r\n]+/g, " ");
const emailRe = /^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/;
export const FORM_SCHEMA = [
  `CREATE TABLE IF NOT EXISTS form_submissions (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new','read','replied','spam')),
    source TEXT NOT NULL DEFAULT '',
    page_url TEXT NOT NULL DEFAULT '',
    locale TEXT NOT NULL DEFAULT 'en',
    name TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    company TEXT NOT NULL DEFAULT '',
    brand TEXT NOT NULL DEFAULT '',
    reference TEXT NOT NULL DEFAULT '',
    requirements TEXT NOT NULL DEFAULT '',
    equipment TEXT NOT NULL DEFAULT '',
    fields_json TEXT NOT NULL DEFAULT '{}',
    ip TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT '',
    smtp_status TEXT NOT NULL DEFAULT 'pending',
    smtp_error TEXT NOT NULL DEFAULT '',
    smtp_sent_at TEXT
  )`,
  "CREATE INDEX IF NOT EXISTS idx_form_submissions_created ON form_submissions(created_at DESC)",
  "CREATE INDEX IF NOT EXISTS idx_form_submissions_status ON form_submissions(status, created_at DESC)",
  "CREATE INDEX IF NOT EXISTS idx_form_submissions_email ON form_submissions(email)",
  "CREATE INDEX IF NOT EXISTS idx_form_submissions_ip ON form_submissions(ip, created_at DESC)",
  `CREATE TABLE IF NOT EXISTS form_smtp_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    enabled INTEGER NOT NULL DEFAULT 0 CHECK (enabled IN (0,1)),
    host TEXT NOT NULL DEFAULT '',
    port INTEGER NOT NULL DEFAULT 465,
    security TEXT NOT NULL DEFAULT 'ssl' CHECK (security IN ('ssl','starttls','none')),
    username TEXT NOT NULL DEFAULT '',
    password_ciphertext TEXT NOT NULL DEFAULT '',
    from_name TEXT NOT NULL DEFAULT '',
    from_email TEXT NOT NULL DEFAULT '',
    to_emails TEXT NOT NULL DEFAULT '',
    reply_to_mode TEXT NOT NULL DEFAULT 'visitor' CHECK (reply_to_mode IN ('visitor','from')),
    subject_template TEXT NOT NULL DEFAULT 'Website inquiry: {{reference}} {{name}}',
    smtp_verified_at TEXT,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
  )`
];

export async function ensureFormSchema(db) {
  for (const sql of FORM_SCHEMA) await db.prepare(sql).run();
  const columns = await db.prepare("PRAGMA table_info(form_submissions)").all();
  const existing = new Set((columns.results || []).map((row) => row.name));
  const additions = [
    ["region", "TEXT NOT NULL DEFAULT ''"],
    ["assigned_contact_id", "TEXT NOT NULL DEFAULT ''"],
    ["assigned_contact_name", "TEXT NOT NULL DEFAULT ''"],
    ["assigned_contact_email", "TEXT NOT NULL DEFAULT ''"]
  ];
  for (const [name, definition] of additions) {
    if (!existing.has(name)) await db.prepare("ALTER TABLE form_submissions ADD COLUMN " + name + " " + definition).run();
  }
  const smtpColumns = await db.prepare("PRAGMA table_info(form_smtp_settings)").all();
  if (!(smtpColumns.results || []).some((row) => row.name === "smtp_verified_at")) {
    await db.prepare("ALTER TABLE form_smtp_settings ADD COLUMN smtp_verified_at TEXT").run();
  }
  await db.prepare(`INSERT INTO form_smtp_settings(id) VALUES(1) ON CONFLICT(id) DO NOTHING`).run();
}

// Share one fail-closed readiness rule between public UI and POST handler.
// A successful SMTP test is required; a saved but untested SMTP configuration
// must never silently swallow genuine customer enquiries.
export async function isInquiryFormReady(db, env) {
  if (!db) return false;
  try {
    const row = await db.prepare(`SELECT enabled, host, username, password_ciphertext,
      from_email, to_emails, smtp_verified_at FROM form_smtp_settings WHERE id=1`).first();
    return Boolean(row?.enabled && row?.host && row?.from_email && row?.to_emails &&
      row?.smtp_verified_at && (!row?.username || (row?.password_ciphertext && env?.FORM_SETTINGS_KEY)));
  } catch { return false; }
}
export { clean, headerSafe, emailRe };


