# Technical SEO & Metadata Audit

Audit and calibrate search engine metadata, dynamic discovery files, and routing structures in web applications (especially Next.js App Router). Check the repo's actual app root (`app/` or `src/app/`) and installed framework version before applying snippets.

---

## 1. Technical Audit Pipeline

### Step 1: Root Metadata & Origin Verification
1. Verify `metadataBase` is set in the root layout (`app/layout.tsx` or `src/app/layout.tsx`) to an absolute HTTPS origin (e.g. `https://example.com`).
2. Verify `title` uses a descriptive fallback default and a template:
   ```ts
   title: {
     default: 'Brand Name; Primary Service & Value Proposition',
     template: '%s | Brand Name'
   }
   ```
3. Verify `description` length is 120 to 160 characters and states core capabilities and domain focus.

### Step 2: Dynamic Sitemap & Robots Routing
1. **Dynamic Sitemap (`app/sitemap.ts` or `src/app/sitemap.ts`):**
   - Returns `MetadataRoute.Sitemap`.
   - Defines `url`, `lastModified`, `changeFrequency`, and `priority` (`1.0` for `/`, `0.8` for primary pillar pages).
2. **Robots Convention (`app/robots.ts` or `src/app/robots.ts`):**
   - Declares crawl rules (`userAgent`, `allow`, `disallow`).
   - Points explicitly to the absolute sitemap URL (`sitemap: 'https://example.com/sitemap.xml'`).

### Step 3: OpenGraph & Social Cards
1. Verify `openGraph` declares `type`, `locale`, `url`, `siteName`, and explicit `images`.
2. Image URLs must resolve to absolute HTTPS URLs with explicit dimensions (`width: 1200`, `height: 630`, `alt`).
3. Set `twitter.card` to `summary_large_image` when sharing rich preview cards.

### Step 4: Geographic & Structured Disambiguation (Local / Regional Sites)
When targeting local or regional search, declare ISO region and coordinate metadata as appropriate (`geo.region`, `geo.placename`, `geo.position`, `ICBM`) and verify structured JSON-LD (`@context`, `@type`) matches visible page content.

### Step 5: Anti-Doorway Architecture
1. Avoid thin programmatic doorway routes targeting synthetic keyword permutations or near-duplicate neighborhoods.
2. Consolidate regional or topical coverage into substantial pillar pages and the canonical root landing page.
3. Require every public indexable route to deliver substantive, route-specific value (unique specifications, original media, and dedicated answers) rather than template-swapped boilerplate.

---

## 2. Invariant Constraints

1. **No Relative URLs in OpenGraph or Canonicals:** Crawlers fail on relative image and canonical URLs; `metadataBase` or explicit HTTPS absolute URLs are required.
2. **Zero Orphan Indexable Pages:** Every public indexable route must be reachable from the sitemap and internal navigation.
3. **Canonical Consistency:** Trailing slash convention (`trailingSlash: false|true`) and `www`/apex host must match across canonical tags, redirects, sitemap entries, and internal links.
