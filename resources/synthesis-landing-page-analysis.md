# Bumex Garage Web Sitesi Stratejisi — Kapsamlı Analiz ve Sentez Raporu

Bu rapor, `/flow` keşif aşaması ve `design` ilkeleri doğrultusunda taranan iki referans web sitesinin (`mobilotoyikamaankara.com` ve `car-wash-wcopilot.webflow.io`) güçlü ve zayıf yönlerini inceleyerek Bumex Garage için hedeflenen modern landing page mimarisini belirler.

---

## 1. Taranan Kaynakların Karşılaştırmalı Özeti

| Kriter | 1. Mobil Oto Yıkama Ankara | 2. Car Wash Webflow Template | Bumex Garage Hedef Sentezi |
|---|---|---|---|
| **Pazar & Hedef Kitle** | Ankara geneli, pratik kapıda yıkama arayan araç sahipleri | Global / ABD, lüks araç detailing ve stüdyo müşterisi | Ankara'da premium detailing, yıkama ve lastik oteli arayan bilinçli araç sahipleri |
| **Görsel Kimlik & Tema** | Siyah & Altın (Gold) zemin, standart yerel esnaf tasarımı | Koyu Karbon (#000000 / #161616) & Agresif Kırmızı (#E52E2E), brutalist tipografi | Koyu Karbon (#0A0A0A) & Neon Kırmızı / Bakır Vurgular; Bumex operasyon paneliyle eşleşen karanlık lüks tema |
| **Dönüşüm Hunisi** | Doğrudan WhatsApp (`wa.me`) ve Hızlı Telefon Araması (Yüksek dönüşüm) | 7 alanlı uzun form ve e-ticaret sepeti (TR pazarında sürtünmeli) | Hibrit Huni: Tek tıkla WhatsApp mikro-seçicisi (Araç türü + Hizmet) + İsteyene hızlı online randevu |
| **Hizmet Mimarisi** | SUV (1.200₺), Sedan (1.100₺), Ticari (1.500₺), VIP (6.500₺) | PPF Mask, Paint Correction, Ceramic Coating, Splash & Dash ($59) | Şeffaf Ankara taban fiyatları + Katma değerli PPF, Seramik, Boya Düzeltme ve Lastik Oteli |
| **Teknoloji & Güven Unsurları** | 45 dk teslim, buharlı yıkama, sigortalı ekip | 12+ yıl deneyim, high-end ekipman, usta/personel gridi | AI plaka tanıma, dijital servis fişi, WhatsApp bildirim sistemi, uzman usta kadrosu |
| **Etkileşimli Bileşenler** | Önce/Sonra (Before/After) kaydırıcı | Video arka plan, hover çizgi animasyonları, review slider | Interaktif Before/After slider, akıllı WhatsApp randevu kurucusu, canlı durum sorgulama |

---

## 2. `design` & `web` Plugin İlkeleri Doğrultusunda Tasarım Kuralları

`plugins/design/skills/design/SKILL.md` ve `craft-floor.md` yönergeleri gereği uygulanacak tasarım kuralları:

1. **Surface Mode — Persuade:**
   - Yüksek görsel zanaat, duygusal rezonans ve ölçülü sadelik.
   - Gereksiz süslemeler yerine doğrudan araçların parlaklığına ve işçiliğin kalitesine odaklanan sinematik fotoğrafçılık.
2. **Tipografi Kalibrasyonu (`rule:skill-typo-scale-calibrated`):**
   - H1 Display boyutu abartılmayacak (median 49px bandında, responsive `clamp(32px, 5vw, 52px)`).
   - Display/Body oranı 4.0 sınırında tutulacak (`rule:skill-typo-ratio-calibrated`).
   - Display ağırlığı aşırı kalınlıktan (900 Black) kaçınarak 500-700 aralığında dengelenecek (`rule:skill-typo-weight-calibrated`).
   - Font: UI ve metinlerde `Inter`, başlıklarda güçlü posture sunan modern font.
3. **Klişe Yasakları (Banned Clichés):**
   - Her başlığın üzerine yapay küçük hap/badge/eyebrow kickers konulmayacak (`rule:skill-ban-eyebrow-on-every-section`).
   - Basit 3 kolonlu birbirinin aynısı "ikon + başlık + metin" kart ızgaralarından kaçınılacak (`rule:skill-ban-identical-card-grids`).
   - Asla kart içine kart yuvalanmayacak (`rule:skill-layout-cards-lazy`).
   - Başlıklarda yapay degrade (gradient text) kullanılmayacak (`rule:skill-ban-gradient-text`).
   - Her yere rastgele bulanık cam (glassmorphism) serpiştirilmeyecek (`rule:skill-ban-glassmorphism-default`).
   - Kartların soluna renkli dikey şerit bordür konulmayacak (`rule:skill-ban-side-stripe-borders`).
4. **Zorunlu Doğrulama:**
   - Kontrast Oranı $\ge 4.5:1$ (büyük metinler $\ge 3:1$) (`rule:skill-color-verify-contrast`).
   - Tüm buton ve linklerde Hover, Focus-visible ve Active durumları eksiksiz uygulanacak (`rule:skill-floor-shipping`).

---

## 3. Bumex Garage Web Sitesi Sayfa İskeleti (Section Blueprint)

1. **Topbar & Header:**
   - Garaj lokasyonu (Ankara), çalışma saatleri, hızlı arama linki.
   - Logo, Hizmetler, Fiyatlar, Neden Bumex, Galeri, İletişim.
   - Sağ Aksiyon: `[WhatsApp ile Randevu Al]` + `[Müşteri / Personel Girişi]`.
2. **Hero Section (İlk İzlenim):**
   - Vurucu Başlık: "Aracınız İçin Kusursuz Parlaklık ve İleri Düzey Koruma"
   - Alt Başlık: Detailing, seramik kaplama, PPF ve profesyonel araç bakımında Ankara'nın yeni nesil garaj standardı.
   - Aksiyonlar: Hızlı WhatsApp Randevu Butonu + Fiyatları İncele Butonu.
   - Güven Sayacı: 1000+ Tamamlanan Araç, 4.9★ Müşteri Memnuniyeti, Uzman Usta Kadrosu.
3. **Öne Çıkan Detailing Hizmetleri (Services Grid):**
   - Seramik Kaplama (Ceramic Coating)
   - PPF Boya Koruma Filmi (Paint Protection Film)
   - Boya Düzeltme & Pasta Cila (Paint Correction)
   - Detaylı İç Hijyen & Koltuk Yıkama
   - Lastik Oteli & Sezonluk Değişim (Bumex'e özgü katma değer)
4. **Etkileşimli Öncesi / Sonrası (Before / After Showcase):**
   - Harezli/matlaşmış boya ile ayna parlaklığındaki finişi karşılaştıran kaydırıcı.
5. **Şeffaf Fiyatlandırma & Paket Matrisi (Pricing Matrix):**
   - Standart Yıkama (Sedan / SUV / Ticari)
   - Detaylı Kuaför & İç Hijyen
   - Boya Koruma & Detailing Paketleri
   - Özellik bazlı karşılaştırma onay kutucukları.
6. **Bumex Farkı & Teknoloji (The Garage OS Advantage):**
   - Yapay Zeka ile Plaka ve Araç Tespiti
   - WhatsApp Üzerinden Otomatik Dijital Servis Fişi
   - Canlı Peron Kuyruk Takibi
   - pH Nötr ve Boya Güvenli Kimyasallar
7. **Usta Kadromuz (Craft & Artisanship):**
   - Aracı yıkayan ve detailing uygulayan sertifikalı ustaların tanıtımı.
8. **Müşteri Değerlendirmeleri (Google Maps Entegrasyonu):**
   - Gerçek araç sahiplerinin puanları ve yorumları.
9. **Hızlı WhatsApp Randevu Formu (Interactive Quick Booker):**
   - Müşteri aracını seçer (Sedan / SUV / Coupe), hizmetini seçer, tarihini belirler.
   - "WhatsApp ile Gönder" butonuna bastığında otomatik formatlanmış mesaj ile sohbet açılır.
10. **Footer & Yasal Bilgiler:**
    - Adres, telefon, e-posta, çalışma saatleri, Google Haritalar konumu.
    - KVKK Aydınlatma Metni, Çerez Politikası, Garaj Kuralları.
