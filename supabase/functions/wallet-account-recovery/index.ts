import { createClient } from "npm:@supabase/supabase-js@2";

const ALLOWED_ORIGINS = new Set([
  "https://delicate-wave-786.karachimy132.workers.dev",
  "https://bright-belekoy-6ebf28.netlify.app",
  "https://coruscating-pegasus-36261f.netlify.app",
  "https://my-personal-wallet-rao.netlify.app",
  "https://dark-flower-b156.raoa42691.workers.dev",
  "https://appassets.androidplatform.net",
]);

function readKey(variable: string, legacy: string): string {
  const raw = Deno.env.get(variable);
  if (raw) {
    try { const parsed = JSON.parse(raw); if (parsed.default) return parsed.default; } catch {}
    if (raw.startsWith("sb_")) return raw;
  }
  const old = Deno.env.get(legacy);
  if (old) return old;
  throw new Error("Required Supabase API key is unavailable.");
}
function cors(origin: string) {
  return {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin",
  };
}
function reply(status: number, body: Record<string, unknown>, origin: string) {
  return new Response(JSON.stringify(body), { status, headers: cors(origin) });
}
async function sha256(value: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return Array.from(new Uint8Array(digest)).map(x => x.toString(16).padStart(2, "0")).join("");
}
function constantTimeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}
async function findUserByEmail(admin: ReturnType<typeof createClient>, email: string) {
  for (let page = 1; page <= 20; page++) {
    const { data, error } = await admin.auth.admin.listUsers({ page, perPage: 1000 });
    if (error) throw error;
    const found = data.users.find(u => (u.email || "").toLowerCase() === email);
    if (found) return found;
    if (data.users.length < 1000) break;
  }
  return null;
}

Deno.serve(async (req: Request) => {
  const origin = req.headers.get("origin") ?? "";
  if (!ALLOWED_ORIGINS.has(origin)) return new Response("Origin not allowed", { status: 403 });
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors(origin) });
  if (req.method !== "POST") return reply(405, { success: false, error: "Method not allowed." }, origin);

  try {
    const url = Deno.env.get("SUPABASE_URL");
    if (!url) throw new Error("Supabase URL is unavailable.");
    const publishable = readKey("SUPABASE_PUBLISHABLE_KEYS", "SUPABASE_ANON_KEY");
    const secret = readKey("SUPABASE_SECRET_KEYS", "SUPABASE_SERVICE_ROLE_KEY");
    const admin = createClient(url, secret, { auth: { persistSession: false, autoRefreshToken: false } });
    const body = await req.json();
    const action = typeof body.action === "string" ? body.action : "";

    if (action === "create_code") {
      const authHeader = req.headers.get("Authorization");
      if (!authHeader?.startsWith("Bearer ")) return reply(401, { success: false, error: "Please sign in again." }, origin);
      const userClient = createClient(url, publishable, {
        auth: { persistSession: false, autoRefreshToken: false },
        global: { headers: { Authorization: authHeader } },
      });
      const { data: { user }, error: authError } = await userClient.auth.getUser();
      if (authError || !user?.email) return reply(401, { success: false, error: "Your sign-in session is invalid or expired." }, origin);

      const bytes = crypto.getRandomValues(new Uint8Array(32));
      const recoveryCode = Array.from(bytes).map(x => x.toString(16).padStart(2, "0")).join("");
      const hash = await sha256(recoveryCode);
      const now = new Date().toISOString();
      const { error } = await admin.from("wallet_account_recovery").upsert({
        user_id: user.id,
        recovery_code_hash: hash,
        recovery_code_created_at: now,
        recovery_code_used_at: null,
        failed_attempts: 0,
        locked_until: null,
        updated_at: now,
      }, { onConflict: "user_id" });
      if (error) throw error;
      return reply(200, { success: true, recovery_code: recoveryCode, message: "Save this code somewhere private. It is shown only once." }, origin);
    }

    if (action === "recover") {
      const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
      const recoveryCode = typeof body.recovery_code === "string" ? body.recovery_code.trim().toLowerCase() : "";
      const newPassword = typeof body.new_password === "string" ? body.new_password : "";
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || !/^[a-f0-9]{64}$/.test(recoveryCode) || newPassword.length < 8 || newPassword.length > 128) {
        return reply(400, { success: false, error: "Email, 64-character recovery code, or new password is invalid." }, origin);
      }
      const generic = "Account recovery could not be verified. Check your email and recovery code.";
      const user = await findUserByEmail(admin, email);
      if (!user) return reply(400, { success: false, error: generic }, origin);
      const { data: row, error: rowError } = await admin.from("wallet_account_recovery")
        .select("recovery_code_hash,recovery_code_used_at,failed_attempts,locked_until")
        .eq("user_id", user.id).maybeSingle();
      if (rowError) throw rowError;
      if (!row || !row.recovery_code_hash || row.recovery_code_used_at) return reply(400, { success: false, error: generic }, origin);
      if (row.locked_until && Date.parse(row.locked_until) > Date.now()) return reply(429, { success: false, error: "Recovery is temporarily locked. Try again later." }, origin);

      const suppliedHash = await sha256(recoveryCode);
      if (!constantTimeEqual(suppliedHash, row.recovery_code_hash)) {
        const attempts = Math.min(5, Number(row.failed_attempts || 0) + 1);
        const lockedUntil = attempts >= 5 ? new Date(Date.now() + 15 * 60 * 1000).toISOString() : null;
        const { error } = await admin.from("wallet_account_recovery").update({
          failed_attempts: attempts, locked_until: lockedUntil, updated_at: new Date().toISOString(),
        }).eq("user_id", user.id);
        if (error) throw error;
        return reply(400, { success: false, error: generic }, origin);
      }

      const claimedAt = new Date().toISOString();
      const { data: claimed, error: claimError } = await admin.from("wallet_account_recovery").update({
        recovery_code_hash: null, recovery_code_used_at: claimedAt,
        failed_attempts: 0, locked_until: null, updated_at: claimedAt,
      }).eq("user_id", user.id).eq("recovery_code_hash", row.recovery_code_hash)
        .is("recovery_code_used_at", null).select("user_id").maybeSingle();
      if (claimError) throw claimError;
      if (!claimed) return reply(400, { success: false, error: generic }, origin);

      const { error: passwordError } = await admin.auth.admin.updateUserById(user.id, { password: newPassword });
      if (passwordError) {
        await admin.from("wallet_account_recovery").update({
          recovery_code_hash: row.recovery_code_hash, recovery_code_used_at: null,
          updated_at: new Date().toISOString(),
        }).eq("user_id", user.id);
        throw passwordError;
      }
      return reply(200, { success: true, message: "Password updated. Sign in using your email and new password." }, origin);
    }

    if (action === "disable") {
      const authHeader = req.headers.get("Authorization");
      if (!authHeader?.startsWith("Bearer ")) return reply(401, { success: false, error: "Please sign in again." }, origin);
      const userClient = createClient(url, publishable, {
        auth: { persistSession: false, autoRefreshToken: false },
        global: { headers: { Authorization: authHeader } },
      });
      const { data: { user }, error: authError } = await userClient.auth.getUser();
      if (authError || !user) return reply(401, { success: false, error: "Your sign-in session is invalid or expired." }, origin);
      const { error } = await admin.from("wallet_account_recovery").update({
        recovery_code_hash: null, recovery_code_used_at: null,
        failed_attempts: 0, locked_until: null, updated_at: new Date().toISOString(),
      }).eq("user_id", user.id);
      if (error) throw error;
      return reply(200, { success: true }, origin);
    }

    return reply(400, { success: false, error: "Unsupported recovery action." }, origin);
  } catch (error) {
    console.error("wallet-account-recovery:", error instanceof Error ? error.message : String(error));
    return reply(500, { success: false, error: "Account recovery could not be completed. Try again later." }, origin);
  }
});
