# Case Study Reference: Turkish Local Pack & Automotive SEO

> Historical case study and regional reference fixture extracted from `bumexgarage.com` (Bahçelievler, Çankaya, Ankara).

---

## 1. Regional Metadata Configuration

```ts
// Root metadata template
export const metadata = {
  metadataBase: new URL('https://bumexgarage.com'),
  title: {
    default: 'Bumex Garage — Bahçelievler Kapalı Otopark, Oto Yıkama & Detailing',
    template: '%s | Bumex Garage'
  },
  description: 'Bahçelievler 7. Cadde kapalı otopark, fırçasız oto yıkama ve seramik kaplama merkezi.',
  other: {
    'geo.region': 'TR-06',
    'geo.placename': 'Bahçelievler, Çankaya, Ankara',
    'geo.position': '39.9277018;32.8246501',
    'ICBM': '39.9277018, 32.8246501'
  }
};
```

---

## 2. Colloquial Vocabulary & Intent Synonyms

In Turkish localized automotive search, customers rarely use academic technical terminology. Balance formal branding with high-volume search phrases:

- *Oto kuaför* (Car detailing / interior deep clean)
- *Pasta cila* (Compound polishing & paint correction)
- *Fırçasız yıkama* (Touchless wash)
- *Kapalı otopark* (Covered secure parking facility)
- *Boya koruma & seramik kaplama* (Paint protection film & ceramic coating)

---

## 3. Multi-Engine Navigation Ecosystem

1. **Google Maps & Local Pack:** 32% weight on primary category (`Auto repair shop`, `Car detailing service`, `Parking garage`).
2. **Yandex Haritalar & Navigasyon:** Heavily used by drivers in Turkish metropolitan traffic for real-time routing. Ensure listing claim via Yandex Business.
3. **Apple Maps & CarPlay:** Siri voice search and in-car navigation via Apple Business Connect.

---

## 4. Deep Linguistic & Engine Guides

- [Turkish NLP, Diacritics & Agglutinative Morphology Rules](../../skills/local-entity/references/turkish-nlp-rules.md)
- [Regional Search Engines (Yandex, Apple, Bing)](../../skills/local-entity/references/regional-search-engines.md)

