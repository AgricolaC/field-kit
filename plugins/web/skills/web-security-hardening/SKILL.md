---
name: web-security-hardening
description: Enforce Content Security Policy, XSS sanitization, clickjacking guards, and Web Crypto.
---

# Web & Mobile Client Security Hardening

Hardening web applications, PWAs, and hybrid clients against Cross-Site Scripting (XSS), clickjacking, injection attacks, and insecure client-side data storage.

## 1. Strict Content Security Policy (CSP)

Send a restrictive HTTP `Content-Security-Policy` response header preventing unauthorized script injection and asset exfiltration (note that `frame-ancestors` only works as an HTTP header and is ignored in `<meta>` tags). Use per-response nonces with `'strict-dynamic'` rather than allowlisting an entire CDN origin, or pin exact versioned script URLs with Subresource Integrity (SRI):

Send it as a single header line; do not fold it across lines:

```http
Content-Security-Policy: default-src 'self'; script-src 'nonce-<random-base64>' 'strict-dynamic'; style-src 'self' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self' https://api.revenuecat.com https://api.stripe.com; media-src 'self' blob: data:; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'
```

## 2. XSS Prevention & Safe DOM Insertion

- **Rule 1**: Never use `element.innerHTML` with untrusted user input (custom song titles, progression names, user profiles).
- **Rule 2**: Use `element.textContent` for plain text insertion, or sanitize with `DOMPurify` before rendering:

```javascript
// Safe plain text insertion
function renderUserName(container, name) {
  container.textContent = name; // Auto-escapes HTML characters
}

// Sanitized markup insertion (when rich text is required)
function renderSanitizedContent(container, dirtyHtml) {
  if (typeof DOMPurify !== 'undefined') {
    container.innerHTML = DOMPurify.sanitize(dirtyHtml, {
      ALLOWED_TAGS: ['b', 'i', 'span', 'strong'],
      ALLOWED_ATTR: ['class']
    });
  } else {
    container.textContent = dirtyHtml;
  }
}
```

## 3. Secure Client-Side Cryptography (Web Crypto API)

Never store sensitive PII or credentials in plaintext `localStorage`. Encrypt sensitive client records with AES-GCM:

```javascript
async function encryptData(plainText, secretPassphrase) {
  const enc = new TextEncoder();
  const keyMaterial = await crypto.subtle.importKey(
    'raw', enc.encode(secretPassphrase), 'PBKDF2', false, ['deriveKey']
  );
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const key = await crypto.subtle.deriveKey(
    { name: 'PBKDF2', salt, iterations: 100000, hash: 'SHA-256' },
    keyMaterial,
    { name: 'AES-GCM', length: 256 },
    false,
    ['encrypt']
  );
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const encrypted = await crypto.subtle.encrypt(
    { name: 'AES-GCM', iv }, key, enc.encode(plainText)
  );
  return {
    cipherText: btoa(String.fromCharCode(...new Uint8Array(encrypted))),
    iv: btoa(String.fromCharCode(...iv)),
    salt: btoa(String.fromCharCode(...salt))
  };
}
```

## 4. Clickjacking & Frame Busting

Prevent the app from being embedded in malicious third-party iframes:

```css
/* Anti-clickjacking safeguard in CSS */
html {
  display: block !important;
}
```

```javascript
if (window.top !== window.self) {
  window.top.location = window.self.location;
}
```

## 5. Automated Review Security Reference (Tiered Patterns)

When writing backend or frontend code, adhere to the Two-Tier Security Invariants. `craft:code-review` audits against them:

| Threat Category | Pattern / Antipattern | Tier | Remediation |
|---|---|---|---|
| **Command Injection** | `os.system(...)`, `subprocess.run(..., shell=True)` | `BLOCK` | Pass command arguments as a list: `subprocess.run(["cmd", arg])`. |
| **Untrusted Deserialization** | `pickle.load()`, `yaml.load()`, `marshal.loads()` | `BLOCK` | Use `yaml.safe_load()`, `json.loads()`, or `safetensors`. |
| **Insecure Cryptography** | `AES.MODE_ECB`, `crypto.createCipher()` | `BLOCK` | Use `AES-GCM` or `crypto.createCipheriv()` with random 96-bit IVs. |
| **Shell Injection (Go)** | `exec.Command("sh", "-c", ...)` | `BLOCK` | Pass binary and arguments directly without `/bin/sh`. |
| **CI Script Injection** | `${{ github.event.* }}` in GH Action `run:` | `BLOCK` | Pass workflow contexts via `env:` environment variables. |
| **Client-Side XSS** | `.innerHTML =`, `.outerHTML =`, `document.write()` | `ADVISE` | Use `textContent` or sanitize rich markup with `DOMPurify`. |
| **TLS Verification** | `verify=False`, `rejectUnauthorized: false` | `ADVISE` | Never disable TLS verification; add trusted CA certificates to store. |
| **Subresource Integrity** | `<script src="https://cdn...">` without SRI | `ADVISE` | Add `integrity="sha384-..."` and `crossorigin="anonymous"` attributes. |

## Verification Checklist

- [ ] CSP header/meta tag configured with zero wildcard (`*`) script origins.
- [ ] Zero unescaped `innerHTML` or `eval()` calls across codebase.
- [ ] Form inputs validate and sanitize lengths and special characters.
- [ ] Clickjacking protection verified (`X-Frame-Options: DENY` or `frame-ancestors 'none'`).
- [ ] No `BLOCK`-tier security antipatterns present in git diff.

