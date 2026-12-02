/** Translation provider configuration; providers remain explicitly reviewed. */
import { clean, normalizeLocaleCode } from "./settings-primitives.js";
import { defaultLanguageConfig, normalizeLanguageConfig } from "./language-settings.js";
export function defaultTranslationConfig() {
  return {
    schemaVersion: 1,
    provider: "manual",
    sourceLocale: "en",
    autoQueue: true,
    autoTranslate: false,
    model: "",
    endpoint: "",
    requireHumanReview: true
  };
}

export function normalizeTranslationConfig(input, languageConfig = defaultLanguageConfig()) {
  const raw = input && typeof input === "object" ? input : {};
  const languages = normalizeLanguageConfig(languageConfig);
  const provider = clean(raw.provider || "manual", 50).toLowerCase();
  if (!["manual","google-cloud-translation","deepl","openai-compatible"].includes(provider)) {
    throw new Error("Unsupported translation provider");
  }
  const sourceLocale = normalizeLocaleCode(raw.sourceLocale || languages.sourceLocale);
  if (!languages.languages.some((item) => item.code === sourceLocale)) throw new Error("Translation source locale is not configured");
  const endpoint = clean(raw.endpoint, 1000);
  if (endpoint && !/^https:\/\//i.test(endpoint)) throw new Error("Translation endpoint must use HTTPS");
  return {
    schemaVersion: 1,
    provider,
    sourceLocale,
    autoQueue: raw.autoQueue !== false,
    autoTranslate: Boolean(raw.autoTranslate) && provider !== "manual",
    model: clean(raw.model, 160),
    endpoint,
    requireHumanReview: raw.requireHumanReview !== false
  };
}


