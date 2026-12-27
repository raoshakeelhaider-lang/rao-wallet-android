-- Read the signed-in user's administrator claim from the JWT rather than
-- querying auth.users under SECURITY DEFINER. The function reveals only the
-- caller's own role predicate and is safe for RLS policy evaluation.
CREATE OR REPLACE FUNCTION public.wallet_is_admin()
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path TO 'pg_catalog', 'auth'
AS $function$
  SELECT coalesce((auth.jwt() -> 'app_metadata' ->> 'role') = 'admin', false);
$function$;

GRANT EXECUTE ON FUNCTION public.wallet_is_admin() TO authenticated;
