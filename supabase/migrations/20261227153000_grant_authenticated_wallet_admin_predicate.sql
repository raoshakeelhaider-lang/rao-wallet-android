-- RLS policies call this predicate to distinguish administrator sessions.
-- It only returns the role of auth.uid(), so exposing it to signed-in users
-- does not reveal other accounts or grant administrative privileges.
GRANT EXECUTE ON FUNCTION public.wallet_is_admin() TO authenticated;
