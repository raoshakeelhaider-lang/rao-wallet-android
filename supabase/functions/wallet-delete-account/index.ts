import { createClient } from "npm:@supabase/supabase-js@2";
const ORIGINS = new Set([
  "https://delicate-wave-786.karachimy132.workers.dev", "https://bright-belekoy-6ebf28.netlify.app", "https://coruscating-pegasus-36261f.netlify.app",
  "https://my-personal-wallet-rao.netlify.app", "https://dark-flower-b156.raoa42691.workers.dev",
  "https://appassets.androidplatform.net",
]);
function key(jsonName: string, legacyName: string): string {
  const raw = Deno.env.get(jsonName);
  if (raw) { try { const v = JSON.parse(raw); if (v.default) return v.default; } catch {} if (raw.startsWith("sb_")) return raw; }
  const old = Deno.env.get(legacyName); if (old) return old;
  throw new Error(`Missing server key: ${jsonName}`);
}
function reply(status: number, body: Record<string, unknown>, origin: string) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info", "Access-Control-Allow-Methods": "POST, OPTIONS", Vary: "Origin" } });
}
async function collect(admin: ReturnType<typeof createClient>, prefix: string): Promise<string[]> {
  const result: string[] = []; let offset = 0;
  while (true) {
    const { data, error } = await admin.storage.from("wallet-files").list(prefix, { limit: 100, offset, sortBy: { column: "name", order: "asc" } });
    if (error) throw new Error(`Could not list ${prefix}: ${error.message}`);
    if (!data?.length) break;
    for (const item of data) { if (!item.name) continue; const path = `${prefix}/${item.name}`; if (item.id === null) result.push(...await collect(admin, path)); else result.push(path); }
    offset += data.length; if (data.length < 100) break;
  }
  return result;
}
Deno.serve(async req => {
  const origin = req.headers.get("origin") ?? "";
  if (!ORIGINS.has(origin)) return new Response("Origin not allowed", { status: 403 });
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: { "Access-Control-Allow-Origin": origin, "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info", "Access-Control-Allow-Methods": "POST, OPTIONS", Vary: "Origin" } });
  if (req.method !== "POST") return reply(405, { deleted: false, error: "Method not allowed." }, origin);
  try {
    const url = Deno.env.get("SUPABASE_URL"); if (!url) throw new Error("SUPABASE_URL is missing.");
    const publishable = key("SUPABASE_PUBLISHABLE_KEYS", "SUPABASE_ANON_KEY"), secret = key("SUPABASE_SECRET_KEYS", "SUPABASE_SERVICE_ROLE_KEY");
    const authHeader = req.headers.get("Authorization"); if (!authHeader?.startsWith("Bearer ")) return reply(401, { deleted: false, error: "Login session is missing." }, origin);
    const auth = createClient(url, publishable, { auth: { persistSession: false, autoRefreshToken: false }, global: { headers: { Authorization: authHeader } } });
    const { data: { user }, error: authError } = await auth.auth.getUser();
    if (authError || !user?.email) return reply(401, { deleted: false, error: "Login session is invalid or expired. Sign in again." }, origin);
    const body = await req.json(), email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "", token = typeof body.token === "string" ? body.token.trim() : "";
    if (email !== user.email.toLowerCase() || !/^\d{6}$/.test(token)) return reply(400, { deleted: false, error: "Email or six-digit verification code is invalid." }, origin);
    const otpClient = createClient(url, publishable, { auth: { persistSession: false, autoRefreshToken: false } });
    const { data: verified, error: otpError } = await otpClient.auth.verifyOtp({ email, token, type: "email" });
    if (otpError || verified.user?.id !== user.id) return reply(400, { deleted: false, error: `Email verification failed: ${otpError?.message || "verified account did not match"}. Request a fresh code.` }, origin);
    const admin = createClient(url, secret, { auth: { persistSession: false, autoRefreshToken: false } });
    const files = await collect(admin, user.id);
    for (let i = 0; i < files.length; i += 100) { const { error } = await admin.storage.from("wallet-files").remove(files.slice(i, i + 100)); if (error) throw new Error(`Storage cleanup failed: ${error.message}`); }
    const steps = [["contacts", "user_id"], ["wallet_activity_log", "user_id"], ["wallet_folder_pins", "user_id"], ["wallet_passkey_challenges", "user_id"], ["wallet_passkey_credentials", "user_id"], ["wallet_passkey_login_challenges", "user_id"], ["wallet_user_quotas", "user_id"], ["wallet_support_messages", "user_id"], ["wallet_account_recovery", "user_id"], ["wallet_reports", "reporter_id"]] as const;
    for (const [table, column] of steps) {
      const { error } = await admin.from(table).delete().eq(column, user.id);
      if (error && error.code !== "42P01" && !/does not exist/i.test(error.message))
        throw new Error(`Database cleanup failed for ${table}: ${error.message}`);
    }
    const { error: auditError } = await admin.from("wallet_removed_registrations").insert({ email: user.email, removed_by: "self" });
    if (auditError && auditError.code !== "42P01" && !/does not exist/i.test(auditError.message))
      throw new Error(`Deletion audit failed: ${auditError.message}`);
    const { error: deleteError } = await admin.auth.admin.deleteUser(user.id);
    if (deleteError) throw new Error(`Auth account deletion failed: ${deleteError.message}`);
    return reply(200, { deleted: true, storage_cleanup_complete: true, files_removed: files.length }, origin);
  } catch (e) { const message = e instanceof Error ? e.message : String(e); console.error("wallet-delete-account:", message); return reply(500, { deleted: false, storage_cleanup_complete: false, error: message }, origin); }
});