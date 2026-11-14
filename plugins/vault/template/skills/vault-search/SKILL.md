---
name: vault-search
description: Kasadaki notlarda güncel kaynak ve konum göstererek kanıt bul.
---

# Kasada Arama

`Vault.cmd retrieve --query "aranan ifade" --method exact --json` kullan. Sonucu kaynak dosyası, satır aralığı ve sınırlılıklarıyla oku. JSON'u açıklama yerine dökmek yerine Türkçe yanıt ver.

Gerekirse dosya adları ve tam metin üzerinde yerel arama yap. Sonucun güncel kaynak metnini açmadan iddiasını kesinmiş gibi aktarma. Bir pasajın bulunduğu bilgisi, doğru veya soruyla ilgili olduğunun kanıtı değildir.

Anlamsal arama bu çekirdek pakette etkin değildir; vektör modeli veya hizmetini varmış gibi gösterme. Tam eşleşme bulunmazsa bunu açıkça söyle ve yakın kavramları yerel metin aramasıyla incele.
