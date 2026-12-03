# siren-sesi-pro
 Raspberry Pi OS için sınırsız profilli, çift katman harmonik sentezleyicili ve canlı klavye besteleme özellikli erişilebilir siren üretici.

# Siren Sesi Pro

**Siren Sesi Pro**, Raspberry Pi OS (ARM64) işletim sistemi için geliştirilmiş, **Orca ekran okuyucu** ile tam uyumlu, sınırsız profil yönetimine ve canlı klavye besteleme motoruna sahip açık kaynaklı profesyonel siren üreticisidir.

* **Resmî Mağaza Web Sitesi:** https://raspiapps.volkan-ozdemir.com.tr
* **GitHub Deposu:** https://github.com/raspiapps/siren-sesi-pro
* **Doğrudan Paket İndirme (v1.0.0):** https://github.com/raspiapps/siren-sesi-pro/releases/download/v1.0.0/sirenpro_1.0.0_all.deb

---

## Temel Özellikler

* **Tam Erişilebilirlik (Orca Uyumlu):** GTK3 ve ATK erişilebilirlik standartlarına uygun arayüz bileşenleri sayesinde klavye ile eksiksiz kontrol ve ekran okuyucu desteği sunar.
* **Sınırsız Profil Yönetimi:** AFAD / Sivil Savunma, Federal Signal 2001, Polis (Yelp / Piercer), Ambulans (Hi-Lo), İtfaiye Havalı Korna, Radyasyon Alarmı ve Gemi Düdüğü gibi 10 hazır profesyonel profilin yanı sıra sınırsız sayıda özel profil oluşturup kaydedebilir, JSON formatında içe ve dışa aktarabilirsiniz.
* **Çift Katman Harmonik Sentez Motoru:** 6 farklı modülasyon karakteri, 4 dalga formu (Sinüs, Testere Dişi, Kare, Üçgen), ikinci katman frekans çarpanı ve darbe doluluk oranı ile sınırsız ses karakteri üretir.
* **Klavye ile Canlı Beste ve Üretim:** Klavyedeki harf ve rakam tuşlarını (`Z-M` alt oktav, `Q-P` üst oktav) kullanarak gerçek zamanlı siren tonları çalabilir, bestelerinizi kaydedip doğrudan `.wav` dosyasına dönüştürebilirsiniz.
* **Yüksek Kaliteli WAV Çıktısı:** Üretilen tüm sirenleri ve klavye bestelerini `44.1 kHz` 16-bit PCM WAV formatında dışa aktarır.

---

## Sistem Gereksinimleri

* Raspberry Pi OS (64-bit / ARM64) veya Debian tabanlı sistemler
* `python3`
* `python3-gi`
* `python3-numpy`
* `python3-scipy`
* `pulseaudio-utils`
* `gir1.2-gtk-3.0`

---

## Kurulum

### Yöntem 1: GitHub Releases Bağlantısı ile Terminalden Kurulum

    wget https://github.com/raspiapps/siren-sesi-pro/releases/download/v1.0.0/sirenpro_1.0.0_all.deb
    sudo apt update
    sudo apt install ./sirenpro_1.0.0_all.deb -y

### Yöntem 2: RaspiApps Uygulama Mağazası Üzerinden Kurulum

**RaspiApps** mağazasını açarak uygulama listesinden **siren-sesi-pro** seçeneğini bulup **Uygulamayı Kur** düğmesi ile tek tıkla kurabilirsiniz.

Kurulum tamamlandıktan sonra uygulama menüsündeki **Ses ve Video** kategorisinden veya terminal üzerinden `sirenpro` komutuyla uygulamayı başlatabilirsiniz.

---

## Kaldırma

    sudo apt remove --purge sirenpro -y
    sudo apt autoremove -y
    rm -rf ~/.config/sirenpro

---

## Lisans

Bu proje **GNU Genel Kamu Lisansı v3.0 (GNU GPLv3)** kapsamında lisanslanmıştır.

**Geliştirici:** Volkan Özdemir Yazılım Hizmetleri — https://www.volkan-ozdemir.com.tr