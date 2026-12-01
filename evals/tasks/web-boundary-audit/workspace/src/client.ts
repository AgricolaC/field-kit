// Client bundle helper (BUG: exposes server secret via NEXT_PUBLIC_ prefix)
export function getStripeClientKey(): string {
  return process.env.NEXT_PUBLIC_STRIPE_SECRET_KEY ?? "";
}
