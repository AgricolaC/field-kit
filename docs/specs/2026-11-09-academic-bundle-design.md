# Türkçe Akademik Kasa + field-kit

## Amaç ve görüşme kanıtı
Kullanıcı röportaj yapıldıktan sonra aynı pakette field-kit hazırlanmasını istedi. İlk kullanıcı Windows, Obsidian ve Antigravity/Codex/T3 kullanacak; bu araçlarda yeni. Üniversitede tarih ve felsefe okuyor, akademik makale okuyor ve yazıyor. Güçlükler: makalenin yapısı, kaynak taraması, kaynakları bir arada tutma ve planlı çalışma. İngilizce düzeyi B2–C1 olarak bildirildi. Okuma/yazma/konuşma önceliği, atıf sistemi, Zotero, süreler ve teslim tarihleri bilinmiyor.

## Karar
Mevcut Türkçe vault dağıtımını yeniden kullan. Aynı ZIP içinde `Obsidian-Vault-TR/` ve `Field-Kit/` olsun; kökte tek `Setup.cmd` ve Türkçe başlangıç kılavuzu bulunsun. Bu, field-kit'in akademik kullanım için uyarlanmış seçkisidir; tüm 115 becerinin dağıtımı değildir. Genel bilgisayar ayarlarına veya mevcut kullanıcı becerilerine dokunmaz.

`core` bir başlangıç/görüşme becerisi; `research` planlı akademik yazım, kaynak bulma, literatür sentezi, atıf, eleştirel okuma, taslak değerlendirme ve akademik İngilizce; `craft` anlatım düzeltme sağlar. Mevcut vault öğrenme ve yaşam motoru korunur. Yeni beceriler `.agents/skills/` altında normal dizinlerdir. Mevcut flow, bu beceriler bulunduğunda bunlara yönlendirir.

## Akademik sınır
Tarih ve felsefeye deneysel IMRaD, PICO, GRADE veya DOI zorunluluğu dayatma. Kitap, baskı, çeviri, arşiv künyesi ve sayfa/folio/standart bölüm yerlerini destekle. Kanıtın bulunması, tam metnin okunması ve iddianın desteklenmesi farklı aşamalardır. Literatür taramasının kapsamını ve arama izini kaydet; tamamlanmamış taramayı sistematik diye sunma. Kullanıcının tezini ve bağımsız dil denemesini onaylanmış veri gibi uydurma.

## Tek kaynak ve kişiselleştirme
Kaynak metinler `10_Literature/`, kalıcı kavramlar `20_Concepts/`, çalışma planı/taslak/kanıt tablosu `30_Academic Operations/` altında yaşar. Akademik tercihler tek bir Markdown notunda tutulur. İlk kullanıcıya ilişkin ön bilgiler bir başlangıç profili adayında yer alır; başka kişiye otomatik kimlik veya hedef atamaz. Kullanıcı ilk oturumda doğrular. İngilizce etkinlikleri gerektiğinde İngilizce, açıklama ve kurulum Türkçe olur.

## Dağıtım ve kurulum
Kaynaklar açık bir seçim manifestosuyla paketlenir; kişisel vault kopyalanmaz. Kaynak beceri ilişkileri ve hash'leri paketlenir, uyarlamalar açıkça belirtilir. ZIP yalnızca beklenen dosyaları ve tam hash eşleşmesini kabul eder. Symlink, hedef doluluğu, kişisel veri eklenmesi ve yol kaçışı reddedilir. Kurulum yalnızca bu kasaya dosya kopyalar; çakışan beceriyi değiştirmeden hata verir. Kullanıcı notları ve geçmiş korunur. Makine makbuzu `.understory/` içindedir. Kurulum tekrar çalışabilir ve klasör taşınabilir.

## Kabul
Temiz üretim ve kurulum, tekrar çalıştırma, taşınma, değiştirilmiş not, beceri çakışması, symlink, zararlı manifest yolu, eksik/değişmiş kaynak ve kirlenmiş ZIP testleri. Eski vault testlerini yeniden çalıştır. CLI kontrol modu salt okunurdur. Gerçek Windows CMD, Obsidian ve üç istemci/model oturumu bu makinede doğrulanamaz; kabul kılavuzunda açıkça bekleyen olarak yazılır. Model davranış senaryoları çalıştırılmış test diye raporlanmaz.
