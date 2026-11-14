# Akademik field-kit — Türkçe seçki

Bu klasör, ortak paketteki Obsidian kasasına eklenen dokuz becerinin dağıtım kaynağıdır. `skills/` içindeki dosyalar geliştirme/depolama içindir; ajanlar çalışma kasasının `.agents/skills/` kopyasını kullanır. Kullanıcı notları yalnızca kasada tutulur.

## Kullanım

Ortak paketin üst `Setup.cmd` dosyası önce dosya çakışmalarını denetleyip eksik becerileri tamamlar, ardından kasa ortamını kurar. Dosya kurulumuna ilişkin `.understory/field-kit.json` kurulum kaydını yazar. `--check --json` salt okunur denetim yapar. Kurulum kodu Python standart kitaplığını kullanır; bu ek beceriler için yeni Python bağımlılığı yoktur.

Başka bir uyumlu Türkçe başlangıç kasasına eklemek için önce o kasanın teknik kurulumunu tamamla. Sonra Windows'ta `py -3 -B install.py --vault "KASANIN TAM YOLU" --json` çalıştır. Değişmiş beceriler çakışma olarak korunur; kullanıcı tercih notları yeniden yazılmaz. Genel makine kurulumuna veya yükseltme sistemine dönüşmez.

Kaynak dosyalarını değiştirmek dağıtım kimliğini bozar. Beceri geliştirmek istersen kaynak geliştirme deposundan yeni paket üret; mevcut kullanıcının değişmiş dosyalarının üzerine yazma.

## Köken ve Sınırlar

`catalog.json` seçilen becerileri ve kullanıcı ihtiyacını; `sources.json` kaynak dosyalarının kimliklerini; `KAYNAKLAR.md` uyarlama kararlarını açıklar. Bu sürüm, field-kit'in tüm eklentilerini, hook korumalarını, bilimsel betiklerini veya genel kurulumunu içermez. Kaynaklarda anılan her bilimsel API bu pakette kullanılabilir değildir.

Gerçek istemci keşfi ve model davranışı ilk Windows denemesinde kontrol edilecektir. `.agents/skills/` dosyalarının bulunması yalnızca dosya düzeyindeki teslimi kanıtlar.
