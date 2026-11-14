---
name: vault-setup
description: Yeni kullanıcının Türkçe kasa kurulumunu ve yarım kalan kişiselleştirme görüşmesini yürüt.
---

# Kurulum Görüşmesi

Windows: `Setup.cmd --json` beklemeden teknik kurulum yapar. Sonra `.understory/runtime/venv/Scripts/python.exe .understory/scripts/vault_setup.py status --json` kullan. Unix'te önce sistem Python'uyla `vault_setup.py install --json`, sonra `.understory/runtime/venv/bin/python` kullan.

Kurulum kontrolü başarı vermeden motoru hazır diye tanıtma. Teknik kurulum ve görüşme farklıdır. Soruları küçük gruplar halinde Türkçe sor; kullanıcı henüz bilmiyorsa atlamasına izin ver.

## Görüşme

1. Nasıl hitap edilsin? Şu an neyi öğrenmek veya gerçekleştirmek istiyor? Tarihli bir hedef mi, son tarihsiz bir merak alanı mı?
2. Ajandan nasıl yardım istiyor? Geri bildirim üslubu ve çalışma sırasında ipucu tercihleri neler? Kendi koyduğu sınırlar veya kurallar var mı?
3. İzlemek istediği alışkanlık var mı? Hiç seçmeyebilir. Her birine benzersiz teknik kimlik ve Türkçe etiket ver. İsteğe bağlı emek puanlaması istiyor mu? Haftalık hangi gün; üç aylık gözden geçirme istiyor mu?
4. Haftanın günleri için gerçekçi kapasite ve sabit yükümlülükler neler? Bilinmeyen süreyi varsayma. Seçerse `schedule` ile Yaşam Atlasına yaz; başlangıçtaki sıfır kapasite, zaman ayrılmadığını gösterir.

Kullanıcının yanıtlarını tek kalıcı kaynaklarına yaz. Komut arayüzü [answers.md](answers.md) içindedir. Yanıtları stdin üzerinden JSON vererek `vault_setup.py onboard --answers - --json` çalıştır. Bir dosya kullanman gerekiyorsa `.understory/` altında geçici taslak tut ve uygulama başarıyla tamamlandıktan sonra kaldır; kalıcı tercihleri ikinci bir yerde tutma.

İsim ve ilk hedef oluştuğunda bugünkü günlük de oluşturulur. Diğer sorular daha sonra tamamlanabilir. Mevcut tercihle çakışma varsa kullanıcı notunu koru; `--force` veya baştan kurma yolunu icat etme. Değişikliği ilgili notta anlaşılır bir fark olarak uygula.

Görüşme sonunda profil, hedef ve günlük bağlantılarını göster. Kullanıcıyı ilk küçük öğrenme veya planlama adımına geçir. Test verisi, örnek kart veya sahte alışkanlık başarısı üretme.
