#!/bin/bash
set -e

echo "Siren Sesi Üretici kaldırılıyor..."
sudo apt-get remove -y sirenuretici
sudo apt-get autoremove -y

echo "Siren Sesi Üretici başarıyla kaldırıldı."
