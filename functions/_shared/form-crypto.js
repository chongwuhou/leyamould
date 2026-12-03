/** SMTP setting encryption and validation. */
import { clean, headerSafe, emailRe, ensureFormSchema } from "./form-schema.js";
const settingsEncoder = new TextEncoder();
const settingsDecoder = new TextDecoder();
function bytesToBase64(bytes) {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  }
  return btoa(binary);
}

function base64ToBytes(value) {
  const binary = atob(value);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return bytes;
}

async function settingsKey(env) {
  const secret = clean(env.FORM_SETTINGS_KEY, 1000);
  if (!secret) throw new Error("FORM_SETTINGS_KEY is not configured");
  const digest = await crypto.subtle.digest("SHA-256", settingsEncoder.encode(secret));
  return crypto.subtle.importKey("raw", digest, "AES-GCM", false, ["encrypt", "decrypt"]);
}

export async function encryptSetting(value, env) {
  if (!value) return "";
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await settingsKey(env);
  const cipher = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, settingsEncoder.encode(value)));
  const packed = new Uint8Array(iv.length + cipher.length);
  packed.set(iv, 0);
  packed.set(cipher, iv.length);
  return bytesToBase64(packed);
}

export async function decryptSetting(value, env) {
  if (!value) return "";
  const packed = base64ToBytes(value);
  if (packed.length < 29) throw new Error("Stored SMTP password is invalid");
  const key = await settingsKey(env);
  const plain = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: packed.subarray(0, 12) },
    key,
    packed.subarray(12)
  );
  return settingsDecoder.decode(plain);
}

export async function loadSmtpSettings(db, env, includePassword = false) {
  await ensureFormSchema(db);
  const brandStored = { config: { email: { defaultFromName: "LEYA MOULD" } } };
  const brandDefaultFromName = brandStored?.config?.email?.defaultFromName || "Website";
  const row = await db.prepare("SELECT * FROM form_smtp_settings WHERE id=1").first();
  const settings = {
    enabled: Boolean(row?.enabled),
    host: clean(row?.host, 255),
    port: Number(row?.port || 465),
    security: clean(row?.security, 20) || "ssl",
    username: clean(row?.username, 255),
    passwordConfigured: Boolean(row?.password_ciphertext),
    verifiedAt: row?.smtp_verified_at || "",
    fromName: clean(row?.from_name, 160) || brandDefaultFromName,
    fromEmail: clean(row?.from_email, 320),
    toEmails: clean(row?.to_emails, 2000),
    replyToMode: clean(row?.reply_to_mode, 20) || "visitor",
    subjectTemplate: clean(row?.subject_template, 500) || "Website inquiry: {{reference}} {{name}}",
    updatedAt: row?.updated_at || ""
  };
  if (includePassword && row?.password_ciphertext) settings.password = await decryptSetting(row.password_ciphertext, env);
  return settings;
}

export function validateSmtpSettings(input, existing = {}) {
  const enabled = Boolean(input.enabled);
  const host = clean(input.host, 255);
  const port = Number(input.port || 465);
  const security = clean(input.security, 20) || "ssl";
  const username = clean(input.username, 255);
  const fromName = headerSafe(input.fromName || existing.fromName || "Website", 160);
  const fromEmail = clean(input.fromEmail, 320);
  const toEmails = clean(input.toEmails, 2000);
  const replyToMode = clean(input.replyToMode || "visitor", 20);
  const subjectTemplate = headerSafe(input.subjectTemplate || "Website inquiry: {{reference}} {{name}}", 500);
  if (host && !/^[A-Za-z0-9.-]+$/.test(host)) throw new Error("SMTP host is invalid");
  if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("SMTP port is invalid");
  if (port === 25) throw new Error("Cloudflare Workers cannot connect to SMTP port 25; use 465 or 587");
  if (!["ssl", "starttls", "none"].includes(security)) throw new Error("SMTP security must be ssl, starttls or none");
  if (!["visitor", "from"].includes(replyToMode)) throw new Error("Reply-To mode is invalid");
  const recipients = parseEmails(toEmails);
  if (fromEmail && !emailRe.test(fromEmail)) throw new Error("From email is invalid");
  if (enabled) {
    if (!host) throw new Error("SMTP host is required");
    if (!fromEmail) throw new Error("From email is required");
    if (!recipients.length) throw new Error("At least one notification recipient is required");
    if (username && !clean(input.password) && !existing.passwordConfigured) throw new Error("SMTP password is required");
  }
  return { enabled, host, port, security, username, fromName, fromEmail, toEmails, replyToMode, subjectTemplate };
}

export function parseEmails(value) {
  return String(value || "").split(/[;,\s]+/).map((x) => x.trim()).filter((x) => emailRe.test(x)).slice(0, 20);
}
export { bytesToBase64 };


