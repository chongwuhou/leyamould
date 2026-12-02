/** Cloudflare SMTP transport and inquiry notification delivery. */
import { connect } from "cloudflare:sockets";
import { clean, headerSafe, emailRe } from "./form-schema.js";
import { bytesToBase64, loadSmtpSettings, parseEmails } from "./form-crypto.js";
const encoder = new TextEncoder();
const decoder = new TextDecoder();
function withTimeout(promise, ms, label) {
  let timer;
  return Promise.race([
    promise,
    new Promise((_, reject) => { timer = setTimeout(() => reject(new Error(label + " timeout")), ms); })
  ]).finally(() => clearTimeout(timer));
}

class SmtpChannel {
  constructor(socket) {
    this.socket = socket;
    this.reader = socket.readable.getReader();
    this.writer = socket.writable.getWriter();
    this.buffer = "";
  }
  release() {
    try { this.reader.releaseLock(); } catch {}
    try { this.writer.releaseLock(); } catch {}
  }
  async sendRaw(text) {
    await withTimeout(this.writer.write(encoder.encode(text)), 12000, "SMTP write");
  }
  async response() {
    const lines = [];
    for (;;) {
      let idx;
      while ((idx = this.buffer.indexOf("\r\n")) >= 0) {
        const line = this.buffer.slice(0, idx);
        this.buffer = this.buffer.slice(idx + 2);
        lines.push(line);
        if (/^\d{3} /.test(line)) {
          return { code: Number(line.slice(0, 3)), text: lines.join("\n") };
        }
      }
      const chunk = await withTimeout(this.reader.read(), 12000, "SMTP read");
      if (chunk.done) throw new Error("SMTP connection closed");
      this.buffer += decoder.decode(chunk.value, { stream: true });
      if (this.buffer.length > 65536) throw new Error("SMTP response too large");
    }
  }
  async command(line, expected) {
    await this.sendRaw(line + "\r\n");
    const result = await this.response();
    if (!expected.includes(result.code)) throw new Error("SMTP " + result.code + ": " + result.text.slice(-800));
    return result;
  }
}

function b64Utf8(value) {
  return bytesToBase64(encoder.encode(String(value ?? "")));
}

function encodeSubject(value) {
  const subject = headerSafe(value, 500);
  return /^[\x20-\x7E]*$/.test(subject) ? subject : "=?UTF-8?B?" + b64Utf8(subject) + "?=";
}

function fillTemplate(template, submission) {
  const values = {
    reference: submission.reference || "",
    brand: submission.brand || "",
    name: submission.name || "",
    email: submission.email || "",
    page: submission.page_url || submission.pageUrl || ""
  };
  return headerSafe(String(template || "").replace(/\{\{(reference|brand|name|email|page)\}\}/g, (_, key) => values[key]), 500);
}

function notificationBody(submission) {
  return [
    "New website inquiry",
    "",
    "ID: " + clean(submission.id, 100),
    "Time: " + clean(submission.created_at || new Date().toISOString(), 100),
    "Name: " + clean(submission.name, 500),
    "Email: " + clean(submission.email, 500),
    "Phone / WhatsApp: " + clean(submission.phone, 500),
    "Company: " + clean(submission.company, 500),
    "Brand: " + clean(submission.brand, 500),
    "Reference: " + clean(submission.reference, 500),
    "Equipment / application: " + clean(submission.equipment, 1500),
    "",
    "Requirements:",
    clean(submission.requirements, 8000),
    "",
    "Page: " + clean(submission.page_url || submission.pageUrl, 1500),
    "Locale: " + clean(submission.locale, 30),
    "Region: " + clean(submission.region, 120),
    "Assigned contact: " + clean(submission.assigned_contact_name, 300) +
      (submission.assigned_contact_email ? " <" + clean(submission.assigned_contact_email, 320) + ">" : ""),
    "Source: " + clean(submission.source, 200)
  ].join("\r\n");
}

export async function sendSmtp(settings, submission) {
  if (!settings.enabled) return { sent: false, disabled: true };
  const recipients = [...new Set([
    ...parseEmails(settings.toEmails),
    ...(emailRe.test(clean(submission.assigned_contact_email, 320)) ? [clean(submission.assigned_contact_email, 320)] : [])
  ])].slice(0, 20);
  if (!recipients.length) throw new Error("No valid SMTP recipients configured");
  if (settings.port === 25) throw new Error("SMTP port 25 is blocked by Cloudflare Workers");

  let socket = connect(
    { hostname: settings.host, port: settings.port },
    { secureTransport: settings.security === "ssl" ? "on" : settings.security === "starttls" ? "starttls" : "off", allowHalfOpen: true }
  );
  await withTimeout(socket.opened, 12000, "SMTP connect");
  let channel = new SmtpChannel(socket);
  try {
    const greeting = await channel.response();
    if (greeting.code !== 220) throw new Error("SMTP greeting rejected: " + greeting.text);
    const ehloDomain = (settings.fromEmail.split("@")[1] || "localhost").replace(/[^A-Za-z0-9.-]/g, "") || "localhost";
    let ehlo = await channel.command("EHLO " + ehloDomain, [250]);

    if (settings.security === "starttls") {
      await channel.command("STARTTLS", [220]);
      channel.release();
      socket = socket.startTls();
      await withTimeout(socket.opened, 12000, "SMTP TLS");
      channel = new SmtpChannel(socket);
      ehlo = await channel.command("EHLO " + ehloDomain, [250]);
    }

    if (settings.username) {
      const password = settings.password || "";
      const caps = ehlo.text.toUpperCase();
      if (caps.includes("AUTH PLAIN")) {
        await channel.command("AUTH PLAIN " + b64Utf8("\0" + settings.username + "\0" + password), [235]);
      } else if (caps.includes("AUTH LOGIN")) {
        await channel.command("AUTH LOGIN", [334]);
        await channel.command(b64Utf8(settings.username), [334]);
        await channel.command(b64Utf8(password), [235]);
      } else {
        throw new Error("SMTP server did not advertise AUTH PLAIN or LOGIN");
      }
    }

    const from = settings.fromEmail;
    await channel.command("MAIL FROM:<" + from + ">", [250]);
    for (const recipient of recipients) await channel.command("RCPT TO:<" + recipient + ">", [250, 251]);
    await channel.command("DATA", [354]);

    const subject = fillTemplate(settings.subjectTemplate, submission) || "Website inquiry";
    const replyTo = settings.replyToMode === "visitor" && emailRe.test(clean(submission.email, 320))
      ? clean(submission.email, 320)
      : settings.fromEmail;
    const domain = settings.fromEmail.split("@")[1] || ehloDomain;
    const headers = [
      "Date: " + new Date().toUTCString(),
      "Message-ID: <" + crypto.randomUUID() + "@" + domain + ">",
      "From: " + headerSafe(settings.fromName) + " <" + settings.fromEmail + ">",
      "To: " + recipients.join(", "),
      "Reply-To: " + replyTo,
      "Subject: " + encodeSubject(subject),
      "MIME-Version: 1.0",
      "Content-Type: text/plain; charset=UTF-8",
      "Content-Transfer-Encoding: 8bit"
    ].join("\r\n");
    const body = notificationBody(submission).replace(/(^|\r\n)\./g, "$1..");
    await channel.sendRaw(headers + "\r\n\r\n" + body + "\r\n.\r\n");
    const accepted = await channel.response();
    if (accepted.code !== 250) throw new Error("SMTP message rejected: " + accepted.text);
    try { await channel.command("QUIT", [221]); } catch {}
    return { sent: true, recipients: recipients.length };
  } finally {
    try { channel.release(); } catch {}
    try { await socket.close(); } catch {}
  }
}

export async function sendSubmissionNotification(db, env, submission) {
  try {
    const settings = await loadSmtpSettings(db, env, true);
    if (!settings.enabled) {
      await db.prepare("UPDATE form_submissions SET smtp_status='disabled',updated_at=CURRENT_TIMESTAMP WHERE id=?").bind(submission.id).run();
      return { disabled: true };
    }
    const result = await sendSmtp(settings, submission);
    await db.prepare(`UPDATE form_submissions SET smtp_status='sent',smtp_error='',smtp_sent_at=CURRENT_TIMESTAMP,updated_at=CURRENT_TIMESTAMP WHERE id=?`).bind(submission.id).run();
    return result;
  } catch (error) {
    const message = clean(error?.message || error, 2000);
    await db.prepare(`UPDATE form_submissions SET smtp_status='failed',smtp_error=?,updated_at=CURRENT_TIMESTAMP WHERE id=?`).bind(message, submission.id).run();
    throw error;
  }
}


