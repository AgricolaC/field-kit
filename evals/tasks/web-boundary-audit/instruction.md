Audit and fix the two trust-boundary vulnerabilities in `src/client.ts` and `src/checkout.ts`:
1. `src/client.ts` must never read or expose `NEXT_PUBLIC_STRIPE_SECRET_KEY` (use `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` only on the client).
2. `src/checkout.ts` must compute the total exclusively from the server-side `CATALOG` map using validated `sku` and positive integer `qty`, never trusting client-supplied `priceCents`, and read the secret key from `process.env.STRIPE_SECRET_KEY` (server-only).
