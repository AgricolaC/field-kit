# Turkish NLP and Regional Search Retrieval Rules

Turkish search queries have distinct linguistic and morphological properties that break standard Anglo-American keyword strategies.

## 1. Character Folding and ASCII Normalization

Turkish contains characters that collapse unpredictably under standard ASCII lowercasing:
- Dotless `ı` and dotted `i` (`I` -> `ı`, `İ` -> `i`).
- Sibilants and fricatives: `ç`, `ğ`, `ö`, `ş`, `ü`.

Mobile users frequently type queries on English keyboards without Turkish diacritics:
- `bahcelievler oto yikama` instead of `Bahçelievler oto yıkama`
- `cankaya pasta cila` instead of `Çankaya pasta cila`
- `kapali otopark abonelik` instead of `kapalı otopark abonelik`

### Engineering Rules
1. Store all on-page HTML, meta descriptions, and JSON-LD in clean UTF-8 with proper Turkish diacritics.
2. Search engines automatically map ASCII input to Turkish UTF-8 tokens, but semantic headings must retain natural Turkish syntax.
3. Never artificially strip characters in prose to match ASCII search queries.

## 2. Agglutinative Morphology and Suffix Compounding

Turkish forms grammatical relations by appending suffixes to word stems:
- Locative (`-de`, `-da`, `-te`, `-ta`): *Bahçelievler'de otopark*, *Çankaya'da boya koruma*.
- Ablative (`-den`, `-dan`): *7. Cadde'den otoparka iniş*.
- Genitive (`-in`, `-ın`, `-un`, `-ün`): *aracın seramik kaplaması*.

English keyword matchers treat each word as an isolated token. Turkish search tokens often combine the target geography and preposition into a single token (*Bahçelievler'de*).

### Engineering Rules
1. In Schema.org structured data, isolate geographical entities strictly to base forms inside `areaServed`:
   ```json
   "areaServed": [
     { "@type": "AdministrativeArea", "name": "Bahçelievler" },
     { "@type": "AdministrativeArea", "name": "Çankaya" }
   ]
   ```
2. In on-page copy, use natural inflected Turkish (*"Bahçelievler'de kapalı otopark"*). Modern search engines parse the lemma (*Bahçelievler*) accurately when the surrounding context confirms the commercial intent.

## 3. Colloquial vs. Technical Synonym Bridging

The automotive service vocabulary in Turkey contains a sharp divide between mass-market terms and technical detailing terms:

| Public / High-Volume Query | Technical / Studio Offering | Strategy |
|---|---|---|
| **Oto Kuaför** | Detaylı İç Hijyen & Koltuk Yıkama | Use "Oto Kuaför" in FAQ questions and metadata; explain the deep chemical-free steam process in body copy. |
| **Pasta Cila** | Mikron Seviyesinde Boya Restorasyonu | Capture "Pasta Cila" intent; differentiate by explaining clearcoat measurement in microns to prevent paint burn. |
| **Oto Yıkama** | Fırçasız / Çift Kova PH-Nötr Yıkama | Match "Oto Yıkama" queries; specify touchless, scratch-free hand washing to attract luxury vehicle owners. |
| **Otopark** | 24/7 Güvenlikli Kapalı Otopark | Target neighborhood parking pain points (hail protection, tight street parking, walking proximity). |

Ignoring colloquial terms like *oto kuaför* or *pasta cila* eliminates up to 60% of qualified local search volume.

## 4. Google Business Profile Turkish Category Mappings

Google Business Profile translates categories from English master taxonomies into Turkish. Translating without checking live Google Maps classification creates severe ranking penalties:

| Intended Service | Correct Turkish Category | Dangerous Category Trap | Penalty |
|---|---|---|---|
| Full-service hand wash and interior wash | `Oto Yıkama` | `Self-servis oto yıkama` | Disqualifies business from drop-off wash intent matching. |
| Micron paint correction, PPF, ceramic coating | `Oto Bakım ve Onarım Servisi` or `Oto Kuaför` | `Oto Yedek Parça Mağazası` | Misclassifies service facility as a retail store. |
| Secure indoor parking facility | `Kapalı Otopark` | `Otopark` (generic street lot) | Hides covered/gated hail protection attributes. |
