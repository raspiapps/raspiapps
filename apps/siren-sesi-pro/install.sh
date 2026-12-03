#!/bin/bash
set -e

echo "Siren Sesi Pro bağımlılıkları ve paket kurulumu başlatılıyor..."
sudo apt-get update
sudo apt-get install -y wget python3 python3-gi python3-numpy python3-scipy pulseaudio-utils gir1.2-gtk-3.0

TMP_DEB="/tmp/sirenpro_1.0.0_all.deb"
wget -q --show-progress "https://github.com/raspiapps/siren-sesi-pro/releases/download/v1.0.0/sirenpro_1.0.0_all.deb" -O "$TMP_DEB"
sudo apt-get install -y "$TMP_DEB"
rm -f "$TMP_DEB"

echo "Siren Sesi Pro kurulumu tamamlandı."
