# Türkçe akademik dağıtım kaynağı

Görüşmeye dayalı field-kit seçkisi ve mevcut Türkçe Obsidian şablonunu bir ZIP içinde üretir. Global marketplace veya kullanıcının kişisel kasası paketlenmez. Yeni beceriler yalnızca bu dağıtımda yer alır; field-kit'in global etkin kümesini değiştirmez.

## Üretim

Python 3.10+ ile kaynak deposunun dışında yeni, boş bir hedef kullan:

```text
python3 -B distributions/academic-tr/build.py --output /tmp/academic-release --zip /tmp/academic-release.zip
python3 -B -m unittest discover -s distributions/academic-tr/tests -v
```

`selection.json` izin listesidir. `skills/` Türkçe uyarlamaları, `notes/` kasa belgelerini, `assets/` ortak başlangıç belgelerini tutar. `build.py` mevcut `plugins/vault/scripts/template_builder.py` motor projeksiyonunu çağırır; ardından yeni dosyaları kasanın release manifestosuna kaydeder. `install.py` dosya bütünlüğü ve çakışma denetimi yapar; `setup_bundle.py` Windows başlatıcısının ortak girişidir.

Kurulum yalnızca seçilen kasayı değiştirir; tekrar kurulum eksik dosyaları tamamlar ve kullanıcı notlarını korur. Değişmiş bir beceri çakışma olarak durdurulur. Versiyon yükseltme/üç yönlü birleştirme bu arayüzün kapsamı değildir. Paket kimliği hash manifestosudur, imzalı yayın değildir.

Tasarıma ilişkin karar ve görüşme kanıtı: `docs/specs/2026-11-09-academic-bundle-design.md`. Testler dosya sözleşmesini kanıtlar. Gerçek model senaryoları `assets/evals/scenarios.md` içinde bekliyor; Windows kabulü ayrıca gerekir.
