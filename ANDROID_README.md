# Papa Sangre II — Android Portu (Türkçe Destekli & Gelişmiş Mobil Kontroller)

*Papa Sangre II* oyununun **Türkçe dil destekli**, **3 boyutlu binaural ses (OpenAL Soft + orijinal IRCAM 1050 HRTF)**, **sesli Türkçe oyun içi yönlendirmeler** ve **gelişmiş mobil dokunmatik / TalkBack kontrollerine** sahip Android APK uyarlamasıdır.

> **Önemli:** Oyun tamamen sesle oynanır. En iyi deneyim için **kulaklık takın** ve Android ayarlarından **Mono Ses** seçeneğinin kapalı olduğundan emin olun.

## Gelişmiş Mobil Kontroller (`v1.1.0-tr`)

- **Canlı Durum ve Pusula Çubuğu (Üstte):**
  - Hangi kontrollerin açık olduğunu (`Açık: Dönme, Yürüme`), pusula yönünü (`180° Güney`) ve anlatımın beklenip beklenmediğini canlı gösterir.
  - Dokunduğunda mevcut bölüm hedefini, açık kontrolleri, yönünü ve Atla durumunu **Türkçe sesli** okur.
- **Otomatik Türkçe Kilit Açılma Bildirimleri:**
  - Hikâye akışında **Dönme**, **Yürüme**, **Eller** veya **Zıplama** açıldığında uygulama sesli olarak haber verir; kilitli düğmeler soluk, aktif düğmeler parlak görünür.
- **Yürüme (Alt Satır):**
  - **İLERİ YÜRÜ (Orta — Kolay Mod):** Basılı tutarsan karakterin tökezlemeden dengeli tempoda otomatik yürür (Sol → Sağ → Sol → Sağ). Tek dokunuşta (ve TalkBack çift dokunuşta) sıradaki ayağıyla 1 temiz adım atar.
  - **SOL AYAK / SAĞ AYAK (Sol ve Sağ):** Orijinal ritimle sırayla dokunarak yavaş sızma veya hızlı koşma hızını kendin ayarlarsın. Sıradaki hazır ayak parlak çerçeveyle vurgulanır.
- **Dönme (Orta Bant):**
  - **Kaydırma + Pusula Şeridi:** Parmağını sola veya sağa kaydırarak pürüzsüzce dön; her **30°** dönüşte hafif titreşim tıkı hissedersin. Sürüklemeden dokunursan yön/ipucu okunur.
  - **◄ SOLA / SAĞA ► Düğmeleri:** Basılı tutarsan sürekli döner; kısa dokunuşta (ve TalkBack çift dokunuşta) net **25°–30°** adım döner.
  - **Jiroskop Modu (Ayarlar → Dönüş modu):** Yerçekimi eksenine hizalanmış gerçek 360° dönüş; telefonu dik, eğik veya düz tutarken aynı doğrulukla çalışır.
- **Eller, Alkış ve Zıplama:**
  - **SOL EL / SAĞ EL:** Kapı açma, tüfek, su tabancası, yangın söndürücü, hançer, cam atma, fotoğraf makinesi.
  - **ALKIŞ:** Tek dokunuşlu alkış (veya Sol El + Sağ El aynı anda).
  - **ZIPLA (Üst araç çubuğu):** Zıplama açıldığında parlar (veya Sol Ayak + Sağ Ayak aynı anda).
- **Özel Sensör ve Yardımcı Düğmeler (Üst Çubuk):**
  - **Duraklat**, **Atla** (çınlama duyulunca parlar), **Salla** (telefonu fiziksel sallama + düğme), **Duruş** (Düz / Dikey / Yatay), **Kulaklık** (gerçek kulaklık çıkarma + sanal düğme).
- **Oyun İçi Rehber:** Ana Menü ve Duraklat menüsündeki **Nasıl Oynanır (Rehber)** ekranından tüm kurallara ve Bölüm 1 ipuçlarına her an ulaşabilirsin.

## Bölüm 1 ("Öldün") Hızlı Geçiş Rehberi

1. **Anlatımı dinle:** Başlangıçta tüm kontroller kilitlidir (düğmeler soluktur). Çınlama sesi gelince istersen **Atla** düğmesine basabilirsin.
2. **Dönme açıldığında (360° dön):** "Dönme açıldı" uyarısını duyduğunda orta şeridi kaydırarak veya **SAĞA ► / ◄ SOLA** ile yavaşça tam bir tur (360°) dön; gramofon ve çeşme seslerini geçip tekrar anlatıcının sesine dön.
3. **İlk anıya dön ve yürü:** Çınlayan anı sesini tam önüne al (iki kulakta eşit duyulsun). "Yürüme açıldı" uyarısı gelince **İLERİ YÜRÜ** düğmesini basılı tutarak (veya Sol-Sağ Ayak sırayla) sese doğru yürü.
4. **5 anıyı topla ve Alkışla:** Her anıdan sonra yeni çınlayan sese dönüp yürü. 4. anıdan sonra korkutucu sesler etrafını sardığında **Eller** açılır — **ALKIŞ** düğmesine bas!
5. **Kapıyı aç:** 5. anıdan sonra kapı sesine yürüyüp **SOL EL** veya **SAĞ EL** düğmesine basarak 1. bölümü tamamla.

## APK Derleme

```bash
python3 tools/build_android.py
```
