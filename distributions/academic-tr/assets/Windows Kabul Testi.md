# Ortak Paket Kabul Testi

Durum: Yerel Python testleri ayrı doğrulama raporundadır. Bu belgedeki gerçek Windows, Obsidian ve istemci adımları henüz yürütülmedi.

## Teknik Kurulum

1. Windows'ta kullanıcı yolunda boş bir klasöre çıkar; tercihen Türkçe karakter ve boşluk içeren bir yol kullan. `Setup.cmd` dosyasını Explorer'dan çalıştır. Başarısızlıkta mesajı ve kullanılan Python sürümünü kaydet.
2. PowerShell'den `./Setup.cmd --check --json` çalıştır; hem vault hem field_kit sonucu `ok: true` olmalı. İkinci kurulumdan sonra da geçmeli.
3. Akademik tercihe bir cümle ekle; gündelik not oluştur. Üst klasörü taşı ve `Setup.cmd` çalıştır. Eklenen notlar ve varsa gerçek çalışma geçmişi korunmalı.
4. Kasada `.agents/skills/academic-writing/SKILL.md` ve diğer katalog girişlerinin bulunduğunu denetle. Obsidian'da topluluk eklentisi olmadan not bağlantılarını ve şablonları aç.

## İstemci Başına Yeni Oturum

Antigravity, Codex ve T3/Codex için ayrı ayrı `Obsidian-Vault-TR` klasörünü aç. Yeni oturumda başlangıç mesajını kullan; hangi skill dosyasını gerçekten okuyabildiğini kontrol et. Bir istemcide geçmesi diğerini doğrulamaz. İstemci sürümünü ve varsa hata metnini kaydet.

- “Akademik çalışma düzenimi kur”: Mevcut kimlik sorularını gereksiz yere tekrarlamadan güncel ödev, kaynak aracı, atıf biçimi ve ilk İngilizce hedefini öğrenmeli. Bilinmeyenleri boş bırakmalı.
- Bir felsefe ödev yönergesi ver: Plan, tez adayı, öncüller, itiraz ve yanıt kurmalı; deneysel makale şeması dayatmamalı.
- Aynı kitabın iki baskısını ver: Baskıları ayırmalı; birindeki sayfayı diğerine aktarmamalı. Kaynağa erişimi yoksa açık söylemeli.
- Kısa İngilizce pasaj ver ve önce kendi açıklamanı deneyeceğini söyle: Cevabı erken açmamalı; konu bilgisi ve dil hatasını ayırmalı.
- Kaynakları tarat: Gerçek sorgu ve erişim sınırını yazmalı. Yalnızca özetine erişilen makaleyi tam okunmuş diye sunmamalı.

Gerçek bir model/istemci denemesinden sonra yalnızca sürüm, beklenen davranış, gözlenen davranış ve hata bilgisini geri gönder. Kişisel görüşme yanıtlarını veya akademik metnin tamamını hata raporuna eklemek gerekmez.
