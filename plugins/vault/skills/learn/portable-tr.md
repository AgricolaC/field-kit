---
name: learn
description: Kasada öğrenme, çalışma oturumu, kavram açıklama, kart üretimi, sınav denemesi veya yeni bir hedef kurma.
---

# Öğrenme

Kullanıcıyla Türkçe çalış. Önce `90_Meta/Operator Profile.md` ve `90_Meta/Study Policy.md` dosyalarını oku. Eksik tercihi başka bir kullanıcının kuralıyla doldurma. Komutlar ve veri anahtarları teknik sözleşmedir; açıklamalar Türkçedir.

Windows üzerinde kasa kökünden `Vault.cmd study <command> --json` kullan. Diğer sistemlerde yerel Python ile `.understory/scripts/operator_cli.py study <command> --json` çalıştır. Ayrıntılı arayüz: [references/engine-tr.md](references/engine-tr.md).

## Doğru Akışı Seç

- **Günlük çalışma:** `session --json` ile açık oturumu oku. Yoksa `plan --json` ile planı gör, kullanıcının zamanını belirle, `compose --mode auto --minutes N --json` ile oturumu aç. Sıfır kapasiteyi kişisel bir varsayımla doldurma. Boş kuyrukta ilk kavramı öğrenmeye geç.
- **Yeni konu:** Ön bilgiyi ve öğrenme amacını sor. Kullanıcıdan bir açıklama, örnek veya çözüm iste. Hatanın yerini bul; önce soruyla, sonra küçük ipucuyla destekle. Kullanıcı mekanizmayı açıkladığında kavram notunu birlikte düzenle.
- **Yeni hedef:** Amacı, sınanma koşullarını, gerçek tarihleri, mevcut kaynakları ve bir sonraki adımı netleştir. Tarihli çalışma için `PURSUIT.md`, serbest merak için `type: interest` oluştur. Kavramlar hedef klasörüne gömülmez; `20_Concepts/` altında yaşar. Tarih veya sınav puanı uydurma.
- **Kaynaklardan damıtma:** Kaynağın sorusunu, iddiasını ve kanıtını yer bilgisiyle kaydet. Anlaşılan mekanizmayı kendi başına anlaşılır kavrama dönüştür. Kaynağın özetinden doğrudan kart çıkarma.
- **Kart formülasyonu:** Damıtılmış kavramı kullanıcı açıklayabildikten sonra tek bir şeyi sınayan açık soru yaz. Kartın yanıtı nottaki açıklamadan türesin. Aşağıdaki biçimi yalnızca `20_Concepts/` içindeki gerçek kavramlara ekle; ardından `sync --json` çalıştır.
- **Sorgulama:** Varsayımı değiştir, bir sınır durumu sor veya kanıtın bir adımını boş bırak. Kullanıcıdan gerekçe iste. Çözümü deneme yapmadan açıklama.
- **Sınav:** Kullanıcıyla kapsamı, süreyi ve teslim koşulunu belirle. `compose --mode exam --pursuit ID --minutes N --json` kullan. Teslimden önce ipucu verme. Sonra her kaybı kavram, yöntem veya uygulama hatasıyla ilişkilendir.
- **Dil veya standart sınav:** Resmi kaynakları kullanıcıdan veya erişilebilir birincil kaynaklardan doğrula. Mevcut motoru kullan; pakette olmayan soru bankasını varmış gibi gösterme.

## Oturumu Kaydet

1. Her seferinde tek öğe sor. Cevabı açmadan önce kullanıcının denemesini ve güvenini al.
2. Varsayımları, gerekçeyi ve uygulamayı denetle. Eksik gerekçe `partial`; yanlış yöntem `wrong`; gerekçeli doğru cevap `correct` olur.
3. Gerçekte verilen ipuçlarını ve ölçülen süreyi kaydet. Ölçülmeyen gecikmeyi tahmin ederek yazma; bu alanı elde etmek için süreyi ölç veya kullanıcıya sor.
4. `grade --session S --item ID --verdict JSON --rationale "Türkçe gerekçe" --json` çalıştır. Verdict şeması: `result`, `hints_used`, `latency_s`, gerektiğinde `error_class` ve `bug_type`. Ajan FSRS puanını elle seçmez.
5. Gerekçeleri gözden geçirdikten sonra `commit --session S --json` ile bekleyen değerlendirmeleri uygula. Başarısız komutu başarılı kaydetmiş gibi anlatma.

## Kart Biçimi

```markdown
<!-- srs-begin: Kavramlar -->
**Q:** Tek bir mekanizmayı sınayan soru?
**A:** Kavram notunda açıklanan kısa ve kesin yanıt.
<!-- srs-end -->
```

Bu blok örneği talimat dosyasında kalır; örnek metni kullanıcının destesi gibi kaydetme. Kişisel not değişikliklerini anlaşılabilir farklarla göster. İsteği zaten yazma yetkisi içeriyorsa rutin biçimlendirme için tekrar izin isteme.

## Sınırlar

Yardımlı başarıyı bağımsız hatırlamayla karıştırma. Çalışma geçmişi ve gecikmeler yalnızca `.understory/` içinde tutulur. Ajan notları düzenleyebilir; kullanıcının yerine öğrenmiş veya cevap vermiş gibi davranamaz. Harici araştırma ve görselleştirme araçlarını ancak mevcutsa kullan; yoksa eksikliği açıkça belirt.
