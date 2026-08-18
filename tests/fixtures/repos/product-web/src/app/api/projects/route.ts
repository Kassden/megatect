import { createClient } from "@supabase/supabase-js";
import Stripe from "stripe";

export function GET() {
  const supabase = createClient("https://example.supabase.co", "public-anon-key");
  const stripe = new Stripe("sk_test_placeholder");
  return Response.json({ ok: Boolean(supabase) && Boolean(stripe) });
}
