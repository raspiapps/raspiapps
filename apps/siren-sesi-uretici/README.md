# siren-sesi-uretici
 Raspberry Pi OS için erişilebilir, farklı ton ve dalga formlarında siren sesi üreten GTK3 uygulaması.

# Siren Sesi Üretici

Raspberry Pi OS (ARM64) başta olmak üzere Debian tabanlı sistemler için geliştirilmiş; farklı frekans, dalga formu ve döngü hızlarında uyarı sirenleri sentezleyen, anlık ses önizlemesi sunan ve yüksek kaliteli `.wav` formatında dışa aktaran ekran okuyucu (Orca) uyumlu GTK3 uygulamasıdır.

## Öne Çıkan Özellikler

* **Hazır Siren Profilleri:** Sivil Savunma / Afet Sireni, Polis / Acil Durum, Ambulans / İtfaiye, Kesik Kesik Darbeli Uyarı Tonu ve Sabit Frekans Test Tonu profilleri.
* **Dalga Formu Seçenekleri:** Sinüs, Kare ve Testere Dişi (mekanik motor sireni karakteri) dalga üretimi.
* **Hassas Parametre Kontrolü:** Alt frekans (Hz), üst frekans (Hz), döngü hızı (Hz), kayıt süresi (saniye) ve %5-%100 arası ses yüksekliği (genlik) ayarı.
* **Anlık Önizleme ve WAV Dışa Aktarma:** Sentezlenen tonu doğrudan dinleme ve 44.1 kHz 16-bit PCM `.wav` dosyası olarak kaydetme.
* **Tam Erişilebilirlik:** GTK3 ve ATK etiketleriyle Orca ekran okuyucu uyumlu arayüz.

## Kurulum

Uygulamayı `.deb` paketi üzerinden bağımlılıklarıyla birlikte kurmak için terminalde aşağıdaki komutları çalıştırın:

    wget https://github.com/raspiapps/siren-sesi-uretici/releases/download/v1.0.0/sirenuretici_1.0.0_all.deb
    sudo apt update
    sudo apt install -y ./sirenuretici_1.0.0_all.deb
    rm -f sirenuretici_1.0.0_all.deb

Kurulum sonrasında uygulamayı **Ses ve Video -> Siren Sesi Üretici** menüsünden veya terminalde `sirenuretici` komutunu yazarak başlatabilirsiniz.

## Kaldırma

Uygulamayı sistemden tamamen kaldırmak için:

    sudo apt remove -y sirenuretici
    sudo apt autoremove -y

## Lisans

Bu proje GNU General Public License v3.0 (GPLv3) kapsamında lisanslanmıştır.