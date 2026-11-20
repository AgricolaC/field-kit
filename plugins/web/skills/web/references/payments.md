# Payment & Checkout Security Invariants

Timeless invariants for checkout flows, subscriptions, webhook processing, and in-app purchase receipt verification. Check the installed payment SDK version and live official docs before writing SDK-specific calls.

---

## 1. PCI-DSS Scope Boundary (Zero Raw Card Data)

**Hard Invariant:** Raw Primary Account Numbers (PAN), expiration dates, and CVV codes must never touch your DOM inputs, JavaScript memory, logs, or application servers.

- **Web Checkout:** Use hosted checkout pages or provider-hosted tokenization iframes (e.g., Stripe Checkout / Elements, Adyen Drop-in, Apple Pay, Google Pay).
- **Mobile / Hybrid IAP:** Use platform billing APIs (StoreKit 2, Google Play Billing) directly or via vetted wrappers.
- **Server-Owned Pricing:** Compute prices, discounts, tax, and currency on the server from canonical catalog IDs. Never trust a client-submitted amount or plan price.

---

## 2. Idempotency & State Transitions

Network retries, double-clicks, and duplicate webhook deliveries are normal — not edge cases:

- **Outbound Charges & Intents:** Attach a deterministic `Idempotency-Key` tied to the logical order/attempt so retries never double-charge.
- **Inbound Fulfillment:** Record processed provider event IDs (e.g., `event.id` in a unique database constraint) inside the same transaction that grants entitlement or updates order state.
- **Monotonic Order State Machine:** Reject invalid transitions (e.g., do not re-fulfill a refunded/cancelled order or downgrade a settled payment on out-of-order events).

---

## 3. Webhook Cryptographic Verification & Replay Protection

Never grant paid entitlements from a client redirect URL alone; fulfill from verified server-to-server webhooks (or direct server-side provider query):

1. **Raw Body Required:** Verify the HMAC signature over the untouched raw request bytes (`Buffer` / `ArrayBuffer`), never re-serialized JSON.
2. **Constant-Time Signature Check:** Use the provider SDK's verifier (or `crypto.timingSafeEqual`) against the signing secret stored in server-only environment variables.
3. **Timestamp Tolerance (Replay Guard):** Reject signed payloads whose timestamp is outside the allowed tolerance window (typically 5 minutes) and deduplicate `event.id`.
4. **Fast Ack + Safe Logging:** Return `2xx` only after persisting/enqueuing safely; return `400` on invalid signatures; never log signing secrets or sensitive customer payloads.

```ts
// Conceptual pattern — verify exact SDK method against installed version
const rawBody = await request.text(); // untouched payload bytes
const signature = request.headers.get('stripe-signature');
if (!signature) return new Response('Missing signature', { status: 400 });

const event = verifyWebhookSignature(rawBody, signature, endpointSecret); // throws on bad sig/stale timestamp
await db.transaction(async (tx) => {
  const inserted = await tx.insertWebhookEventIfNew(event.id); // UNIQUE constraint
  if (!inserted) return; // already processed (idempotent)
  await applyVerifiedBillingEvent(tx, event);
});
```

---

## 4. In-App Purchase Receipt Verification

- **Server-Side Cryptographic Verification:** Verify StoreKit 2 signed JWS transactions (certificate chain / App Store Server API) and Google Play purchase tokens on your backend before unlocking server-backed entitlements.
- **Bind Transaction to Account:** Track `originalTransactionId` / `purchaseToken` uniquely to prevent cross-account receipt replay.

---

## 5. Verification Checklist

- [ ] Zero raw card fields in application DOM or backend request payloads.
- [ ] Prices and plan tiers resolved exclusively server-side from catalog IDs.
- [ ] Outbound payment creation uses deterministic idempotency keys.
- [ ] Webhook handler verifies raw-body HMAC signature, checks timestamp tolerance, and deduplicates `event.id` atomically.
- [ ] HTTPS + HSTS enforced on all checkout and billing endpoints.
