// LEGACY COMPATIBILITY ONLY.
// New LEYA code must import mould-routes.js directly. This file remains until
// the last historical admin/test consumer is migrated; it is deliberately not
// a second route manifest and must not receive new exports.
export { MOULD_ROUTES as MANAGED_ROUTES, MOULD_MODELS as MANAGED_MODELS, MOULD_PUBLIC_ROUTES, mouldRoute, mouldModelFromRoute } from "./mould-routes.js";
