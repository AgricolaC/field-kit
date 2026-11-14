# Türkçe Akademik Paket — Doğrulama

Tarih: 2026-11-09. Bu rapor yerel dosya/kurulum kanıtını gerçek istemci/model kabulünden ayırır.

## Geçen Kontroller

| Kontrol | Sonuç |
| --- | --- |
| Akademik dağıtım sözleşmesi | 20 test geçti |
| Mevcut Türkçe vault template | 16 test geçti |
| Mevcut kullanıcı profili / gözlem sözleşmesi | 10 test geçti |
| Core suite | 206 test geçti |
| Manifest, agent-rule, provenance kapıları | Çıkış kodu 0 |
| On altı beceri (dokuzu yeni) | skill-creator yapısal doğrulayıcısı geçti |
| Paket içi beceri bağlantıları | Var olan dosyalara çözülüyor |
| Motor projeksiyonu | 57 dosya, 54 Python modülü; sıfır drift |

Toplam 252 hedefli otomatik test geçti. Bunlar gerçek model davranış testi değildir.

## Uçtan Uca Yerel Deneme

Yeni boş paketten temiz venv ve PyYAML kurulumu yapıldı. Test kullanıcısıyla temel onboarding ve günlük oluşturuldu. Tercih notu düzenlendi ve makine geçmişi fixture'ı eklendi. Eksik akademik beceri ortak kurulumdan onarıldı. İkinci kurulum mevcut notları ve geçmişi korudu. Paket Türkçe karakter, boşluk ve `&` içeren başka bir klasöre taşındı; venv yeniden oluşturulurken kullanıcı dosyaları ve geçmişin baytları korundu. `--check --json` öncesi/sonrası dosya hash'leri değişmedi.

Yerel yürütme ortamı macOS ve Python 3.14.7'dir. Python 3.10 asgari sınırı 56 Python dosyasında sözdizimiyle denetlendi; gerçek Python 3.10 ve Windows çalışma zamanı kabulü yapılmadı.

## Dağıtım Sınırı

Paket açık kaynak seçim manifestosundan üretilir. Kişisel vault'tan dosya kopyalanmaz. Yeni ZIP'te kullanıcı profili, makine kurulum makbuzu, test geçmişi, SQLite, venv, cache, Git geçmişi veya sembolik bağlantı bulunmaz. Lisans ve upstream telif bildirimleri korunur.

Arşiv oluşturucu manifesto dışındaki tek dosyada veya hash uyuşmazlığında durur. Kaynak bozulması, geçersiz yol, sembolik bağlantı, beceri çakışması ve dolu çıktı testleri vardır. Windows junction denetiminin gerçek Windows davranışı henüz sınanmadı.

## Bekleyen Kabul

- Gerçek Windows CMD/Explorer başlatıcısı ve PowerShell kullanımı.
- Obsidian içinde açılış, bağlantılar ve şablon seçimi.
- Antigravity, Codex ve T3/Codex'te ayrı yeni oturumlarda beceri keşfi.
- `Field-Kit/evals/scenarios.md` içindeki model davranış senaryoları.

Gerekli adımlar kökteki Windows Kabul Testi.md dosyasındadır. Bir istemcinin başarılı olması diğerini doğrulamaz.

## Önceki Genel Suite Durumu

Önceki vault tesliminde genel `bin/check-vault` 514 testte 8 başarısızlık ve 16 hata vermişti; eksik `pygments` / `fastembed` ve ilişkili arama/indeksleme sorunları bunların arasındaydı. Bu turda genel vault suite'i yeniden çalıştırılmadı; değişen dağıtım/şablon kapsamı ve core suite doğrulandı. Genel suite'in yeşil olduğu iddia edilmiyor.

Kaynak anlık görüntüsünde `.git` yoktur; commit veya yayın oluşturulmadı. Gerçek kişisel vault motoru ve genel kullanıcı ayarları güncellenmedi.
