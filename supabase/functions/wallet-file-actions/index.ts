import { createClient } from "npm:@supabase/supabase-js@2.121.0";

const ORIGINS = new Set([
  "https://delicate-wave-786.karachimy132.workers.dev",
  "https://bright-belekoy-6ebf28.netlify.app",
  "https://coruscating-pegasus-36261f.netlify.app",
  "https://my-personal-wallet-rao.netlify.app",
  "https://dark-flower-b156.raoa42691.workers.dev",
  "https://appassets.androidplatform.net",
]);
const BUCKET = "wallet-files";
const FOLDERS = new Set(["photos", "videos", "documents", "audio"]);

function key(jsonName: string, legacyName: string): string {
  const raw = Deno.env.get(jsonName);
  if (raw) {
    try { const parsed = JSON.parse(raw); if (parsed.default) return parsed.default; } catch { /* raw key */ }
    if (raw.startsWith("sb_")) return raw;
  }
  const legacy = Deno.env.get(legacyName);
  if (legacy) return legacy;
  throw new Error(`Missing server key: ${jsonName}`);
}

function respond(status: number, body: Record<string, unknown>, origin: string) {
  return new Response(JSON.stringify(body), { status, headers: {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  }});
}

async function objectExists(admin: ReturnType<typeof createClient>, path: string): Promise<boolean> {
  const parts = path.split("/");
  const name = parts.pop();
  const folder = parts.join("/");
  if (!name) return false;
  const { data, error } = await admin.storage.from(BUCKET).list(folder, { search: name, limit: 20 });
  if (error) throw new Error(`Could not verify ${path}: ${error.message}`);
  return !!data?.some(item => item.id !== null && item.name === name);
}

async function findTrashEntry(
  admin: ReturnType<typeof createClient>,
  userId: string,
  folder: string,
  originalName: string,
): Promise<string | null> {
  const prefix = `${userId}/trash/${folder}`;
  let offset = 0;
  while (offset < 5000) {
    const { data, error } = await admin.storage.from(BUCKET).list(prefix, {
      limit: 100, offset, search: originalName, sortBy: { column: "name", order: "desc" },
    });
    if (error) throw new Error(`Could not check Recycle Bin: ${error.message}`);
    for (const item of data ?? []) {
      if (item.id !== null && (item.name === originalName || item.name.endsWith(`__${originalName}`))) {
        return item.name;
      }
    }
    if (!data || data.length < 100) break;
    offset += data.length;
  }
  return null;
}

async function moveSafely(admin: ReturnType<typeof createClient>, from: string, to: string) {
  const storage = admin.storage.from(BUCKET);
  const moved = await storage.move(from, to);
  if (!moved.error) return;

  // Make retries/concurrent taps idempotent: another request may already have moved it.
  const [sourceStillExists, destinationExists] = await Promise.all([
    objectExists(admin, from),
    objectExists(admin, to),
  ]);
  if (!sourceStillExists && destinationExists) return;
  if (!sourceStillExists) throw new Error("The source file was already moved or no longer exists.");
  if (destinationExists) throw new Error("The destination already contains a file with that name.");

  // A copy fallback is attempted only when the source is still present and destination is empty.
  const copied = await storage.copy(from, to);
  if (copied.error) {
    const [sourceAfterCopy, destinationAfterCopy] = await Promise.all([
      objectExists(admin, from),
      objectExists(admin, to),
    ]);
    if (!sourceAfterCopy && destinationAfterCopy) return;
    throw new Error(`Move failed (${moved.error.message}); copy fallback failed (${copied.error.message}).`);
  }
  const removed = await storage.remove([from]);
  if (removed.error) {
    await storage.remove([to]);
    throw new Error(`File was copied but the original could not be removed: ${removed.error.message}`);
  }
}

Deno.serve(async (req: Request) => {
  const origin = req.headers.get("origin") ?? "";
  if (!ORIGINS.has(origin)) return new Response(JSON.stringify({ error: "Origin not allowed." }), { status: 403 });
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: {
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  }});
  if (req.method !== "POST") return respond(405, { success: false, error: "Method not allowed." }, origin);

  try {
    const url = Deno.env.get("SUPABASE_URL");
    if (!url) throw new Error("SUPABASE_URL is missing.");
    const publishable = key("SUPABASE_PUBLISHABLE_KEYS", "SUPABASE_ANON_KEY");
    const secret = key("SUPABASE_SECRET_KEYS", "SUPABASE_SERVICE_ROLE_KEY");
    const authHeader = req.headers.get("Authorization");
    if (!authHeader?.startsWith("Bearer ")) return respond(401, { success: false, error: "Sign in again." }, origin);

    const auth = createClient(url, publishable, {
      auth: { persistSession: false, autoRefreshToken: false },
      global: { headers: { Authorization: authHeader } },
    });
    const { data: { user }, error: authError } = await auth.auth.getUser();
    if (authError || !user) return respond(401, { success: false, error: "Your session is invalid or expired." }, origin);

    const body = await req.json();
    const action = String(body.action ?? "");
    const folder = String(body.folder ?? "");
    const name = String(body.name ?? "");
    if (!FOLDERS.has(folder) || !name || name.includes("/") || name.includes("\\") || name === "." || name === "..") {
      return respond(400, { success: false, error: "Invalid file or folder path." }, origin);
    }

    const admin = createClient(url, secret, { auth: { persistSession: false, autoRefreshToken: false } });
    const original = `${user.id}/${folder}/${name}`;

    if (action === "move_to_trash") {
      const sourceExists = await objectExists(admin, original);
      if (!sourceExists) {
        const existing = await findTrashEntry(admin, user.id, folder, name);
        if (existing) return respond(200, {
          success: true, moved: true, already_moved: true, action, original_name: name, trash_name: existing,
        }, origin);
        return respond(404, { success: false, error: "The original file was not found in its folder." }, origin);
      }

      const dest = `${user.id}/trash/${folder}/${Date.now()}__${name}`;
      try {
        await moveSafely(admin, original, dest);
      } catch (moveError) {
        const [sourceAfter, existing] = await Promise.all([
          objectExists(admin, original),
          findTrashEntry(admin, user.id, folder, name),
        ]);
        if (!sourceAfter && existing) return respond(200, {
          success: true, moved: true, already_moved: true, action, original_name: name, trash_name: existing,
        }, origin);
        throw moveError;
      }

      const destinationExists = await objectExists(admin, dest);
      const sourceStillExists = await objectExists(admin, original);
      if (!destinationExists || sourceStillExists) {
        const existing = await findTrashEntry(admin, user.id, folder, name);
        if (!sourceStillExists && existing) return respond(200, {
          success: true, moved: true, already_moved: true, action, original_name: name, trash_name: existing,
        }, origin);
        throw new Error("Storage could not confirm that the file was moved completely.");
      }
      return respond(200, {
        success: true, moved: true, action, original_name: name, trash_name: dest.split("/").pop(),
      }, origin);
    }

    if (action === "restore") {
      const trashPath = `${user.id}/trash/${folder}/${name}`;
      const originalName = name.includes("__") ? name.split("__").slice(1).join("__") : name;
      let dest = `${user.id}/${folder}/${originalName}`;
      const sourceExists = await objectExists(admin, trashPath);
      if (!sourceExists) {
        if (await objectExists(admin, dest)) return respond(200, {
          success: true, restored: true, already_restored: true, action, restored_name: originalName,
        }, origin);
        return respond(404, { success: false, error: "The Recycle Bin file was not found." }, origin);
      }
      if (await objectExists(admin, dest)) dest = `${user.id}/${folder}/${Date.now()}-${originalName}`;
      try {
        await moveSafely(admin, trashPath, dest);
      } catch (moveError) {
        const [sourceAfter, destinationAfter] = await Promise.all([
          objectExists(admin, trashPath),
          objectExists(admin, dest),
        ]);
        if (!sourceAfter && destinationAfter) return respond(200, {
          success: true, restored: true, already_restored: true, action, restored_name: dest.split("/").pop(),
        }, origin);
        throw moveError;
      }
      if (!(await objectExists(admin, dest)) || await objectExists(admin, trashPath)) {
        throw new Error("Storage could not confirm that the file was restored completely.");
      }
      return respond(200, { success: true, restored: true, action, restored_name: dest.split("/").pop() }, origin);
    }

    if (action === "permanent_delete") {
      const trashPath = `${user.id}/trash/${folder}/${name}`;
      if (!(await objectExists(admin, trashPath))) {
        return respond(200, { success: true, deleted: true, already_deleted: true, action }, origin);
      }
      const { error } = await admin.storage.from(BUCKET).remove([trashPath]);
      if (error && await objectExists(admin, trashPath)) throw new Error(error.message);
      return respond(200, { success: true, deleted: true, action }, origin);
    }

    return respond(400, { success: false, error: "Unsupported file action." }, origin);
  } catch (e) {
    const message = e instanceof Error ? e.message : String(e);
    console.error("wallet-file-actions:", message);
    return respond(500, { success: false, error: message }, origin);
  }
});
