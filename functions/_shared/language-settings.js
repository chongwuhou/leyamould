/** Language registry normalization and D1 access. */
import { clean, bcp47Re, slugRe, normalizeLocaleCode, BUILTIN_LANGUAGES } from "./settings-primitives.js";
import { loadSiteSetting } from "./settings-repository.js";
export function defaultLanguageConfig() {
  return {
    schemaVersion: 1,
    sourceLocale: "en",
    defaultLocale: "en",
    languages: BUILTIN_LANGUAGES.map(([code, displayName, nativeName, pathPrefix, sortOrder]) => ({
      code,
      displayName,
      nativeName,
      pathPrefix,
      enabled: true,
      publishReady: true,
      sortOrder,
      uiText: {}
    }))
  };
}
export function normalizeLanguageConfig(input) {
  const raw = input && typeof input === "object" ? input : {};
  const source = Array.isArray(raw.languages) && raw.languages.length ? raw.languages : defaultLanguageConfig().languages;
  const seenCodes = new Set();
  const seenPrefixes = new Set();
  const languages = source.slice(0, 30).map((item, index) => {
    const code = normalizeLocaleCode(item?.code);
    if (seenCodes.has(code)) throw new Error("Duplicate language code: " + code);
    seenCodes.add(code);
    let pathPrefix = clean(item?.pathPrefix, 32).toLowerCase().replace(/^\/+|\/+$/g, "");
    if (pathPrefix && !slugRe.test(pathPrefix)) throw new Error("Invalid language URL prefix: " + pathPrefix);
    if (pathPrefix) {
      if (seenPrefixes.has(pathPrefix)) throw new Error("Duplicate language URL prefix: " + pathPrefix);
      seenPrefixes.add(pathPrefix);
    }
    const uiText = item?.uiText && typeof item.uiText === "object" && !Array.isArray(item.uiText) ? item.uiText : {};
    return {
      code,
      displayName: clean(item?.displayName, 120) || code,
      nativeName: clean(item?.nativeName, 120) || clean(item?.displayName, 120) || code,
      pathPrefix,
      enabled: item?.enabled !== false,
      publishReady: item?.publishReady !== false,
      sortOrder: Number.isFinite(Number(item?.sortOrder)) ? Number(item.sortOrder) : (index + 1) * 10,
      uiText
    };
  }).sort((a, b) => a.sortOrder - b.sortOrder || a.code.localeCompare(b.code));
  if (!languages.length) throw new Error("At least one language is required");
  const defaultLocale = normalizeLocaleCode(raw.defaultLocale || "en");
  const sourceLocale = normalizeLocaleCode(raw.sourceLocale || defaultLocale);
  const defaultItem = languages.find((item) => item.code === defaultLocale);
  if (!defaultItem) throw new Error("Default language is not in the language list");
  if (!defaultItem.enabled || !defaultItem.publishReady) throw new Error("Default language must be enabled and publish-ready");
  if (!languages.some((item) => item.code === sourceLocale)) throw new Error("Source language is not in the language list");
  defaultItem.pathPrefix = "";
  for (const item of languages) {
    if (item.code !== defaultLocale && !item.pathPrefix) item.pathPrefix = item.code.toLowerCase();
  }
  return { schemaVersion: 1, sourceLocale, defaultLocale, languages };
}

export function publicLanguages(config) {
  const normalized = normalizeLanguageConfig(config);
  return normalized.languages.filter((item) => item.enabled && item.publishReady);
}

// Runtime consumers must read the enabled/publish-ready language registry from
// D1. Keep the built-in list only as a first-install fallback; it is never the
// authority once language_config exists in site_state.
export async function loadLanguageConfig(db) {
  const raw = await loadSiteSetting(db, "language_config", defaultLanguageConfig());
  return normalizeLanguageConfig(raw.value);
}

export async function publishableLanguageCodes(db, { excludeSource = false } = {}) {
  const config = await loadLanguageConfig(db);
  return publicLanguages(config)
    .filter((item) => !excludeSource || item.code !== config.sourceLocale)
    .map((item) => item.code);
}


