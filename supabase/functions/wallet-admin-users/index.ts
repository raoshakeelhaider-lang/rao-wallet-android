import { createClient } from "npm:@supabase/supabase-js@2";

const ALLOWED_ORIGINS = new Set([
  "https://delicate-wave-786.karachimy132.workers.dev",
  "https://bright-belekoy-6ebf28.netlify.app",
  "https://coruscating-pegasus-36261f.netlify.app",
  "https://dark-flower-b156.raoa42691.workers.dev",
  "https://my-personal-wallet-rao.netlify.app",
  "https://appassets.androidplatform.net",
]);

function getKey(jsonName: string, legacyName: string): string {
  const jsonValue = Deno.env.get(jsonName);
  if (jsonValue) {
    try {
      const parsed = JSON.parse(jsonValue);
      if (parsed.default) return parsed.default;
    } catch {
      // Fall through to support a raw publishable key.
    }
    if (jsonValue.startsWith("sb_")) return jsonValue;
  }
  const legacyValue = Deno.env.get(legacyName);
  if (legacyValue) return legacyValue;
  throw new Error(`Missing Supabase key: ${jsonName}`);
}

function cors(origin: string) {
  return {
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin",
    "Content-Type": "application/json",
  };
}

function reply(status: number, body: Record<string, unknown>, headers: Record<string, string>) {
  return new Response(JSON.stringify(body), { status, headers });
}

async function collectFiles(admin: ReturnType<typeof createClient>, folder: string): Promise<string[]> {
  const files: string[] = [];
  let offset = 0;
  while (true) {
    const { data, error } = await admin.storage.from("wallet-files").list(folder, {
      limit: 100, offset, sortBy: { column: "name", order: "asc" },
    });
    if (error) throw error;
    if (!data?.length) break;
    for (const item of data) {
      const fullPath = `${folder}/${item.name}`;
      if (item.id === null) files.push(...await collectFiles(admin, fullPath));
      else files.push(fullPath);
    }
    offset += data.length;
    if (data.length < 100) break;
  }
  return files;
}

Deno.serve(async (req: Request) => {
  const origin = req.headers.get("origin") ?? "";
  if (!ALLOWED_ORIGINS.has(origin)) {
    return new Response(JSON.stringify({ error: "This website origin is not allowed." }), {
      status: 403, headers: { "Content-Type": "application/json" },
    });
  }
  const headers = cors(origin);
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers });
  if (req.method !== "POST") return reply(405, { error: "Method not allowed." }, headers);

  try {
    const supabaseUrl = Deno.env.get("SUPABASE_URL");
    if (!supabaseUrl) throw new Error("SUPABASE_URL is missing.");
    const publishableKey = getKey("SUPABASE_PUBLISHABLE_KEYS", "SUPABASE_ANON_KEY");
    const serviceKey = getKey("SUPABASE_SECRET_KEYS", "SUPABASE_SERVICE_ROLE_KEY");

    const authHeader = req.headers.get("Authorization");
    if (!authHeader?.startsWith("Bearer ")) {
      return reply(401, { error: "A signed-in administrator session is required." }, headers);
    }

    const authClient = createClient(supabaseUrl, publishableKey, {
      auth: { autoRefreshToken: false, persistSession: false },
      global: { headers: { Authorization: authHeader } },
    });
    const { data: { user: actor }, error: authError } = await authClient.auth.getUser();
    if (authError || !actor) return reply(401, { error: "Your administrator session is invalid or expired." }, headers);
    if (actor.app_metadata?.role !== "admin") {
      return reply(403, { error: "Administrator access required." }, headers);
    }

    const body = await req.json();
    if (String(body.action || "") !== "delete_user") {
      return reply(400, { error: "Unsupported administrator action." }, headers);
    }

    const targetId = typeof body.user_id === "string" ? body.user_id.trim() : "";
    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(targetId)) {
      return reply(400, { error: "A valid user ID is required." }, headers);
    }
    if (targetId === actor.id) {
      return reply(400, { error: "The active administrator account cannot be deleted here." }, headers);
    }

    const admin = createClient(supabaseUrl, serviceKey, {
      auth: { autoRefreshToken: false, persistSession: false },
    });
    const { data: targetResult, error: targetError } = await admin.auth.admin.getUserById(targetId);
    if (targetError || !targetResult.user) {
      return reply(404, { error: "The selected account was not found." }, headers);
    }
    const target = targetResult.user;
    if (target.app_metadata?.role === "admin") {
      return reply(403, { error: "Another administrator account cannot be deleted from this screen." }, headers);
    }

    const files = await collectFiles(admin, targetId);
    for (let i = 0; i < files.length; i += 100) {
      const { error } = await admin.storage.from("wallet-files").remove(files.slice(i, i + 100));
      if (error) throw new Error("Storage cleanup failed: " + error.message);
    }

    const cleanupSteps = [
      ["contacts", "user_id"],
      ["wallet_activity_log", "user_id"],
      ["wallet_folder_pins", "user_id"],
      ["wallet_passkey_challenges", "user_id"],
      ["wallet_passkey_credentials", "user_id"],
      ["wallet_passkey_login_challenges", "user_id"],
      ["wallet_user_quotas", "user_id"],
      ["wallet_support_messages", "user_id"],
      ["wallet_account_recovery", "user_id"],
      ["wallet_reports", "reporter_id"],
    ] as const;

    for (const [table, column] of cleanupSteps) {
      const { error } = await admin.from(table).delete().eq(column, targetId);
      if (error) throw new Error(`Cleanup failed for ${table}: ${error.message}`);
    }

    if (target.email) {
      const { error } = await admin.from("wallet_removed_registrations").insert({
        email: target.email,
        removed_by: "admin",
      });
      if (error) throw new Error("Deletion audit could not be recorded: " + error.message);
    }

    const { error: deleteError } = await admin.auth.admin.deleteUser(targetId);
    if (deleteError) throw new Error("Auth account deletion failed: " + deleteError.message);

    return reply(200, {
      deleted: true,
      storage_cleanup_complete: true,
      files_removed: files.length,
    }, headers);
  } catch (error) {
    console.error("wallet-admin-users delete_user error:", error instanceof Error ? error.message : String(error));
    return reply(500, {
      deleted: false,
      storage_cleanup_complete: false,
      error: "Account deletion could not be completed. Check the wallet-admin-users function logs.",
    }, headers);
  }
});