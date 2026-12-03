/** Contact routing and external contact validation. */
import { clean, emailRe, e164Re, normalizeLocaleCode } from "./settings-primitives.js";
export function defaultContactConfig(brandConfig = {}) {
  const contact = brandConfig?.contact || {};
  return {
    schemaVersion: 1,
    contacts: [{
      id: "default-sales",
      name: "Sales Team",
      title: "International Sales",
      email: clean(contact.email, 320) || "amyhu@leyamould.com",
      phoneDisplay: clean(contact.phoneDisplay, 80),
      phoneE164: clean(contact.phoneE164, 40) || "+8613606727715",
      whatsappUrl: clean(contact.whatsappShortUrl || contact.whatsappUrl, 1000) || "https://wa.me/8613606727715",
      avatarUrl: "",
      locales: [],
      regions: [],
      sortOrder: 10,
      enabled: true,
      isDefault: true
    }]
  };
}

export function normalizeContactConfig(input, brandConfig = {}) {
  const raw = input && typeof input === "object" ? input : {};
  const source = Array.isArray(raw.contacts) && raw.contacts.length ? raw.contacts : defaultContactConfig(brandConfig).contacts;
  const ids = new Set();
  const contacts = source.slice(0, 50).map((item, index) => {
    const id = clean(item?.id, 80).toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-|-$/g, "");
    if (!id) throw new Error("Contact ID is required");
    if (ids.has(id)) throw new Error("Duplicate contact ID: " + id);
    ids.add(id);
    const email = clean(item?.email, 320);
    if (email && !emailRe.test(email)) throw new Error("Invalid contact email: " + id);
    const phoneE164 = clean(item?.phoneE164, 40);
    if (phoneE164 && !e164Re.test(phoneE164)) throw new Error("Invalid E.164 phone for contact: " + id);
    const whatsappUrl = clean(item?.whatsappUrl, 1000);
    if (whatsappUrl && !/^https:\/\//i.test(whatsappUrl)) throw new Error("WhatsApp URL must use HTTPS: " + id);
    const avatarUrl = clean(item?.avatarUrl, 1000);
    if (avatarUrl && !avatarUrl.startsWith("/") && !/^https:\/\//i.test(avatarUrl)) throw new Error("Avatar must be a site path or HTTPS URL: " + id);
    const locales = [...new Set((Array.isArray(item?.locales) ? item.locales : []).map((x) => normalizeLocaleCode(x)))];
    const regions = [...new Set((Array.isArray(item?.regions) ? item.regions : []).map((x) => clean(x, 80).toLowerCase()).filter(Boolean))];
    return {
      id,
      name: clean(item?.name, 160) || "Sales",
      title: clean(item?.title, 160),
      email,
      phoneDisplay: clean(item?.phoneDisplay, 80),
      phoneE164,
      whatsappUrl,
      avatarUrl,
      locales,
      regions,
      sortOrder: Number.isFinite(Number(item?.sortOrder)) ? Number(item.sortOrder) : (index + 1) * 10,
      enabled: item?.enabled !== false,
      isDefault: Boolean(item?.isDefault)
    };
  }).sort((a, b) => a.sortOrder - b.sortOrder || a.id.localeCompare(b.id));
  const enabled = contacts.filter((item) => item.enabled);
  if (!enabled.length) throw new Error("At least one external contact must be enabled");
  if (!enabled.some((item) => item.isDefault)) enabled[0].isDefault = true;
  let foundDefault = false;
  for (const item of contacts) {
    if (item.enabled && item.isDefault && !foundDefault) foundDefault = true;
    else if (item.isDefault) item.isDefault = false;
  }
  return { schemaVersion: 1, contacts };
}

export function selectExternalContact(config, { locale = "", region = "" } = {}) {
  const normalized = normalizeContactConfig(config);
  const candidates = normalized.contacts.filter((item) => item.enabled);
  const localeKey = clean(locale, 40).toLowerCase();
  const baseLocale = localeKey.split("-")[0];
  const regionKey = clean(region, 80).toLowerCase();
  const score = (item) => {
    let value = item.isDefault ? 1 : 0;
    if (localeKey && item.locales.includes(localeKey)) value += 100;
    else if (baseLocale && item.locales.some((code) => code.split("-")[0] === baseLocale)) value += 70;
    if (regionKey && item.regions.includes(regionKey)) value += 120;
    if (!item.locales.length && !item.regions.length) value += 5;
    return value;
  };
  return [...candidates].sort((a, b) => score(b) - score(a) || a.sortOrder - b.sortOrder)[0] || null;
}


