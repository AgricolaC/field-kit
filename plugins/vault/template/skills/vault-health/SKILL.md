---
name: vault-health
description: Türkçe kasanın teknik kurulumunu, veritabanlarını ve not bağlantılarını denetle.
---

# Kasa Bakımı

Kurulum için yerel Python ile `.understory/scripts/vault_setup.py check --json`; veritabanları için `Vault.cmd doctor --json` çalıştır. Tanı koyarken mevcut veriyi sıfırlama veya yeniden indeksleme yapma.

Bağlantılar için `Vault.cmd health` kullan. Bu tarama `.understory/` altında rapor üretir; onarım yapmaz. Kullanıcı onarım isterse ilgili dosya ve bağlantı farkını incele. `--fix` kırık bağlantıları kaldırabilir; önerdiğin değişikliği görmeden bu seçeneği kullanma.

Eksik notu otomatik silinecek bağ sayma; isim değişikliği veya hedef hatasını araştır. Yetim kavramları ilgili haritaya bağla. Genel biçimlendirme ve metadata sürtünmesini üstlen, kaynak iddiasını veya kullanıcının kişisel tercihini değiştirme.
