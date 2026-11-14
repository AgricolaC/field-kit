# Kaynak ve Uyarlama Kaydı

Bu dağıtım, field-kit kaynak becerilerinin Türkçe ve beşeri bilimler odaklı uyarlamalarını içerir. Kaynak yolları ve üretim anındaki SHA-256 kimlikleri `sources.json` içindedir. Gövde metinleri çeviriyle sınırlı değildir; kapsam bilinçli olarak değiştirildi.

- `core:flow` ve `meta:onboard`: ilk oturumun yönlendirilmesi ve araç varlığının dürüst denetimi.
- `core:writing-plans` ve `research:scientific-writing`: somut çıktılarla çalışma planı ve dayanaklı taslak. IMRaD/klinik kontrol listeleri bu seçkiye taşınmadı.
- `research:paper-lookup`, `literature-review`, `citation-management`: arama kapsamı, kaynak izi, tekrar kayıtların ayıklanması, künye ve iddia doğrulamasının ayrımı. DOI'siz eserler, baskı/çeviri ve arşiv yerleri eklendi. Kaynak becerideki Bash/API betikleri paketlenmedi; burada erişilebilir host araçları kullanılır.
- `research:scientific-critical-thinking` ve `peer-review`: iddia/dayanak/çıkarım ve metin konumuyla değerlendirme. Tarihsel kaynak eleştirisi ve felsefi öncül/geçerlilik ayrımı eklendi; deneysel kanıt hiyerarşisi genellenmedi.
- `vault:learn` taşınabilir Türkçe akışı: anlama sonrası formülasyon, gerçek denemeler, tek motor ve makine geçmişi. Akademik İngilizce aynı akışa bağlandı.
- `craft:unslop`: anlamı koruyan ifade düzeltme. field-kit NOTICE dosyası bu becerinin pstack kökenini kaydeder.

Kaynak field-kit ve upstream bildirimleri `LICENSE` ve `NOTICE` dosyalarında korunmuştur. Kaynak deposundaki kişisel ayarlar, kimlik bilgileri, genel registry, özel notlar ve kullanıcı veritabanları dağıtıma alınmaz. Lisansın telif atfı yasal bildirim olarak korunur.

## İstemci Kaynakları

2026-11-09 tarihinde resmi Codex Agent Skills ve Antigravity Agent Skills belgeleri incelendi. Her ikisi de çalışma alanı `.agents/skills/` yolunu listeliyor. Antigravity'nin diğer desteklediği `.agent/skills/` yoluna ikinci kopya çıkarılmıyor. T3'ün Codex oturumunda gerçek dosya keşfi kabul testinde kontrol edilecek.

- https://learn.chatgpt.com/docs/build-skills (eski Codex skills adresinin güncel yönlendirmesi)
- https://antigravity.google/docs/skills

## Doğrulama Düzeyi

Yapısal doğrulama ve paket testleri model davranış testi değildir. `evals/scenarios.md` sınama girdilerini içerir; sonuçları çalıştırılana kadar bekleyen kalır. Windows CMD ve GUI uygulamalarının gerçek kabulü ilk kullanıcı denemesinde yapılır.
