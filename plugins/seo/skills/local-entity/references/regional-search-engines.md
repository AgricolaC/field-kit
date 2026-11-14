# Regional Search Engines and Map Ecosystems

Local search landscape outside the Anglo-American market differs significantly from standard US benchmarks.

## Map Provider Distribution

US benchmarks assume Google Maps holds 70% share and Apple Maps holds 25%. In regions like Turkey, Eastern Europe, and parts of the Mediterranean, the split is tripartite:

1. **Google Maps (80% general mobile search)**: Primary engine for mobile web, Local Pack, and intent discovery.
2. **Yandex Haritalar and Yandex Navigasyon (15% to 25% in-car driving share)**: Strong presence in metropolitan automotive navigation due to early integration with municipal traffic sensors, speed camera alerts, and commercial driver fleets. Drivers searching for parking (*kapalı otopark*) or car wash (*oto yıkama*) while operating a vehicle frequently search inside Yandex Navigasyon.
3. **Apple Maps and Apple Business Connect (affluent segment anchor)**: Standard default for iOS users, Apple CarPlay, and Siri voice queries. Critical for high-ticket services like 9H ceramic coating and paint protection film.

## Multi-Engine Ingestion Pipeline

AI retrieval engines do not all query Google Business Profiles directly.

| AI / Search Engine | Data Sources Used for Local Grounding | Verification Action |
|---|---|---|
| **Google Gemini** | Google Knowledge Graph, Google Business Profile, LocalBusiness Schema | Claim and verify Google Business Profile. Maintain Schema.org JSON-LD. |
| **ChatGPT / Copilot** | Bing Web Index, Bing Places for Business, Yelp directory | Claim Bing Places for Business. Ensure server-rendered HTML text. |
| **Apple Intelligence / Siri** | Apple Business Connect, Apple Maps entity database | Claim Apple Business Connect. Complete business hours and category attributes. |
| **Perplexity** | Live web crawler, index SERP APIs, localized discussion threads | Clean semantic HTML, FAQPage schema, crawlable robots.txt. |

## Regional Citation Ecosystem

Anglo-American citations (Yelp, Angi, YellowPages.com, Better Business Bureau) have negligible authority in Turkey and regional markets. Valid local citations are:

1. **Google Business Profile**: Primary ranking signal for Google Search and Maps.
2. **Apple Business Connect**: Primary ranking signal for Apple Maps and Siri.
3. **Yandex Haritalar (Yandex Business)**: Primary signal for Yandex Navigasyon.
4. **Bing Places for Business**: Primary signal for Bing, Windows, ChatGPT, and Copilot.
5. **Foursquare / Swarm**: Supplies location data to legacy automotive head units and third-party apps.
6. **Sarı Sayfalar (Yellow Pages Turkey)**: Historical directory used by enterprise data aggregators.

## Place ID and Entity Reconciliation

When a business opens at a location previously occupied by a competitor or prior entity:

1. Never create a new duplicate Google Maps listing if the physical facility continues the same broad commercial function.
2. Verify ownership of the canonical Google Place ID to inherit historical trust, review age, and geographic authority.
3. Add a quiet entity reconciliation bridge in the website footer and FAQ schema:
   "Operating at [Address] (formerly [Previous Entity]), providing [Current Services]."
4. Update business attributes and categories on Google, Apple, Yandex, and Bing simultaneously to prevent algorithmic divergence.
