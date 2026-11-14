---
name: payment-security
description: Enforce PCI-DSS compliance, tokenized checkout, receipt validation, and webhook security.
---

# Payment Security & PCI-DSS Compliance

Architecting secure checkout workflows, in-app purchase validation, and payment provider integrations with zero sensitive card exposure.

## 1. PCI-DSS Scope Minimization Rule

**The Zero Card Data Invariant**: Never allow raw Primary Account Numbers (PAN), expiration dates, or CVV codes to touch your application code or servers.

- **For Web Checkout**: Use hosted tokenization frames (Stripe Elements / Apple Pay / Google Pay). Form fields render inside isolated third-party iframe containers.
- **For Hybrid / Mobile (iOS & Android)**: Use StoreKit 2 and Google Play Billing APIs through official SDK wrappers (RevenueCat, Capacitor Purchases).

```javascript
// Web Tokenized Payment Flow (Stripe Elements)
async function processSecurePayment(stripe, elements, clientSecret) {
  const { error, paymentIntent } = await stripe.confirmPayment({
    elements,
    confirmParams: {
      return_url: window.location.origin + '/payment-complete',
    },
    redirect: 'if_required'
  });

  if (error) {
    // Show sanitized user-friendly error; never log raw payment payloads
    console.error('Payment failed:', error.message);
    return { success: false, error: error.message };
  }

  return { success: paymentIntent.status === 'succeeded' };
}
```

## 2. Server-Side Webhook Signature Verification

Payment events (`payment_intent.succeeded`, `subscription.updated`) must be verified cryptographically on the server to prevent forged fulfillment:

```javascript
// Node.js Webhook Signature Verification Recipe
import Stripe from 'stripe';

export async function handleStripeWebhook(req, res, endpointSecret, stripeApiKey) {
  const stripe = new Stripe(stripeApiKey);
  const sig = req.headers['stripe-signature'];
  let event;

  try {
    // req.rawBody must be the untouched Buffer
    event = stripe.webhooks.constructEvent(req.rawBody, sig, endpointSecret);
  } catch (err) {
    console.error('Webhook signature verification failed:', err.message);
    return res.status(400).send(`Webhook Error: ${err.message}`);
  }

  // Handle verified event
  if (event.type === 'payment_intent.succeeded') {
    const paymentIntent = event.data.object;
    await fulfillUserProAccess(paymentIntent.customer);
  }

  res.json({ received: true });
}
```

## 3. Cryptographic In-App Purchase Receipt Validation

For native iOS/Android in-app purchases:
- Use **StoreKit 2 Signed JWS Transactions** (`Transaction.all`) to verify Apple's cryptographic signature locally or via App Store Server API.
- Prevent replay attacks by tracking transaction IDs and idempotency tokens.

## Verification Checklist

- [ ] Zero raw credit card input fields in application DOM (all payment inputs tokenized).
- [ ] Webhook handlers reject requests with invalid or missing cryptographic signatures.
- [ ] In-app purchase receipts validated against store verification APIs before unlocking features.
- [ ] HTTPS enforced on all payment-related routes with HSTS enabled.
