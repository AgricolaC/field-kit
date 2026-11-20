---
name: flow
description: Kasada yapılacak işi uygun kurulum, öğrenme, yaşam, kaynak işleme, arama veya bakım akışına yönlendir.
---

# Yönlendirici

Türkçe konuş. Önce bu kasanın kök `AGENTS.md` dosyasını uygula. Yalnızca paket içindeki becerileri mevcut kabul et.

Kurulum tamamlanmamışsa veya kullanıcı “Bu kasayı benimle kur” derse [vault-setup](../vault-setup/SKILL.md) becerisini oku. Kurulum durumunu yerel Python ile `.understory/scripts/vault_setup.py status --json` komutundan al.

- Öğrenme, çalışma, kart, sınav veya yeni hedef: [learn](../learn/SKILL.md).
- Günaydın, gün ortası, akşam kapanışı, haftalık veya üç aylık değerlendirme: [life-interview](../life-interview/SKILL.md).
- Kaynak metnini içeri alma, PDF çıkarımı veya not yığını: [vault-ingest](../vault-ingest/SKILL.md).
- Kasada kanıt veya not bulma: [vault-search](../vault-search/SKILL.md).
- Kırık bağlantı, eksik dosya veya motor sorunu: [vault-health](../vault-health/SKILL.md).

Birden fazla akış gerekiyorsa amaca katkısına göre sırala. Eksik araç için gerçekleşmemiş işlem anlatma. Kullanıcının öğrenme denemesini, clerical düzenleme ve kişisel görüşmeden ayrı tut. Erişilemeyen kişisel geçmişi uydurma.

## Akademik field-kit varsa

Aşağıdaki becerileri yalnızca karşılık gelen dosya kasanın `.agents/skills/` dizininde mevcutsa kullan. Ek paket yoksa mevcut vault akışlarıyla devam et; olmayan beceriyi okuduğunu söyleme.

- “Akademik çalışma düzenimi kur”, ilk kullanım veya akademik tercih görüşmesi: `field-kit/SKILL.md`.
- Ödev/makale planı, tez, argüman iskeleti, bölüm taslağı: `academic-writing/SKILL.md`.
- Yeni akademik kaynak bulma: `paper-lookup/SKILL.md`; kaynakları tematik karşılaştırma: `literature-review/SKILL.md`.
- Künye, baskı, kaynakça veya atıf: `literature-review/SKILL.md` (`references/citations.md`).
- Tarihsel kaynak veya felsefi argüman çözümleme: `critical-reading/SKILL.md`; bir taslağı değerlendirme: `peer-review/SKILL.md`.
- İngilizce akademik okuma/yazma geliştirme: `academic-english/SKILL.md`. Genel öğrenme ve tekrar motoru `learn` üzerinden yürür.
- Anlamı koruyarak anlatımı düzenleme: `unslop/SKILL.md`.

Temel kasa görüşmesi tamamlandıktan sonra akademik tercih notu mevcut ve `setup-status: pending` ise güncel isteğe uygun anda `field-kit` görüşmesini öner. İstenen işi gereksiz bir görüşmeyle bloke etme. İlk bağımsız dil denemesini açıklama vererek erken bitirme.
