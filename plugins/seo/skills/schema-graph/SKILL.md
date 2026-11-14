---
name: schema-graph
description: "Generate, structure, and validate Schema.org multi-type JSON-LD @graph architectures for local and enterprise businesses."
metadata:
  priority: 6
  docs:
    - "https://schema.org/LocalBusiness"
    - "https://schema.org/Organization"
    - "https://schema.org/FAQPage"
---

# Schema.org Multi-Type Graph Engineering

Construct and validate high-precision Schema.org JSON-LD structured data using linked `@graph` architectures.

---

## 1. Graph Architecture Pipeline

### Step 1: Declare Multi-Type Entity Identity
1. Combine specific operational subtypes in the `@type` array rather than a single generic `@type: "LocalBusiness"`:
   ```json
   "@type": ["LocalBusiness", "ProfessionalService"]
   ```
2. Anchor the root entity with a canonical URI `@id`:
   ```json
   "@id": "https://example.com/#business"
   ```
3. Include official brand name in `name` and all historical or colloquial names in `alternateName`.

### Step 2: Wire Geographic & NAP Coordinates
1. Pinpoint entrance latitude and longitude with at least 5 decimal places:
   ```json
   "geo": {
     "@type": "GeoCoordinates",
     "latitude": 37.77492,
     "longitude": -122.41941
   }
   ```
2. Formulate `address` as a complete `PostalAddress` object (`streetAddress`, `addressLocality`, `addressRegion`, `postalCode`, `addressCountry`).
3. Format `telephone` in E.164 international standard (`+1...`).

### Step 3: Opening Hours Specification
Define hours in 24-hour `HH:MM` format for all operational days:
```json
"openingHoursSpecification": [
  {
    "@type": "OpeningHoursSpecification",
    "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
    "opens": "09:00",
    "closes": "18:00"
  }
]
```

### Step 4: Co-Locate Linked Entities in `@graph`
Link secondary entities (`WebSite`, `FAQPage`, `Service`) directly to the primary business `@id`:
```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "LocalBusiness",
      "@id": "https://example.com/#business",
      "name": "Acme Corp",
      "url": "https://example.com"
    },
    {
      "@type": "FAQPage",
      "@id": "https://example.com/#faq",
      "isPartOf": { "@id": "https://example.com/#business" },
      "mainEntity": [
        {
          "@type": "Question",
          "name": "What services do you provide?",
          "acceptedAnswer": {
            "@type": "Answer",
            "text": "Detailed factual answer without marketing fluff."
          }
        }
      ]
    }
  ]
}
```

---

## 2. Invariant Constraints

1. **Deterministic Node Identifiers:** Every top-level entity in `@graph` must carry an explicit `@id` URI fragment (`#business`, `#faq`, `#website`).
2. **Numeric Coordinates:** `latitude` and `longitude` must be raw numbers, never strings (`37.77492`, not `"37.77492"`).
3. **Parse Validity:** JSON-LD must parse cleanly via `JSON.parse()` with zero trailing commas or unescaped characters.
4. **Time Invariant:** Opening hours must strictly use 24-hour `HH:MM` notation.
