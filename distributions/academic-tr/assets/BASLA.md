# Türkçe Akademik Kasa ve field-kit

## Bir Defalık Kurulum

1. ZIP dosyasının tamamını yeni ve boş bir klasöre çıkar. Klasörün içinde `Setup.cmd`, `Field-Kit` ve `Obsidian-Vault-TR` birlikte kalsın.
2. Bu üst klasördeki `Setup.cmd` dosyasına çift tıkla. Python 3.10+ yoksa gösterilen bağlantıdan kur, sonra yeniden çalıştır. İlk bağımlılık kurulumu internet kullanır.
3. Obsidian'da **Klasörü kasa olarak aç** ile `Obsidian-Vault-TR` klasörünü seç.
4. Antigravity veya Codex'te aynı `Obsidian-Vault-TR` klasörünü çalışma alanı olarak aç. T3 kullanıyorsan bu klasörü proje yap ve Codex ile bir oturum aç. Hesaplar ve uygulamalar ayrı kurulur.
5. İlk mesaja aşağıdaki metni yaz.

> Önce AGENTS.md ve .agents/skills/flow/SKILL.md dosyalarını oku. Bu kasayı benimle kur; ardından akademik çalışma düzenimi kur. Bilmediğim tercihleri açık bırak.

Klasörleri ve dosyaları bu ilk aşamada yeniden adlandırma. Kasa ve Field-Kit klasörlerini birlikte taşırsan üst `Setup.cmd` ortamı yeniden hazırlar; notlar ve geçmiş yerinde kalır. Tam paketin yeni kullanıcıya dağıtımı için orijinal ZIP'i kullan; kişiselleştirilmiş kasayı başkasına gönderme.

## Bu Seçkide Neler Var?

- **core:** İlk akademik görüşme ve başlangıç rehberi; kasanın tek flow yönlendiricisiyle çalışır.
- **research:** Makale planı ve argüman yapısı, kaynak bulma, literatürü karşılaştırma, atıf denetimi, eleştirel okuma, taslak değerlendirmesi ve akademik İngilizce.
- **craft:** İddia ve atıfları koruyarak anlatım düzeltme.
- **vault:** Önceden hazırlanan yedi Türkçe öğrenme, yaşam, kurulum, kaynak işleme, arama ve bakım becerisi.

Bu dağıtım field-kit'in Türkçe akademik seçkisidir. Kaynak depodaki tüm eklentileri veya genel makine hook'larını içermez. Ayrıntılı beceri listesi `Field-Kit/catalog.json` içindedir. Windows üzerinde global beceri kurulumu, Bash, WSL veya yönetici izni gerekmez.

## İlk Çalışma

Bir ödev yönergesi veya okuduğun makaleyle gel. Ajan soruyu, somut çıktıyı ve gerçek teslim koşullarını sorar; bir plan ve argüman taslağı oluşturur. Kaynakları tek dizinde toplar ve hangi iddianın hangi metin yerine dayandığını görünür tutar. İngilizcede ilk hedefini birlikte seçersiniz; B2–C1 bilgisi kullanıcıyla doğrulanır.

Yeni becerilerin dosyaları kasanın `.agents/skills/` klasörüne önceden eklenmiştir. Yeni oturum açılmasına rağmen keşif çalışmıyorsa yukarıdaki başlangıç mesajını kullan. Dosya kurulumu, istemcinin gerçek keşif ve model davranışının doğrulandığı anlamına gelmez.

## Denetim ve Sorun Giderme

PowerShell'de üst klasörden `./Setup.cmd --check --json` salt okunur kontrol yapar. `./Setup.cmd --json` teknik kurulumu tekrar çalıştırır. Kurulum bir çakışma bildirirse ilgili dosyayı korur; zorla üzerine yazma seçeneği yoktur. Eksik beceriler kaynaktan tamamlanabilir.

Bağlantısı olmayan veritabanı, ücretli akademik arşiv, Zotero hesabı veya ses aracı hazır kabul edilmez. Ajan erişemediği metni veya yapmadığı kaynak doğrulamasını açıkça belirtir. Normal not ve öğrenme motoru yereldir; AI sohbeti ve çevrimiçi kaynak araması seçtiğin hizmetleri kullanır.

Yerel doğrulama sonuçları `DOGRULAMA.md` içindedir. Gerçek Windows ve istemci kabulü henüz yapılmadı. `Windows Kabul Testi.md` ilk deneme adımlarını içerir.
