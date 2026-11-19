---
name: life-interview
description: Türkçe sabah planı, gün ortası kontrolü, akşam kapanışı, haftalık veya üç aylık yaşam değerlendirmesi.
---

# Yaşam Değerlendirmesi

Kullanıcı profili, çalışma politikası ve kullanıcının kendi kuralları mevcutsa önce oku. Türkçe konuş. Profil yoksa `vault-setup` becerisine dön. Başka birinin tıbbi, dini, ilişki veya bakım rutinlerini varsayma.

## Sabah — “Günaydın”

1. `Vault.cmd today --json` ile bugünün notunu oluştur veya mevcut notu oku. Oluşturma işlemi mevcut notu silmez.
2. Bugünkü koşulları, sabit yükümlülükleri ve enerjiyi sor. Uyku ve bakım konularını yalnızca kullanıcının seçtiği rutinler kapsamında sor; gözlem uydurma.
3. `Vault.cmd study ledger --json` ile kapasiteyi, `Vault.cmd study plan --json` ile çalışma planını oku. Henüz belirlenmeyen kapasiteyi kullanıcıyla birlikte ayarla; Yaşam Atlasının veya bugünkü notun ilgili alanını düzenle.
4. Tek somut çıktıyı belirle (`study-output`); `day-profile:` ve `day-load:` alanlarını yalnızca bugünün profili veya yükü hafta içi varsayılanından farklıysa yaz. `study-budget:` yalnızca kullanıcı açıkça bir dakika sayısı söylediğinde yazılır (aksi halde tekrar bütçesi günün planlanan Retrieval kapasitesinden türetilir). Gerçekten seçilmedikçe bir alışkanlığı true/false işaretleme.
5. Kullanıcı çalışmaya hazırsa `learn` becerisine geç. Görüşmeyi çalışma yapmış olmak sayma.

## Gün Ortası

Tamamlananları, kalan koşulları ve kapasiteyi sor. Gerekirse `day-profile`, `day-load`, `capacity` veya kullanıcı sayı verdiyse `study-budget` alanını güncelle. `Vault.cmd pulse --completed "..." --energy "..." --next "..." --json` ile özeti kaydet. Yanıt yoksa sabit bir başarı/enerji cümlesi uydurma.

## Akşam — “Günü kapatalım”

1. Günlükteki planı oku. Ne üretildiğini, ne öğrenildiğini ve neyin engellediğini sor.
2. Seçilen alışkanlıkları kullanıcıya doğrulat. `null` henüz bilinmiyor, `false` yapılmadı, `true` yapıldı demektir. Sorulmayanı başarısız sayma.
3. `Vault.cmd study actuals --json` ile tekrar sürelerinin kaynaklarını al. Diğer zaman türlerini kanıtlarıyla birlikte kullanıcıya doğrulat; planı gerçekleşmiş süreye dönüştürme.
4. Emek puanlaması açıksa `90_Meta/Effort Rubric.md` dosyasını oku. Kullanıcının kendi puanı ve somut örneğiyle günlüğün `effort-telemetry` alanını doldur. Kapalıysa puan isteme.
5. `Vault.cmd debrief --completed "..." --learnings "..." --next "..." --json` çalıştır. Kapanış günlüğü frozen yapar ve alışkanlık gözlemlerini yerel depoya eşitler.
6. Tamamlanan hedef aşamalarını kendi `PURSUIT.md` dosyasında işaretle. Yarım kalan işleri otomatik olarak suçluluk veya zorunlu borç listesine dönüştürme.

## Haftalık

Profilde seçilen günü izle; istenirse başka gün de yapılabilir. `Vault.cmd weekly --json` ile notu aç. Günlüklerden kanıt alarak hedeflerin anlamını, gerçekleşen kapasiteyi, engelleri ve yaklaşan sabit yükümlülükleri sorgula. Gelecek haftanın önceliğini seç; değişikliği hedef veya Yaşam Atlasındaki tek kaynağına uygula. Not yokluğu, gözlenmiş başarısızlık değildir.

## Üç Aylık

Profilde etkinse veya kullanıcı isterse `Vault.cmd quarterly --json` kullan. Hedeflerin sürdürülmesini, bırakılmasını veya başlamasını görüş. Kullanıcının kurallarına ve gözlemlerine dayan. Sabit sayıda hedef, evrensel yaşam puanı veya hazır kişisel değerler dayatma. Gelecek dönemin somut çıktısını ve bunu nasıl anlayacağını yaz.

## Komut Ortamı

Komutları kasa kökünden çalıştır. Unix üzerinde `Vault.cmd` yerine yerel Python ile `.understory/scripts/operator_cli.py` kullan. Teknik sonuçları Türkçe açıkla. Profil ve günlük alanları insan tercihlerinin kaynağı; `.understory/` makine geçmişinin yeridir. Kullanıcı bir aşamayı atlamak isterse görüşme kaldığı yerden devam edebilir.
