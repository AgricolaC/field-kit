# Görüşme Yanıtları

`vault_setup.py onboard --answers - --json` stdin üzerinden JSON alır. Şema anahtarları teknik arayüzdür; değerleri kullanıcıdan Türkçe al. Her çağrı yalnızca o ana kadar alınan alanları içerebilir.

```json
{
  "name": "Kullanıcının verdiği ad",
  "habits": [{"id": "kitap", "label": "Kitap okumak"}],
  "effort-enabled": false,
  "review-cadence": {"weekly": "pazar", "quarterly": true},
  "operator-rules": "Kullanıcının kendi sözleriyle sınırları.",
  "study-policy": "Kullanıcının onayladığı çalışma ve geri bildirim tercihleri.",
  "first-pursuit": {
    "title": "Kullanıcının seçtiği konu",
    "kind": "interest",
    "objective": "Kullanıcının kendi amacı"
  }
}
```

Bu bir şema örneğidir, önceden verilmiş kişisel yanıt değildir. `kind`, `interest` veya `pursuit` olur. Son tarih varsa yalnızca pursuit için `target-date: YYYY-MM-DD` kullan. Kullanıcıdan gelmeyen tarihi ekleme.

`schedule`, `day-kinds`, `weekday-kinds`, `commitments` alanlarını içerir. Her gün türünde `deep`, `build`, `retrieval`, `maintenance` dakikaları bulunur; haftanın yedi günü `mon`–`sun` anahtarlarıyla türlere bağlanır. Süreler kullanıcı tarafından seçilir. Bağlı yükümlülükler mevcut motor sözleşmesini izler: `what`, `days`, `at`, `minutes`, `counts`, gerekirse `soft`.

Kalıcı seçimler profil, kendi kuralları, çalışma politikası ve Yaşam Atlasındadır. `onboarding.json` seçimlerin ikinci kopyasını değil, dosya hash'lerini ve görüşme ilerlemesini tutar. Farklı bir kullanıcıyı aynı mevcut kasanın üzerine kurma; yeni bir ZIP aç.
