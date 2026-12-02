# RaspiApps Uygulama Mağazası

**RaspiApps**, Raspberry Pi OS (ARM64) işletim sistemi için geliştirilmiş, **Orca ekran okuyucu** ile tam uyumlu, açık kaynaklı ve erişilebilir masaüstü uygulama mağazasıdır.

* **Resmî Web Sitesi:** https://raspiapps.volkan-ozdemir.com.tr
* **GitHub Deposu:** https://github.com/raspiapps/raspiapps
* **Doğrudan Paket İndirme (v1.0.0):** https://github.com/raspiapps/raspiapps/releases/download/v1.0.0/raspiapps_1.0.0_all.deb

---

## Temel Özellikler

* **Tam Erişilebilirlik (Orca Uyumlu):** GTK3 ve ATK erişilebilirlik standartlarına uygun arayüz bileşenleri sayesinde klavye kısayolları ve ekran okuyucu ile eksiksiz kullanım sağlar.
* **Dinamik Katalog Senkronizasyonu:** Ekstra bir yapılandırma dosyasına ihtiyaç duymadan uygulama listesini doğrudan `github.com/raspiapps/raspiapps` deposundaki `apps/` dizininden çeker; açılışta, **Şimdi Yenile** düğmesine basıldığında ve her 10 dakikada bir kataloğu otomatik yeniler.
* **Otomatik Güncelleme Algılama:** Kurulu uygulamaların kurulum betiklerini uzak depo ile karşılaştırarak yeni sürüm yayınlandığında **Güncelleme Mevcut** uyarısı verir ve tek tıkla güncelleme imkânı sunar.
* **Hızlı Uygulama Arama:** `Ctrl + F` kısayolu ile doğrudan odaklanabilen arama kutusu sayesinde uygulamaları ada veya açıklamaya göre anlık filtreler.
* **Tek Tıkla Kurulum ve Kaldırma:** Seçilen uygulamanın bağımlılıklarıyla birlikte sistem üzerinde kurulumunu, güncellenmesini ve kaldırılmasını gerçekleştirir.
* **Canlı İşlem Günlüğü:** Kurulum, güncelleme ve kaldırma süreçlerindeki tüm terminal çıktılarını erişilebilir işlem günlüğü alanında anlık olarak gösterir.

---

## Sistem Gereksinimleri

* Raspberry Pi OS (64-bit / ARM64) veya Debian tabanlı sistemler
* `python3`
* `python3-gi`
* `gir1.2-gtk-3.0`
* `wget`

---

## Kurulum

RaspiApps uygulama mağazasını aşağıdaki yöntemlerden biriyle sisteminize kurabilirsiniz:

### Yöntem 1: GitHub Releases Bağlantısı ile Terminalden Kurulum

Terminali açın ve doğrudan GitHub Releases bağlantısını kullanarak paketi indirip bağımlılıklarıyla birlikte kurun:

    wget https://github.com/raspiapps/raspiapps/releases/download/v1.0.0/raspiapps_1.0.0_all.deb
    sudo apt update
    sudo apt install ./raspiapps_1.0.0_all.deb -y

### Yöntem 2: Web Sitesi veya Releases Üzerinden İndirip Downloads Klasöründen Kurulum

1. https://raspiapps.volkan-ozdemir.com.tr adresindeki **İndirilenler** bölümünden veya https://github.com/raspiapps/raspiapps/releases/download/v1.0.0/raspiapps_1.0.0_all.deb bağlantısından `raspiapps_1.0.0_all.deb` dosyasını bilgisayarınıza indirin.
2. Terminali açın ve dosyanın indirildiği `Downloads` (İndirilenler) dizinine geçerek kurulumu başlatın:

    cd ~/Downloads
    sudo apt update
    sudo apt install ./raspiapps_1.0.0_all.deb -y

*(Sistem diliniz Türkçe ise ve klasör adı `İndirilenler` olarak görünüyorsa `cd ~/İndirilenler` komutunu kullanabilirsiniz.)*

### Yöntem 3: Kaynak Koddan Çalıştırma

    sudo apt update
    sudo apt install -y git python3 python3-gi gir1.2-gtk-3.0 wget
    git clone https://github.com/raspiapps/raspiapps.git
    cd raspiapps
    python3 raspiapps.py

Kurulum tamamlandıktan sonra uygulama menüsündeki **Sistem** kategorisinden veya terminal üzerinden `raspiapps` komutuyla mağazayı başlatabilirsiniz.

---

## Kaldırma

RaspiApps uygulama mağazasını tüm yapılandırma dosyalarıyla birlikte sisteminizden tamamen kaldırmak için terminalde aşağıdaki adımları uygulayın:

1. Uygulama paketini sistemden kaldırın:

    sudo apt remove --purge raspiapps -y

2. Kullanılmayan bağımlılıkları temizleyin:

    sudo apt autoremove -y

3. Kullanıcı dizininde oluşturulan yerel mağaza durum kayıtlarını silin:

    rm -rf ~/.local/share/raspiapps

---

## Lisans

Bu proje **GNU Genel Kamu Lisansı v3.0 (GNU GPLv3)** kapsamında lisanslanmıştır. Ayrıntılar için `LICENSE` dosyasına bakabilirsiniz.

**Geliştirici:** Volkan Özdemir Yazılım Hizmetleri — https://www.volkan-ozdemir.com.tr