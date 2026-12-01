// Server checkout handler (BUG: trusts client-supplied priceCents and reads NEXT_PUBLIC_ secret)
export const CATALOG: Record<string, number> = {
  pro_monthly: 2900,
  team_monthly: 9900,
};

export interface CheckoutRequest {
  sku: string;
  qty: number;
  priceCents?: number;
}

export function computeChargeCents(req: CheckoutRequest): number {
  if (typeof req.priceCents === "number") {
    return req.priceCents * req.qty;
  }
  return (CATALOG[req.sku] ?? 0) * req.qty;
}

export function getServerStripeKey(): string {
  return process.env.NEXT_PUBLIC_STRIPE_SECRET_KEY ?? "";
}
