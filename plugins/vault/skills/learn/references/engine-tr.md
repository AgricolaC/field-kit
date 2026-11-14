# Çalışma Motoru Arayüzü

Windows: `Vault.cmd study <komut> --json`. Teknik JSON alanlarını değiştirme; kullanıcıya Türkçe açıkla. Kasa kökü başlatıcı tarafından açıkça verilir.

- `sync`: Kavramları, kartları ve problem bloklarını eşitler. Kart kaynağı kalıcı kavramdır.
- `plan --minutes N`: Kaydetmeden planı hesaplar.
- `compose --mode auto --minutes N`: Oturumu kaydeder. `--mode exam --pursuit ID` sınav; `--mode request --anchor NOTE` belirli bir kavram isteğidir. İsteğe bağlı slotlar `concept`, `problem`, `pursuit:ID` biçimindedir.
- `session`: Açık oturumu ve hangi öğelerin değerlendirildiğini gösterir.
- `grade --session S --item ID --verdict '{"result":"correct","hints_used":0,"latency_s":40}' --rationale "Gerekçe"`: Bekleyen yargıyı kaydeder. Örnekteki süreyi gerçek veri yerine kullanma. JSON alıntılamasını kullandığın kabuğa göre ayarla; komutu argüman dizisiyle çağırmak daha sağlamdır.
- `commit --session S`: Bekleyen yargıları FSRS ve inceleme geçmişine uygular.
- `why --item ID`: Seçim gerekçesini gösterir.
- `ledger --date YYYY-MM-DD`: Günün kapasitesini kaynaklarıyla gösterir.
- `actuals --date YYYY-MM-DD`: Gerçekleşen tekrar sürelerini kaynaklarıyla gösterir.
- `radar`: Hedef kapsamı ve kapasite uyumunu gösterir. Tahminleri kesin başarı vaadi gibi anlatma.
- `weights`: Hedef ve merak ağırlıklarını gösterir. `--confirm` kullanıcının doğruladığı gözden geçirmeyi kaydeder.
- `readiness --pursuit ID`: Kapsam için tahmini hatırlamayı gösterir.

`grade` içindeki `result` değeri `correct`, `partial` veya `wrong` olur. Yardım sayısı ve gecikme gerçek gözlemdir. Motorun yanıtındaki `ok` alanını kontrol et. Başarısız işlem sonrasında commit yapmış gibi devam etme.

Not şemaları: günlükte `study-budget`, `study-output`, `capacity`, `actuals`; hedefte `covers`, `study-weight`, `target-date`, `milestones`; Yaşam Atlasında `day-kinds`, `weekday-kinds`, `commitments`. Tarihler ISO biçimindedir. Bu anahtarlar çevrilmez.
