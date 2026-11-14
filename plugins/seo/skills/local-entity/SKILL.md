---
name: local-entity
description: "Audit, optimize, and structure local physical business entities for Google Maps, Apple Maps, and AI retrieval engines."
metadata:
  priority: 6
  docs:
    - "https://developers.google.com/search/docs/appearance/structured-data/local-business"
    - "https://schema.org/LocalBusiness"
---

# Local Entity Optimization

Audit and structure physical business entities across Google Maps, Apple Maps, Bing Places, and localized AI answer engines.

---

## 1. Entity Optimization Pipeline

### Step 1: Category Architecture & Place ID Verification
1. Inspect the primary category on Google Business Profile: map it to the highest-margin commercial operation. Never set peripheral services as primary.
2. Fill up to four secondary category slots covering all on-site operational pillars.
3. Preserve established Place IDs (`ChIJ...`) during rebranding or acquisitions to retain accumulated authority and review velocity.

### Step 2: Enforce NAP Consistency Across Platforms
1. Compare Name, Address, and Phone (NAP) across website header, footer, JSON-LD, Google Business Profile, Apple Business Connect, and Bing Places.
2. Format telephone numbers in uniform international standard (E.164).
3. Ensure street addresses match municipal cadastre records without contradictory abbreviations.

### Step 3: Review Velocity Cadence
1. Establish a steady cadence of organic reviews (e.g. 1 review every 10–14 days) rather than burst spikes.
2. Deploy direct, frictionless review acquisition touchpoints (QR codes at physical checkout, automated digital follow-ups).
3. Strictly forbid review gating (filtering negative feedback before public review links).

### Step 4: Multi-Engine Coverage & Intent Synonyms
1. Claim verified profiles across Apple Business Connect (Siri & CarPlay) and Bing Places (Copilot / ChatGPT retrieval).
2. Balance official technical terminology with high-volume colloquial search terms in headings and FAQ copy.
3. For regional search engines and Turkish localized NLP guidance, consult [`references/fixtures/turkish-local-pack.md`](../../references/fixtures/turkish-local-pack.md), [`regional-search-engines.md`](references/regional-search-engines.md), and [`turkish-nlp-rules.md`](references/turkish-nlp-rules.md).

### Step 5: Entity Reconciliation
When migrating brands or acquiring historical locations:
1. Never delete established map listings to start fresh.
2. Maintain a machine-readable reconciliation statement in website footer and FAQs: *"Operating at [Address] (formerly [Previous Brand])."*
3. Add historical brand names to `alternateName` in the Schema.org JSON-LD graph.

---

## 2. Invariant Constraints

1. **Anti-Gating Invariant:** Never deploy preliminary screening surveys that redirect only positive ratings to public review platforms.
2. **Deterministic NAP Matching:** Exact zero-variance match between JSON-LD `address` / `telephone` and public directory listings.
3. **Preserve Established Place IDs:** Never discard an existing map authority entity during domain migrations.
