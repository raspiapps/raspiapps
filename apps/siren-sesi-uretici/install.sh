#!/bin/bash
set -e

echo "Siren Sesi Üretici indiriliyor ve kuruluyor..."
TEMP_DEB="/tmp/sirenuretici_1.0.0_all.deb"

wget -q --show-progress -O "$TEMP_DEB" "https://github.com/raspiapps/siren-sesi-uretici/releases/download/v1.0.0/sirenuretici_1.0.0_all.deb"
sudo apt-get update
sudo apt-get install -y python3-gi python3-numpy python3-scipy pulseaudio-utils gir1.2-gtk-3.0 "$TEMP_DEB"
rm -f "$TEMP_DEB"

echo "Siren Sesi Üretici kurulumu tamamlandı."
