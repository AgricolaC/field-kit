# Buradan Başla

Bu kasa, kendi çalışma ve yaşam düzenini kurman için boş bir başlangıçtır. Başka bir kullanıcının notları, hedefleri veya geçmişi bulunmaz.

Bu kasa ortak akademik paket içindeyse üst klasördeki `BASLA.md` kılavuzunu ve üst `Setup.cmd` dosyasını kullan. `Field-Kit` ve `Obsidian-Vault-TR` birlikte kalsın. Aşağıdaki adımlar tek başına kasa dağıtımı için de geçerlidir.

## İlk Kurulum

1. ZIP dosyasını kendi seçtiğin bir klasöre çıkar.
2. Windows üzerinde `Setup.cmd` dosyasını çalıştır. Python eksikse kurulum bağlantısını gösterir; bağımlılıkların ilk yüklenmesi internet gerektirir.
3. Obsidian'da **Klasörü kasa olarak aç** seçeneğiyle aynı klasörü aç.
4. Codex, T3 veya Antigravity'de bu klasörü çalışma alanı olarak aç.
5. Ajana **“Bu kasayı benimle kur”** yaz.

Ajan adını, ilk hedefini, çalışma tercihlerini ve istersen alışkanlıklarını sorar. Bilmediğin bir soruyu atlayıp sonra dönebilirsin. Kurulumunu başkasının rutinleriyle doldurmaz.

## Günlük Kullanım

- **“Günaydın”**: günün koşullarını ve tek somut çıktısını belirle.
- **“Çalışmaya başlayalım”**: açık çalışma oturumuna devam et veya yeni bir oturum aç.
- **“Bunu öğrenmek istiyorum”**: önce anlamaya çalış, sonra kendi sözlerinle bir kavram notu oluştur.
- **“Günü kapatalım”**: yaptıklarını, öğrenilenleri ve yarının odağını kaydet.
- **“Haftayı değerlendirelim”** veya **“Üç ayı değerlendirelim”**: kendi hedeflerine göre gözden geçir.

İlk haritan [[00_Life_Atlas|Yaşam Atlası]]. Notların nasıl ilerlediği [[90_Meta/Vault Operating System|Kasa İşletim Sistemi]] içinde açıklanır.

## Komutlar

Windows terminalinde `Vault.cmd today`, `Vault.cmd weekly` veya `Vault.cmd quarterly` kullanabilirsin. PowerShell örneği: `.\Vault.cmd today`.

Teknik komutlar ve veri anahtarları motorla uyum için İngilizcedir. Ajan açıklamaları, soruları ve senin notlarını Türkçe yazar; ham JSON çıktısını açıklama yerine kullanmaz.

Kurulumu tekrar çalıştırmak notlarını silmez. Kasayı başka bir klasöre taşırsan yerel Python ortamı için `Setup.cmd` komutunu tekrar çalıştır. Bu işlem şablonu yeni sürüme yükseltmez.

Topluluk eklentileri gerekmez. Obsidian, Python ve seçtiğin ajan ayrı uygulamalardır; kendi kurulumları ve oturum açma işlemleri gerekir. Mobil kullanım ve WSL bu ilk sürümün doğrulanan kapsamı değildir.

Windows denemesi için [[90_Meta/Windows Kabul Testi|kabul adımlarını]] uygula.
