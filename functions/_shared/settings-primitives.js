/** Shared validation primitives for site settings domains. */
const clean = (value, max = 4000) => String(value ?? "").replace(/\0/g, "").trim().slice(0, max);
const emailRe = /^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/;
const bcp47Re = /^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$/;
const slugRe = /^[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?$/;
const e164Re = /^\+[1-9]\d{6,15}$/;

const BUILTIN_LANGUAGES = [
  ["en", "English", "English", "", 10],
  ["es", "Spanish", "Español", "es", 20]
];
function normalizeLocaleCode(value) {
  const code = clean(value, 40).replaceAll("_", "-").toLowerCase();
  if (!bcp47Re.test(code)) throw new Error("Invalid BCP47 language code: " + code);
  return code;
}
export { clean, emailRe, bcp47Re, slugRe, e164Re, normalizeLocaleCode, BUILTIN_LANGUAGES };


