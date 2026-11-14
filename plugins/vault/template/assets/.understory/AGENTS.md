# Makine Katmanı

Teknik kurulum, görüşme ilerlemesi, inceleme geçmişi ve veritabanları burada tutulur. Kalıcı kullanıcı tercihleri Markdown notlarındadır.

- Tekrarlanan işlemler veri kaybettirmemeli; değişmemiş gözlem hash'leri atlanmalıdır.
- Yerel hesaplama ve depolama esastır. Normal motor kullanımı bulut veritabanı gerektirmez.
- FSRS değerlendirmelerini yalnızca motor komutlarıyla kaydet. SQL ile elle inceleme geçmişi üretme.
- Kurulum, yorumlanmamış ham kaynaklardan kart veya sahte değerlendirme üretmez.
- `release.json` dağıtımın dosya manifestosudur. `setup.json` teknik ortamın; `onboarding.json` görüşme ilerlemesinin makine kaydıdır.
- `scripts/` dağıtım kopyasıdır. Kaynak geliştirme deposunda düzeltilir, sonra yeni paket üretilir.

Kontrol: yerel Python ile `scripts/vault_setup.py check --json`. Depo tanısı: `Vault.cmd doctor --json`.
