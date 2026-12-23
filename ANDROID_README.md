# Papa Sangre II — Android Portu (Türkçe Destekli)

*Papa Sangre II* oyununun **Türkçe dil destekli**, **3 boyutlu binaural ses (OpenAL Soft + orijinal IRCAM 1050 HRTF)** ve **erişilebilir mobil kontrollere** sahip Android APK uyarlamasıdır.

> **Önemli:** Oyun tamamen sesle oynanır. En iyi deneyim için **kulaklık takın** ve Android ayarlarından **Mono Ses** seçeneğinin kapalı olduğundan emin olun.

## Özellikler

- **Türkçe Dil Desteği (ve İngilizce geçişi):**
  - Tüm menüler (Ana Menü, Bölüm Seç, Ayarlar, Duraklat, Bölüm Sonu, Başarımlar, Hakkında)
  - 22 bölümün tamamının Türkçe adları, duraklatma hedefleri, bölüm sonu metinleri ve başarımları
  - Mobil kontrollere uyarlanmış Türkçe eğitim ipuçları ve Android `TextToSpeech` (tr-TR / en-US) desteği
  - Ayarlar ekranından istenildiği an Türkçe / İngilizce arasında geçiş yapılabilir
- **Mobil Kontroller ve TalkBack Erişilebilirliği:**
  - **Sol Ayak / Sağ Ayak** (alt köşeler): Sırayla dokunarak ileri yürüme
  - **Zıpla**: İki ayağa aynı anda basma **veya** tek dokunuşlu **Zıpla** düğmesi
  - **Sol El / Sağ El** (üst bölüm): Kapı açma, tüfek, su tabancası, yangın söndürücü, hançer, cam atma, fotoğraf makinesi
  - **Alkış**: İki ele aynı anda basma **veya** tek dokunuşlu **Alkış** düğmesi
  - **Dönüş Modları** (Ayarlar'dan seçilebilir):
    - *Kaydırma ve düğmeler*: Orta şeridi sola-sağa kaydırarak veya **◄ SOLA / SAĞA ►** düğmelerine basılı tutarak dönme
    - *Jiroskop*: Telefonu/vücudu çevirerek 360° dönme
    - *Jiroskop ve kaydırma*
    - *Yalnızca düğmeler* (TalkBack kullanıcıları için dokunuşla 30° dönüş destekli)
  - **Sensör ve Özel Eylemler:**
    - **Salla**: Telefonu sallayarak (ivmeölçer) veya üst çubuktaki **Salla** düğmesiyle
    - **Duruş**: Telefonu dik/yan tutma (**Duruş** düğmesi)
    - **Kulaklık Çıkar**: Gerçek kulaklık çıkarma algılaması + üst çubukta sanal **Kulaklık Çıkar** düğmesi (18b bölümü için)
    - **Atla / Duraklat**: Üst çubukta hızlı erişim
    - **Dokunmatik Titreşim**: Ayarlar'dan açılıp kapatılabilir
  - Harici Bluetooth klavye ve oyun kolu desteği de aktiftir.

## APK Derleme

```bash
python3 tools/build_android.py
```

Çıktı APK dosyası `dist/PapaSangreII-Android.apk` konumunda oluşturulur.  
Sadece modern 64-bit telefonlar için daha küçük bir APK oluşturmak isterseniz:

```bash
python3 tools/build_android.py --abis arm64-v8a
```
