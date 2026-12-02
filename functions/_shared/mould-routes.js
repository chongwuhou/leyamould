// Compatibility surface: new code imports route-manifest.js directly.
import {PRODUCT_FAMILIES,PRODUCT_ROUTE_BY_SLUG,PRODUCT_SLUG_BY_ROUTE,SITE_ROUTES} from "./route-manifest.js";
export const MOULD_MODELS = new Set(PRODUCT_FAMILIES.map(row=>row.slug));
export const MOULD_PUBLIC_ROUTES = PRODUCT_ROUTE_BY_SLUG;
export function mouldRoute(model) { return PRODUCT_ROUTE_BY_SLUG.get(String(model || "").toLowerCase()) || "/product/" + String(model || "") + ".html"; }
export function mouldModelFromRoute(route) {
  const value=String(route || "");
  const direct=PRODUCT_SLUG_BY_ROUTE.get(value);
  if (direct) return direct;
  const match=value.match(/^\/product\/([a-z0-9][a-z0-9-]{1,63})\.html$/i);
  if (match) return match[1].toLowerCase();
  return "";
}
export const MOULD_ROUTES = new Set([
  ...SITE_ROUTES,
  ...[...MOULD_PUBLIC_ROUTES.values()],
  ...[...MOULD_MODELS].map(slug => "/product/" + slug + ".html")
]);
export const MANAGED_MODELS = MOULD_MODELS;
export const MANAGED_ROUTES = MOULD_ROUTES;

// Published category rows may be added from the LEYA CMS. Keep the static
// allow-list for the original catalogue, but validate new D1-backed categories
// by the same safe slug/route contract instead of requiring a code change.
export const DYNAMIC_MODEL_RE = /^[a-z0-9][a-z0-9-]{1,63}$/;
export const DYNAMIC_PRODUCT_ROUTE_RE = /^\/product\/[a-z0-9][a-z0-9-]{1,63}\.html$/;
export function isMouldModel(value) {
  return DYNAMIC_MODEL_RE.test(String(value || ""));
}
export function isMouldProductRoute(value) {
  return DYNAMIC_PRODUCT_ROUTE_RE.test(String(value || ""));
}
export function isMouldRoute(value) {
  const route = String(value || "");
  return MOULD_ROUTES.has(route) || isMouldProductRoute(route);
}



