# Web Security Hardening Invariants

Timeless browser, transport, and server-boundary security invariants for web apps, APIs, and PWAs.

---

## 1. Content Security Policy (CSP) & Security Headers

Prefer HTTP response headers over `<meta>` tags (required for `frame-ancestors` and reporting):

```http
Content-Security-Policy: default-src 'self'; script-src 'self' 'nonce-<random>'; style-src 'self'; img-src 'self' data: https:; connect-src 'self' https://api.example.com; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
```

- Avoid wildcard (`*`) origins and avoid `'unsafe-inline'` / `'unsafe-eval'` in `script-src`; use per-request nonces or hashes.
- Require Subresource Integrity (`integrity="sha384-..." crossorigin="anonymous"`) on any third-party CDN script or stylesheet.

---

## 2. XSS Prevention & Safe DOM Rendering

- **Plain text:** Use `element.textContent` (or framework auto-escaping). Never pass untrusted input to `innerHTML`, `outerHTML`, `document.write()`, `dangerouslySetInnerHTML`, or `eval()` / `new Function()`.
- **Rich HTML (only when genuinely required):** Sanitize with an allowlist sanitizer (`DOMPurify.sanitize(dirty, { ALLOWED_TAGS, ALLOWED_ATTR })`) immediately before rendering, and block `javascript:` / `data:` URL schemes on `href`/`src`.

---

## 3. Cookies, Sessions & CSRF

- Set session cookies with `HttpOnly`, `Secure`, and `SameSite=Lax` (or `Strict`). Never store long-lived bearer session tokens in `localStorage` when XSS risk exists.
- Protect state-changing cookie-authenticated endpoints (`POST`/`PUT`/`PATCH`/`DELETE`) with CSRF defenses: strict `Origin`/`Referer` verification, double-submit or synchronizer tokens, and never mutate state on `GET`.
- Enforce authorization (object-level ownership and role checks) on every server handler and Server Action — never rely on hidden UI controls or middleware-only checks.

---

## 4. SSRF & Server-Side Egress Guards

Whenever server code fetches a user-influenced URL (webhooks, link previews, media imports):
- Restrict protocols strictly to `https:` (or `http:` only if explicitly needed).
- Resolve DNS and block loopback (`127.0.0.0/8`, `::1`), RFC1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), link-local / cloud metadata (`169.254.169.254`, `fe80::/10`), and re-validate on every HTTP redirect.
- Never disable TLS certificate validation (`verify=False`, `rejectUnauthorized: false`).

---

## 5. Client-Side Storage & Cryptography

- Do not store secrets, credentials, or sensitive PII in plaintext `localStorage` or `IndexedDB`.
- When client-side encryption is required, use Web Crypto (`crypto.subtle`) with `AES-GCM` (256-bit key, unique random 96-bit IV per encryption) and strong KDF (`PBKDF2` with high iterations or `Argon2id`) with a random 128-bit salt.

---

## 6. Review Severity Patterns (Aligned with `craft:code-review`)

| Threat Category | Antipattern | Tier | Remediation |
|---|---|---|---|
| Command / Shell Injection | `exec(userInput)`, `subprocess.run(..., shell=True)` | `[BLOCK]` | Use parameterized argument arrays without a shell |
| Untrusted Deserialization | `eval()`, unsafe YAML/pickle/binary loaders | `[BLOCK]` | Use `JSON.parse` + runtime schema validation |
| Broken Crypto | ECB mode, static IVs, deprecated `createCipher` | `[BLOCK]` | `AES-GCM` with per-message random 96-bit IV |
| Unverified TLS / Wildcard CORS + Creds | `rejectUnauthorized: false`, `Access-Control-Allow-Origin: *` with credentials | `[BLOCK]` | Enforce CA verification; explicit origin allowlist |
| Unsanitized DOM Sink | `.innerHTML =`, `dangerouslySetInnerHTML` | `[ADVISE]` / `[BLOCK]` | `textContent` or `DOMPurify` allowlist |
| Missing SRI on External Scripts | `<script src="https://...">` without `integrity` | `[ADVISE]` | Self-host or pin SRI hash |
