import { createClient } from "npm:@supabase/supabase-js@2.121.0";

const ORIGINS = new Set([
  "https://delicate-wave-786.karachimy132.workers.dev",
  "https://bright-belekoy-6ebf28.netlify.app",
  "https://coruscating-pegasus-36261f.netlify.app",
  "https://my-personal-wallet-rao.netlify.app",
  "https://dark-flower-b156.raoa42691.workers.dev",
  "https://appassets.androidplatform.net",
]);

function key(jsonName: string, legacyName: string): string {
  const raw = Deno.env.get(jsonName);
  if (raw) {
    try { const parsed = JSON.parse(raw); if (parsed.default) return parsed.default; } catch { /* raw key */ }
    if (raw.startsWith("sb_")) return raw;
  }
  const legacy = Deno.env.get(legacyName);
  if (legacy) return legacy;
  throw new Error("Required server key is not configured.");
}

function reply(status: number, body: Record<string, unknown>, origin: string) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json",
      "Access-Control-Allow-Origin": origin,
      "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Max-Age": "86400",
      Vary: "Origin",
    },
  });
}

Deno.serve(async (req: Request) => {
  const origin = req.headers.get("origin") ?? "";
  if (!ORIGINS.has(origin)) return new Response("Origin not allowed.", { status: 403 });
  if (req.method === "OPTIONS") return new Response(null, {
    status: 204,
    headers: {
      "Access-Control-Allow-Origin": origin,
      "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Max-Age": "86400",
      Vary: "Origin",
    },
  });
  if (req.method !== "POST") return reply(405, { success: false, error: "Method not allowed." }, origin);

  try {
    const url = Deno.env.get("SUPABASE_URL");
    if (!url) throw new Error("Supabase server configuration is incomplete.");
    const publishable = key("SUPABASE_PUBLISHABLE_KEYS", "SUPABASE_ANON_KEY");
    const secret = key("SUPABASE_SECRET_KEYS", "SUPABASE_SERVICE_ROLE_KEY");
    const authorization = req.headers.get("Authorization");
    if (!authorization?.startsWith("Bearer ")) return reply(401, { success: false, error: "Sign in again." }, origin);

    const auth = createClient(url, publishable, {
      auth: { persistSession: false, autoRefreshToken: false },
      global: { headers: { Authorization: authorization } },
    });
    const { data: { user }, error: authError } = await auth.auth.getUser();
    if (authError || !user?.email) return reply(401, { success: false, error: "Your session is invalid or expired. Sign in again." }, origin);

    const body = await req.json();
    const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
    const token = typeof body.token === "string" ? body.token.trim() : "";
    const folder = typeof body.folder === "string" ? body.folder : "";
    const newPin = typeof body.new_pin === "string" ? body.new_pin : "";
    if (email !== user.email.toLowerCase() || !/^\d{6}$/.test(token)) {
      return reply(400, { success: false, error: "The email or six-digit verification code is invalid." }, origin);
    }
    if (!["contacts", "photos", "videos", "documents", "audio"].includes(folder)) {
      return reply(400, { success: false, error: "Choose a valid wallet folder." }, origin);
    }
    if (!/^\d{4,6}$/.test(newPin)) {
      return reply(400, { success: false, error: "The new folder PIN must contain 4 to 6 digits." }, origin);
    }

    const otpClient = createClient(url, publishable, {
      auth: { persistSession: false, autoRefreshToken: false },
    });
    const { data: verified, error: otpError } = await otpClient.auth.verifyOtp({
      email,
      token,
      type: "email",
    });
    if (otpError || verified.user?.id !== user.id) {
      return reply(400, { success: false, error: "The email code is invalid or expired. Request a fresh code." }, origin);
    }

    const admin = createClient(url, secret, {
      auth: { persistSession: false, autoRefreshToken: false },
    });
    const { error: resetError } = await admin.rpc("wallet_reset_folder_pin_verified", {
      p_user_id: user.id,
      p_folder: folder,
      p_new_pin: newPin,
    });
    if (resetError) throw new Error("The verified folder PIN could not be reset: " + resetError.message);

    return reply(200, { success: true, reset: true, folder }, origin);
  } catch (error) {
    const message = error instanceof Error ? error.message : "Folder PIN recovery failed.";
    console.error("wallet-reset-folder-pin:", message);
    return reply(500, { success: false, error: "Folder PIN recovery could not be completed. Please try again." }, origin);
  }
});