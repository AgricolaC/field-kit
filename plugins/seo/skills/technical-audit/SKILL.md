---
name: technical-audit
description: "Audit Next.js App Router metadata, dynamic sitemaps, robots.txt, OpenGraph tags, and anti-doorway routing structures."
metadata:
  priority: 6
  docs:
    - "https://nextjs.org/docs/app/api-reference/file-conventions/metadata"
    - "https://nextjs.org/docs/app/api-reference/file-conventions/metadata/sitemap"
    - "https://nextjs.org/docs/app/api-reference/file-conventions/metadata/robots"
---

# Technical SEO & Metadata Audit

Audit and calibrate search engine metadata, dynamic discovery files, and routing structures in Next.js App Router applications.

---

## 1. Technical Audit Pipeline

### Step 1: Root Metadata & Origin Verification
1. Ensure `metadataBase` is set in root `src/app/layout.tsx` to an absolute HTTPS origin (e.g. `https://example.com`).
2. Verify `title` uses a descriptive fallback default and a template:
   ```ts
   title: {
     default: 'Brand Name — Primary Service & Value Proposition',
     template: '%s | Brand Name'
   }
   ```
3. Verify `description` length is 120–160 characters and contains core capabilities and primary geographic/domain focus.

### Step 2: Dynamic Sitemap & Robots Routing
1. **Dynamic Sitemap (`src/app/sitemap.ts`):**
   - Returns `MetadataRoute.Sitemap`.
   - Explicitly defines `url`, `lastModified`, `changeFrequency`, and `priority` (`1.0` for `/`, `0.8` for service pillars).
2. **Robots Convention (`src/app/robots.ts`):**
   - Grants `allow: '/'` to `userAgent: '*'`.
   - Points explicitly to absolute sitemap URL (`sitemap: 'https://example.com/sitemap.xml'`).

### Step 3: OpenGraph & Social Cards
1. Verify `openGraph` declares `type: 'website'`, `locale`, `url`, `siteName`, and explicit `images`.
2. Image specifications must use absolute HTTPS URLs with explicit dimensions (`width: 1200`, `height: 630`, `alt`).
3. Set `twitter` card to `summary_large_image`.

### Step 4: Geographic & Structured Disambiguation
1. When targeting local or regional search, declare ISO region and coordinate tags in `other`:
   ```ts
   other: {
     'geo.region': 'US-CA',
     'geo.placename': 'San Francisco, CA',
     'geo.position': '37.7749;-122.4194',
     'ICBM': '37.7749, -122.4194'
   }
   ```

### Step 5: Anti-Doorway Architecture
1. Prohibit generating thin programmatic doorway routes targeting neighboring streets or synthetic keyword permutations.
2. Consolidate geographic coverage into substantial service pillars and the canonical root landing page.
3. Every public indexable route must provide $>70\%$ unique technical specifications, real photography, and dedicated FAQs.

---

## 2. Invariant Constraints

1. **No Relative URLs in OpenGraph:** Crawlers fail on relative image and canonical URLs; `metadataBase` or explicit HTTPS absolute URLs are required.
2. **Zero Orphan Pages:** Every indexable route must be reachable from the dynamic sitemap.
3. **Canonical Consistency:** Trailing slash convention (`trailingSlash: false|true`) must match internal link structures.
