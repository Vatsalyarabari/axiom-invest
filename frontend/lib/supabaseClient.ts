"use client";
import { createClient } from "@supabase/supabase-js";

// Anon key only — safe for the browser bundle. The service_role key lives
// only in the backend (see backend/app/db/supabase_client.py) and must
// never appear in any frontend code or bundle (spec 2.3 / MVP ship checklist).
export const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
);
