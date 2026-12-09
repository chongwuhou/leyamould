import { bumpPublishRevision } from "../../_shared/settings-repository.js";
import { ensureLeyaSystemSchema } from "../../_shared/leya-system.js";
import {
  authorizeAdminRequest,
  defaultAdminSecurityConfig,
  hashAdminPassword,
  loadAdminSecurityConfig,
  normalizeAdminPath,
  normalizeAdminSecurityConfig
} from "../../_shared/admin-security.js";

const clean = (value) => String(value ?? "").trim();
const response = (data, status = 200) => Response.json(data, { status, headers: { "cache-control": "no-store", "x-robots-tag": "noindex, nofollow, noarchive" } });

// Save only the fields owned by this action. A concurrent password save must
// not undo a published path change (or vice versa). The insert default is used
// only when the setting is genuinely absent. Never replace malformed owner data.
function securityFieldStatement(db, patch) {
  const changes = Object.hasOwn(patch, "adminPath")
    ? "'$.adminPath',json_extract(excluded.value,'$.adminPath')"
    : "'$.password',json_extract(excluded.value,'$.password'),'$.passwordUpdatedAt',json_extract(excluded.value,'$.passwordUpdatedAt')";
  return db.prepare(`INSERT INTO site_state(key,value,updated_at) VALUES('admin_security_config',?,CURRENT_TIMESTAMP)
    ON CONFLICT(key) DO UPDATE SET value=CASE WHEN json_valid(site_state.value) THEN
      CASE WHEN json_type(site_state.value)='object' THEN json_set(site_state.value,${changes}) END END,
      updated_at=CURRENT_TIMESTAMP`)
    .bind(JSON.stringify({...defaultAdminSecurityConfig(), ...patch}));
}
async function storedAdminPath(db) {
  const row=await db.prepare("SELECT value FROM site_state WHERE key='admin_security_config'").first();
  if(!row) return defaultAdminSecurityConfig().adminPath;
  try {
    const config=JSON.parse(row.value);
    if(!config || typeof config!=="object" || Array.isArray(config)) throw Error();
    return normalizeAdminSecurityConfig(config).adminPath;
  } catch { throw Error("Stored admin security configuration is invalid"); }
}

async function guard(context) {
  if (!clean(context.env.ADMIN_TOKEN)) return response({ error: "ADMIN_TOKEN is not configured" }, 503);
  if (!(await authorizeAdminRequest(context.request, context.env))) return response({ error: "Unauthorized" }, 401);
  if (!context.env.LEYA_DB) return response({ error: "LEYA_DB binding missing" }, 503);
  return null;
}

export async function onRequestGet(context) {
  const denied = await guard(context); if (denied) return denied;
  const security = await loadAdminSecurityConfig(context.env.LEYA_DB);
  return response({
    adminPath: security.adminPath,
    passwordConfigured: Boolean(security.password?.hash),
    passwordUpdatedAt: security.passwordUpdatedAt || "",
    adminUrl: new URL("/" + security.adminPath + "/", context.request.url).toString(),
    recoveryTokenConfigured: Boolean(clean(context.env.ADMIN_TOKEN))
  });
}

export async function onRequestPost(context) {
  const denied = await guard(context); if (denied) return denied;
  let payload;
  try { payload = await context.request.json(); }
  catch { return response({ error: "Invalid JSON" }, 400); }
  const db = context.env.LEYA_DB;
  try {
    if (payload.action === "set_password") {
      const password = String(payload.password || "");
      if (password !== String(payload.confirmPassword || "")) throw new Error("两次输入的密码不一致");
      const updated={password:await hashAdminPassword(password),passwordUpdatedAt:new Date().toISOString()};
      await ensureLeyaSystemSchema(db);
      await securityFieldStatement(db,updated).run();
      return response({ saved: true, passwordConfigured: Boolean(updated.password?.hash), passwordUpdatedAt: updated.passwordUpdatedAt, sessionsInvalidated: true });
    }
    if (payload.action === "save_path") {
      const adminPath = clean(payload.adminPath) === "admin" ? "admin" : normalizeAdminPath(payload.adminPath);
      await ensureLeyaSystemSchema(db);
      const languageRow = await db.prepare("SELECT value FROM site_state WHERE key='language_config'").first();
      if (languageRow) {
        let languageConfig;
        try { languageConfig=JSON.parse(languageRow.value); } catch {}
        if (!Array.isArray(languageConfig?.languages)) throw new Error("Stored language configuration is invalid");
        const conflict=languageConfig.languages.some(item=>item?.enabled!==false && clean(item?.pathPrefix).toLowerCase()===adminPath);
        if (conflict) throw new Error("后台路径与已启用语种 URL 前缀冲突，请换一个");
      }
      if (adminPath === await storedAdminPath(db)) return response({ saved: true, unchanged: true, adminPath, adminUrl: new URL("/" + adminPath + "/", context.request.url).toString() });
      const publish = await bumpPublishRevision(db, { statements: [
        securityFieldStatement(db, {adminPath}),
        db.prepare(`INSERT INTO site_state(key,value,updated_at) VALUES('publish_request_reason','admin-path-changed',CURRENT_TIMESTAMP)
          ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=CURRENT_TIMESTAMP`)
      ]});
      return response({ saved: true, adminPath, adminUrl: new URL("/" + adminPath + "/", context.request.url).toString(), publishQueued: true, ...publish });
    }
    return response({ error: "Unknown action" }, 400);
  } catch (error) {
    return response({ error: clean(error?.message || error) }, 400);
  }
}
