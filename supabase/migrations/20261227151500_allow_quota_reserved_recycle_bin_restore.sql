-- Permit quota reservations for files restored into the Recycle Bin.
-- Storage RLS already limits the second path segment to the signed-in user's
-- own folders; this function mirrors that allow-list while validating the
-- nested Recycle Bin category explicitly.
CREATE OR REPLACE FUNCTION public.wallet_reserve_storage_upload(p_object_name text, p_expected_size bigint)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog', 'public', 'private'
AS $function$
DECLARE
  v_uid uuid := auth.uid();
  v_quota bigint;
  v_used bigint;
  v_reserved bigint;
  v_parts text[];
BEGIN
  IF v_uid IS NULL THEN
    RAISE EXCEPTION 'Sign in is required to reserve storage.' USING errcode = '42501';
  END IF;

  IF p_expected_size IS NULL OR p_expected_size < 1 OR p_expected_size > 52428800 THEN
    RAISE EXCEPTION 'File size must be between 1 byte and 50 MB.' USING errcode = '22023';
  END IF;

  IF p_object_name IS NULL THEN
    RAISE EXCEPTION 'Upload path is not permitted for this account.' USING errcode = '42501';
  END IF;

  v_parts := string_to_array(p_object_name, '/');
  IF cardinality(v_parts) < 3
     OR v_parts[1] <> v_uid::text
     OR array_position(v_parts, '') IS NOT NULL
     OR array_position(v_parts, '.') IS NOT NULL
     OR array_position(v_parts, '..') IS NOT NULL
     OR NOT (
       (v_parts[2] IN ('profile', 'photos', 'videos', 'documents', 'audio')
        AND cardinality(v_parts) >= 3)
       OR
       (v_parts[2] = 'trash'
        AND cardinality(v_parts) >= 4
        AND v_parts[3] IN ('photos', 'videos', 'documents', 'audio'))
     ) THEN
    RAISE EXCEPTION 'Upload path is not permitted for this account.' USING errcode = '42501';
  END IF;

  DELETE FROM private.wallet_storage_upload_reservations
  WHERE user_id = v_uid AND created_at < now() - interval '30 minutes';

  SELECT quota_bytes, used_bytes
  INTO v_quota, v_used
  FROM public.wallet_user_quotas
  WHERE user_id = v_uid
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Storage quota is not configured for this account.';
  END IF;

  SELECT coalesce(sum(reserved_bytes), 0)
  INTO v_reserved
  FROM private.wallet_storage_upload_reservations
  WHERE user_id = v_uid;

  IF coalesce(v_used, 0) + v_reserved + p_expected_size > v_quota THEN
    RAISE EXCEPTION 'Storage quota exceeded. Free space or request a larger quota.' USING errcode = '54000';
  END IF;

  INSERT INTO private.wallet_storage_upload_reservations(object_name, user_id, reserved_bytes)
  VALUES (p_object_name, v_uid, p_expected_size);
END
$function$;
