#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import tempfile
import time
import gi
import numpy as np
from scipy.io import wavfile

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Atk", "1.0")
from gi.repository import Atk, Gdk, GLib, Gtk

CONFIG_DIR = os.path.expanduser("~/.config/sirenpro")
PROFILES_FILE = os.path.join(CONFIG_DIR, "profiller.json")

VARSAYILAN_PROFILLER = {
    "AFAD / Sivil Savunma (Yükselen-Alçalan)": {
        "mod": "wail", "dalga": "sawtooth", "alt_hz": 380, "ust_hz": 920,
        "harmonik_oran": 1.5, "harmonik_seviye": 35, "hiz": 0.25, "darbe_orani": 100
    },
    "Federal Signal 2001 (Mekanik Motor Sireni)": {
        "mod": "wail", "dalga": "sawtooth", "alt_hz": 300, "ust_hz": 850,
        "harmonik_oran": 2.0, "harmonik_seviye": 45, "hiz": 0.2, "darbe_orani": 100
    },
    "Polis Devriye (Hızlı Yelp)": {
        "mod": "yelp", "dalga": "sine", "alt_hz": 650, "ust_hz": 1480,
        "harmonik_oran": 1.0, "harmonik_seviye": 0, "hiz": 3.8, "darbe_orani": 100
    },
    "Polis Müdahale (Ultra Hızlı Piercer)": {
        "mod": "yelp", "dalga": "square", "alt_hz": 720, "ust_hz": 1620,
        "harmonik_oran": 1.5, "harmonik_seviye": 20, "hiz": 8.5, "darbe_orani": 100
    },
    "Ambulans (Avrupa Çift Ton Hi-Lo)": {
        "mod": "hilow", "dalga": "sine", "alt_hz": 670, "ust_hz": 890,
        "harmonik_oran": 2.0, "harmonik_seviye": 15, "hiz": 1.2, "darbe_orani": 100
    },
    "İtfaiye Havalı Korna (Air Horn)": {
        "mod": "sabit", "dalga": "sawtooth", "alt_hz": 240, "ust_hz": 240,
        "harmonik_oran": 1.25, "harmonik_seviye": 70, "hiz": 1.0, "darbe_orani": 100
    },
    "Nükleer / Radyasyon Darbeli Alarm": {
        "mod": "darbeli", "dalga": "sawtooth", "alt_hz": 480, "ust_hz": 1150,
        "harmonik_oran": 1.5, "harmonik_seviye": 30, "hiz": 1.6, "darbe_orani": 75
    },
    "Gemi ve Liman Sis Düdüğü": {
        "mod": "sabit", "dalga": "sawtooth", "alt_hz": 135, "ust_hz": 135,
        "harmonik_oran": 1.5, "harmonik_seviye": 60, "hiz": 0.5, "darbe_orani": 100
    },
    "Sanayi ve Fabrika Vardiya Sireni": {
        "mod": "wail", "dalga": "triangle", "alt_hz": 440, "ust_hz": 880,
        "harmonik_oran": 2.0, "harmonik_seviye": 25, "hiz": 0.4, "darbe_orani": 100
    },
    "Kesik Kesik Acil Tahliye Uyarısı": {
        "mod": "kesik", "dalga": "square", "alt_hz": 950, "ust_hz": 950,
        "harmonik_oran": 1.0, "harmonik_seviye": 0, "hiz": 2.5, "darbe_orani": 50
    }
}

KLAVYE_TUS_HARITASI = {
    "z": (261.63, "Do4 (262 Hz)"),
    "s": (277.18, "Do#4 (277 Hz)"),
    "x": (293.66, "Re4 (294 Hz)"),
    "d": (311.13, "Re#4 (311 Hz)"),
    "c": (329.63, "Mi4 (330 Hz)"),
    "v": (349.23, "Fa4 (349 Hz)"),
    "g": (369.99, "Fa#4 (370 Hz)"),
    "b": (392.00, "Sol4 (392 Hz)"),
    "h": (415.30, "Sol#4 (415 Hz)"),
    "n": (440.00, "La4 (440 Hz)"),
    "j": (466.16, "La#4 (466 Hz)"),
    "m": (493.88, "Si4 (494 Hz)"),
    "q": (523.25, "Do5 (523 Hz)"),
    "2": (554.37, "Do#5 (554 Hz)"),
    "w": (587.33, "Re5 (587 Hz)"),
    "3": (622.25, "Re#5 (622 Hz)"),
    "e": (659.25, "Mi5 (659 Hz)"),
    "r": (698.46, "Fa5 (698 Hz)"),
    "5": (739.99, "Fa#5 (740 Hz)"),
    "t": (783.99, "Sol5 (784 Hz)"),
    "6": (830.61, "Sol#5 (831 Hz)"),
    "y": (880.00, "La5 (880 Hz)"),
    "7": (932.33, "La#5 (932 Hz)"),
    "u": (987.77, "Si5 (988 Hz)"),
    "i": (1046.50, "Do6 (1047 Hz)"),
    "o": (1174.66, "Re6 (1175 Hz)"),
    "p": (1318.51, "Mi6 (1319 Hz)")
}


class SirenSesiProPenceresi(Gtk.Window):
    def __init__(self):
        super().__init__(title="Siren Sesi Pro")
        self.set_default_size(680, 620)
        self.set_border_width(14)
        self.set_position(Gtk.WindowPosition.CENTER)

        os.makedirs(CONFIG_DIR, exist_ok=True)
        self.profiller = self._profilleri_yukle()
        self.calan_islem = None
        self.gecici_dosya = None

        self.klavye_kayit_aktif = False
        self.klavye_kayit_baslangic = 0.0
        self.klavye_olaylari = []

        self._arayuz_olustur()
        self._profil_secildi(self.profil_combo)

    def _profilleri_yukle(self):
        if os.path.exists(PROFILES_FILE):
            try:
                with open(PROFILES_FILE, "r", encoding="utf-8") as f:
                    yuklenen = json.load(f)
                if isinstance(yuklenen, dict) and yuklenen:
                    return yuklenen
            except Exception:
                pass
        self._profilleri_kaydet(VARSAYILAN_PROFILLER)
        return dict(VARSAYILAN_PROFILLER)

    def _profilleri_kaydet(self, veri):
        with open(PROFILES_FILE, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)

    def _erisim_ayarla(self, bilesen, ad, aciklama=""):
        erisim = bilesen.get_accessible()
        if erisim:
            erisim.set_name(ad)
            if aciklama:
                erisim.set_description(aciklama)

    def _arayuz_olustur(self):
        ana_kutu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(ana_kutu)

        defter = Gtk.Notebook()
        self._erisim_ayarla(defter, "Siren Sesi Pro Sekmeleri")
        ana_kutu.pack_start(defter, True, True, 0)

        sentez_sayfasi = self._sentez_sekmesi_olustur()
        defter.append_page(sentez_sayfasi, Gtk.Label(label="Siren Sentezleyici ve Profiller"))

        klavye_sayfasi = self._klavye_sekmesi_olustur()
        defter.append_page(klavye_sayfasi, Gtk.Label(label="Klavye ile Canlı Beste ve Üretim"))

        self.durum_etiketi = Gtk.Label(label="Sistem hazır. Parametreleri seçebilir veya klavye ile üretim yapabilirsiniz.")
        self.durum_etiketi.set_halign(Gtk.Align.START)
        self.durum_etiketi.get_accessible().set_role(Atk.Role.STATUSBAR)
        ana_kutu.pack_start(self.durum_etiketi, False, False, 2)

        self.connect("destroy", self.pencere_kapandi)

    def _sentez_sekmesi_olustur(self):
        kutu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        kutu.set_border_width(12)

        profil_ust = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        kutu.pack_start(profil_ust, False, False, 0)

        profil_etiket = Gtk.Label(label="Kayıtlı Profil:")
        profil_ust.pack_start(profil_etiket, False, False, 0)

        self.profil_combo = Gtk.ComboBoxText()
        self._erisim_ayarla(self.profil_combo, "Kayıtlı siren profili seçimi")
        self._profil_listesini_doldur()
        self.profil_combo.connect("changed", self._profil_secildi)
        profil_ust.pack_start(self.profil_combo, True, True, 0)

        yeni_profil_btn = Gtk.Button(label="Yeni Profil Kaydet")
        self._erisim_ayarla(yeni_profil_btn, "Mevcut ayarları yeni profil olarak kaydet")
        yeni_profil_btn.connect("clicked", self._yeni_profil_diyalogu)
        profil_ust.pack_start(yeni_profil_btn, False, False, 0)

        sil_profil_btn = Gtk.Button(label="Profili Sil")
        self._erisim_ayarla(sil_profil_btn, "Seçili profili sil")
        sil_profil_btn.connect("clicked", self._profil_sil)
        profil_ust.pack_start(sil_profil_btn, False, False, 0)

        izgara = Gtk.Grid()
        izgara.set_column_spacing(12)
        izgara.set_row_spacing(8)
        kutu.pack_start(izgara, True, True, 0)

        self.mod_combo = Gtk.ComboBoxText()
        modlar = [
            ("wail", "Yükselen-Alçalan (Sivil Savunma / Wail)"),
            ("yelp", "Hızlı Salınım (Polis / Yelp)"),
            ("hilow", "Çift Ton Geçişli (Ambulans / Hi-Lo)"),
            ("darbeli", "Darbeli Yükselen (Radyasyon / Alarm)"),
            ("kesik", "Kesik Kesik Darbe (Tahliye Uyarısı)"),
            ("sabit", "Sabit Frekans (Korna / Test Tonu)")
        ]
        for kod, ad in modlar:
            self.mod_combo.append(kod, ad)
        self.mod_combo.set_active(0)
        self._satir_ekle(izgara, 0, "Modülasyon Karakteri:", self.mod_combo)

        self.dalga_combo = Gtk.ComboBoxText()
        dalgalar = [
            ("sine", "Sinüs Dalgası (Yumuşak ve Net)"),
            ("sawtooth", "Testere Dişi Dalga (Mekanik Motor Sireni)"),
            ("square", "Kare Dalga (Sert ve Keskin)"),
            ("triangle", "Üçgen Dalga (Dengeli Harmonik)")
        ]
        for kod, ad in dalgalar:
            self.dalga_combo.append(kod, ad)
        self.dalga_combo.set_active(1)
        self._satir_ekle(izgara, 1, "Ana Dalga Formu:", self.dalga_combo)

        self.alt_frekans = Gtk.SpinButton.new_with_range(50, 8000, 5)
        self.alt_frekans.set_value(380)
        self._satir_ekle(izgara, 2, "Alt Frekans (Hz):", self.alt_frekans)

        self.ust_frekans = Gtk.SpinButton.new_with_range(50, 12000, 5)
        self.ust_frekans.set_value(920)
        self._satir_ekle(izgara, 3, "Üst Frekans (Hz):", self.ust_frekans)

        self.harmonik_oran = Gtk.SpinButton.new_with_range(0.5, 4.0, 0.25)
        self.harmonik_oran.set_digits(2)
        self.harmonik_oran.set_value(1.50)
        self._satir_ekle(izgara, 4, "İkinci Katman Frekans Çarpanı:", self.harmonik_oran)

        self.harmonik_seviye = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
        self.harmonik_seviye.set_value(35)
        self.harmonik_seviye.set_value_pos(Gtk.PositionType.RIGHT)
        self._satir_ekle(izgara, 5, "İkinci Katman Yoğunluğu (%):", self.harmonik_seviye)

        self.hiz_spin = Gtk.SpinButton.new_with_range(0.05, 25.0, 0.05)
        self.hiz_spin.set_digits(2)
        self.hiz_spin.set_value(0.25)
        self._satir_ekle(izgara, 6, "Döngü Hızı (Hz):", self.hiz_spin)

        self.darbe_orani = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 100, 5)
        self.darbe_orani.set_value(100)
        self.darbe_orani.set_value_pos(Gtk.PositionType.RIGHT)
        self._satir_ekle(izgara, 7, "Ses Doluluk Oranı (%):", self.darbe_orani)

        self.sure_spin = Gtk.SpinButton.new_with_range(1, 600, 1)
        self.sure_spin.set_value(10)
        self._satir_ekle(izgara, 8, "Süre (Saniye):", self.sure_spin)

        self.ses_olcek = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 5, 100, 5)
        self.ses_olcek.set_value(90)
        self.ses_olcek.set_value_pos(Gtk.PositionType.RIGHT)
        self._satir_ekle(izgara, 9, "Ses Yüksekliği (%):", self.ses_olcek)

        alt_dugmeler = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        alt_dugmeler.set_homogeneous(True)
        kutu.pack_start(alt_dugmeler, False, False, 4)

        self.dinle_dugme = Gtk.Button(label="Önizlemeyi Başlat")
        self.dinle_dugme.connect("clicked", self.onizleme_baslat)
        alt_dugmeler.pack_start(self.dinle_dugme, True, True, 0)

        self.durdur_dugme = Gtk.Button(label="Durdur")
        self.durdur_dugme.set_sensitive(False)
        self.durdur_dugme.connect("clicked", self.onizleme_durdur)
        alt_dugmeler.pack_start(self.durdur_dugme, True, True, 0)

        self.kaydet_dugme = Gtk.Button(label="WAV Olarak Kaydet")
        self.kaydet_dugme.connect("clicked", self.wav_kaydet)
        alt_dugmeler.pack_start(self.kaydet_dugme, True, True, 0)

        profil_aktar_kutusu = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        profil_aktar_kutusu.set_homogeneous(True)
        kutu.pack_start(profil_aktar_kutusu, False, False, 0)

        disa_aktar_btn = Gtk.Button(label="Tüm Profilleri Dışa Aktar (JSON)")
        disa_aktar_btn.connect("clicked", self._profilleri_disa_aktar)
        profil_aktar_kutusu.pack_start(disa_aktar_btn, True, True, 0)

        ice_aktar_btn = Gtk.Button(label="Profil Paketi İçe Aktar (JSON)")
        ice_aktar_btn.connect("clicked", self._profilleri_ice_aktar)
        profil_aktar_kutusu.pack_start(ice_aktar_btn, True, True, 0)

        return kutu

    def _klavye_sekmesi_olustur(self):
        kutu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        kutu.set_border_width(14)

        bilgi = Gtk.Label(
            label=(
                "Aşağıdaki etkileşim alanına odaklandığınızda klavye harf ve rakam tuşları "
                "(Z-M alt oktav, Q-P üst oktav) canlı siren tonları üretir. "
                "Kaydı başlatıp kendi siren melodinizi çaldıktan sonra WAV olarak dışa aktarabilirsiniz."
            ),
            xalign=0
        )
        bilgi.set_line_wrap(True)
        kutu.pack_start(bilgi, False, False, 0)

        ayar_kutusu = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        kutu.pack_start(ayar_kutusu, False, False, 0)

        ayar_kutusu.pack_start(Gtk.Label(label="Klavye Dalga Tipi:"), False, False, 0)
        self.klavye_dalga = Gtk.ComboBoxText()
        self.klavye_dalga.append("sawtooth", "Testere Dişi (Mekanik Siren)")
        self.klavye_dalga.append("sine", "Sinüs (Elektronik Siren)")
        self.klavye_dalga.append("square", "Kare (Keskin Uyarı)")
        self.klavye_dalga.set_active(0)
        self._erisim_ayarla(self.klavye_dalga, "Klavye dalga formu seçimi")
        ayar_kutusu.pack_start(self.klavye_dalga, True, True, 0)

        ayar_kutusu.pack_start(Gtk.Label(label="Ton Süresi (sn):"), False, False, 0)
        self.klavye_nota_sure = Gtk.SpinButton.new_with_range(0.1, 3.0, 0.1)
        self.klavye_nota_sure.set_digits(1)
        self.klavye_nota_sure.set_value(0.4)
        self._erisim_ayarla(self.klavye_nota_sure, "Tuş başına ton süresi")
        ayar_kutusu.pack_start(self.klavye_nota_sure, False, False, 0)

        self.klavye_alani = Gtk.Button(label="Klavye Sentezleyici Alanı (Odaklanın ve Tuşlara Basın)")
        self.klavye_alani.set_size_request(-1, 110)
        self._erisim_ayarla(
            self.klavye_alani,
            "Klavye Sentezleyici Etkileşim Alanı",
            "Bu alan seçiliyken Z, X, C, V, B, N, M ve Q, W, E, R, T, Y, U, I, O, P tuşlarına basarak canlı ses üretin."
        )
        self.klavye_alani.connect("key-press-event", self._klavye_tusa_basildi)
        kutu.pack_start(self.klavye_alani, False, False, 0)

        self.son_tus_etiketi = Gtk.Label(label="Son Çalınan Ton: Henüz tuşa basılmadı.", xalign=0)
        kutu.pack_start(self.son_tus_etiketi, False, False, 0)

        kayit_dugmeleri = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        kayit_dugmeleri.set_homogeneous(True)
        kutu.pack_start(kayit_dugmeleri, False, False, 0)

        self.klavye_kayit_baslat_btn = Gtk.Button(label="Klavye Kaydını Başlat")
        self.klavye_kayit_baslat_btn.connect("clicked", self._klavye_kayit_baslat)
        kayit_dugmeleri.pack_start(self.klavye_kayit_baslat_btn, True, True, 0)

        self.klavye_kayit_bitir_btn = Gtk.Button(label="Kaydı Tamamla ve WAV Kaydet")
        self.klavye_kayit_bitir_btn.set_sensitive(False)
        self.klavye_kayit_bitir_btn.connect("clicked", self._klavye_kayit_bitir_ve_kaydet)
        kayit_dugmeleri.pack_start(self.klavye_kayit_bitir_btn, True, True, 0)

        return kutu

    def _satir_ekle(self, izgara, satir, etiket_metni, bilesen):
        etiket = Gtk.Label(label=etiket_metni)
        etiket.set_halign(Gtk.Align.START)
        etiket.set_mnemonic_widget(bilesen)
        bilesen.set_hexpand(True)
        self._erisim_ayarla(bilesen, etiket_metni.replace(":", ""))
        izgara.attach(etiket, 0, satir, 1, 1)
        izgara.attach(bilesen, 1, satir, 1, 1)

    def _profil_listesini_doldur(self, secilecek_ad=None):
        self.profil_combo.remove_all()
        adlar = list(self.profiller.keys())
        for ad in adlar:
            self.profil_combo.append(ad, ad)
        if secilecek_ad and secilecek_ad in adlar:
            self.profil_combo.set_active_id(secilecek_ad)
        elif adlar:
            self.profil_combo.set_active(0)

    def _profil_secildi(self, combo):
        ad = combo.get_active_text()
        if not ad or ad not in self.profiller:
            return
        veri = self.profiller[ad]
        self.mod_combo.set_active_id(veri.get("mod", "wail"))
        self.dalga_combo.set_active_id(veri.get("dalga", "sawtooth"))
        self.alt_frekans.set_value(veri.get("alt_hz", 380))
        self.ust_frekans.set_value(veri.get("ust_hz", 920))
        self.harmonik_oran.set_value(veri.get("harmonik_oran", 1.5))
        self.harmonik_seviye.set_value(veri.get("harmonik_seviye", 35))
        self.hiz_spin.set_value(veri.get("hiz", 0.25))
        self.darbe_orani.set_value(veri.get("darbe_orani", 100))
        self.durum_etiketi.set_text(f"Profil yüklendi: {ad}")

    def _yeni_profil_diyalogu(self, dugme):
        diyalog = Gtk.Dialog(title="Yeni Siren Profili Kaydet", parent=self, flags=0)
        diyalog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OK, Gtk.ResponseType.OK)
        diyalog.set_default_size(380, 130)

        icerik = diyalog.get_content_area()
        icerik.set_border_width(12)
        icerik.set_spacing(8)

        etiket = Gtk.Label(label="Profil Adı:", xalign=0)
        icerik.pack_start(etiket, False, False, 0)

        giris = Gtk.Entry()
        giris.set_placeholder_text("Örnek: Özel Deprem Uyarı Sireni")
        self._erisim_ayarla(giris, "Yeni profil adı")
        icerik.pack_start(giris, False, False, 0)
        diyalog.show_all()

        yanit = diyalog.run()
        profil_adi = giris.get_text().strip()
        diyalog.destroy()

        if yanit == Gtk.ResponseType.OK and profil_adi:
            self.profiller[profil_adi] = {
                "mod": self.mod_combo.get_active_id(),
                "dalga": self.dalga_combo.get_active_id(),
                "alt_hz": self.alt_frekans.get_value(),
                "ust_hz": self.ust_frekans.get_value(),
                "harmonik_oran": self.harmonik_oran.get_value(),
                "harmonik_seviye": self.harmonik_seviye.get_value(),
                "hiz": self.hiz_spin.get_value(),
                "darbe_orani": self.darbe_orani.get_value()
            }
            self._profilleri_kaydet(self.profiller)
            self._profil_listesini_doldur(profil_adi)
            self.durum_etiketi.set_text(f"Yeni profil kaydedildi: {profil_adi}")

    def _profil_sil(self, dugme):
        ad = self.profil_combo.get_active_text()
        if not ad or ad not in self.profiller:
            return
        if len(self.profiller) <= 1:
            self.durum_etiketi.set_text("Sistemde en az bir profil bulunmalıdır.")
            return
        del self.profiller[ad]
        self._profilleri_kaydet(self.profiller)
        self._profil_listesini_doldur()
        self.durum_etiketi.set_text(f"Profil silindi: {ad}")

    def _profilleri_disa_aktar(self, dugme):
        diyalog = Gtk.FileChooserDialog(title="Profilleri Dışa Aktar", parent=self, action=Gtk.FileChooserAction.SAVE)
        diyalog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
        diyalog.set_current_name("siren_profilleri.json")
        if diyalog.run() == Gtk.ResponseType.OK:
            yol = diyalog.get_filename()
            if not yol.lower().endswith(".json"):
                yol += ".json"
            with open(yol, "w", encoding="utf-8") as f:
                json.dump(self.profiller, f, ensure_ascii=False, indent=2)
            self.durum_etiketi.set_text(f"Tüm profiller dışa aktarıldı: {os.path.basename(yol)}")
        diyalog.destroy()

    def _profilleri_ice_aktar(self, dugme):
        diyalog = Gtk.FileChooserDialog(title="Profil Paketi İçe Aktar", parent=self, action=Gtk.FileChooserAction.OPEN)
        diyalog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        if diyalog.run() == Gtk.ResponseType.OK:
            yol = diyalog.get_filename()
            try:
                with open(yol, "r", encoding="utf-8") as f:
                    yeni_veri = json.load(f)
                if isinstance(yeni_veri, dict):
                    self.profiller.update(yeni_veri)
                    self._profilleri_kaydet(self.profiller)
                    self._profil_listesini_doldur()
                    self.durum_etiketi.set_text(f"Profiller içe aktarıldı. Toplam profil: {len(self.profiller)}")
            except Exception as exc:
                self.durum_etiketi.set_text(f"İçe aktarma hatası: {exc}")
        diyalog.destroy()

    def _dalga_uret(self, faz, tip):
        if tip == "sine":
            return np.sin(faz)
        if tip == "square":
            return np.sign(np.sin(faz))
        if tip == "triangle":
            return 2 * np.abs(2 * ((faz / (2 * np.pi)) % 1.0) - 1) - 1
        return 2 * ((faz / (2 * np.pi)) % 1.0) - 1

    def ses_verisi_uret(self):
        ornekleme_hizi = 44100
        sure = self.sure_spin.get_value()
        f_alt = self.alt_frekans.get_value()
        f_ust = self.ust_frekans.get_value()
        h_oran = self.harmonik_oran.get_value()
        h_seviye = self.harmonik_seviye.get_value() / 100.0
        hiz = self.hiz_spin.get_value()
        doluluk = self.darbe_orani.get_value() / 100.0
        ses_yuzdesi = self.ses_olcek.get_value() / 100.0
        mod_tipi = self.mod_combo.get_active_id()
        dalga_tipi = self.dalga_combo.get_active_id()

        t = np.linspace(0, sure, int(ornekleme_hizi * sure), endpoint=False)

        if mod_tipi == "wail":
            mod = 0.5 * (1 - np.cos(2 * np.pi * hiz * t))
            anlik_frekans = f_alt + (f_ust - f_alt) * mod
        elif mod_tipi == "yelp":
            mod = 0.5 * (1 + np.sin(2 * np.pi * hiz * t))
            anlik_frekans = f_alt + (f_ust - f_alt) * mod
        elif mod_tipi == "hilow":
            kare = np.where(np.sin(2 * np.pi * hiz * t) >= 0, 1.0, 0.0)
            anlik_frekans = f_alt + (f_ust - f_alt) * kare
        elif mod_tipi == "darbeli":
            testere = (t * hiz) % 1.0
            anlik_frekans = f_alt + (f_ust - f_alt) * testere
        else:
            anlik_frekans = np.full_like(t, f_alt)

        faz1 = 2 * np.pi * np.cumsum(anlik_frekans) / ornekleme_hizi
        sinyal = self._dalga_uret(faz1, dalga_tipi)

        if h_seviye > 0:
            faz2 = 2 * np.pi * np.cumsum(anlik_frekans * h_oran) / ornekleme_hizi
            sinyal = sinyal + h_seviye * self._dalga_uret(faz2, dalga_tipi)
            sinyal = sinyal / (1.0 + h_seviye)

        if doluluk < 1.0 or mod_tipi in ("darbeli", "kesik"):
            etkin_doluluk = doluluk if doluluk < 1.0 else 0.75
            zarf = np.where((t * hiz) % 1.0 < etkin_doluluk, 1.0, 0.0)
            sinyal = sinyal * zarf

        yumusatma = int(ornekleme_hizi * 0.02)
        if len(sinyal) > yumusatma * 2:
            sinyal[:yumusatma] *= np.linspace(0, 1, yumusatma)
            sinyal[-yumusatma:] *= np.linspace(1, 0, yumusatma)

        sinyal = sinyal * ses_yuzdesi
        pcm_veri = np.int16(np.clip(sinyal, -1.0, 1.0) * 32767)
        return ornekleme_hizi, pcm_veri

    def _dosya_oynat(self, dosya_yolu):
        if shutil.which("paplay"):
            komut = ["paplay", dosya_yolu]
        else:
            komut = ["aplay", "-D", "default", "-q", dosya_yolu]
        return subprocess.Popen(komut, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def onizleme_baslat(self, dugme):
        self.onizleme_durdur(None)
        self.durum_etiketi.set_text("Siren sentezleniyor ve oynatılıyor...")
        ornekleme_hizi, pcm_veri = self.ses_verisi_uret()

        fd, yol = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        self.gecici_dosya = yol
        wavfile.write(yol, ornekleme_hizi, pcm_veri)

        self.calan_islem = self._dosya_oynat(yol)
        self.dinle_dugme.set_sensitive(False)
        self.durdur_dugme.set_sensitive(True)

    def onizleme_durdur(self, dugme):
        if self.calan_islem and self.calan_islem.poll() is None:
            self.calan_islem.terminate()
            self.calan_islem.wait()
        self.calan_islem = None
        if self.gecici_dosya and os.path.exists(self.gecici_dosya):
            os.remove(self.gecici_dosya)
            self.gecici_dosya = None
        self.dinle_dugme.set_sensitive(True)
        self.durdur_dugme.set_sensitive(False)
        self.durum_etiketi.set_text("Oynatma durduruldu.")

    def wav_kaydet(self, dugme):
        ornekleme_hizi, pcm_veri = self.ses_verisi_uret()
        self._pcm_wav_olarak_kaydet(ornekleme_hizi, pcm_veri, "siren_pro.wav")

    def _pcm_wav_olarak_kaydet(self, ornekleme_hizi, pcm_veri, varsayilan_ad):
        diyalog = Gtk.FileChooserDialog(title="WAV Dosyasını Kaydet", parent=self, action=Gtk.FileChooserAction.SAVE)
        diyalog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
        diyalog.set_do_overwrite_confirmation(True)
        diyalog.set_current_name(varsayilan_ad)

        filtre = Gtk.FileFilter()
        filtre.set_name("WAV Ses Dosyaları (*.wav)")
        filtre.add_pattern("*.wav")
        diyalog.add_filter(filtre)

        if diyalog.run() == Gtk.ResponseType.OK:
            hedef_yol = diyalog.get_filename()
            if not hedef_yol.lower().endswith(".wav"):
                hedef_yol += ".wav"
            wavfile.write(hedef_yol, ornekleme_hizi, pcm_veri)
            self.durum_etiketi.set_text(f"WAV dosyası kaydedildi: {os.path.basename(hedef_yol)}")
        diyalog.destroy()

    def _klavye_tusa_basildi(self, widget, event):
        tus_adi = Gdk.keyval_name(event.keyval)
        if not tus_adi:
            return False
        tus = tus_adi.lower()
        if tus not in KLAVYE_TUS_HARITASI:
            return False

        frekans, nota_etiketi = KLAVYE_TUS_HARITASI[tus]
        sure = self.klavye_nota_sure.get_value()
        dalga = self.klavye_dalga.get_active_id()
        ses_yuzdesi = self.ses_olcek.get_value() / 100.0
        ornekleme_hizi = 44100

        t = np.linspace(0, sure, int(ornekleme_hizi * sure), endpoint=False)
        faz = 2 * np.pi * frekans * t
        sinyal = self._dalga_uret(faz, dalga)

        yumusatma = int(ornekleme_hizi * 0.015)
        if len(sinyal) > yumusatma * 2:
            sinyal[:yumusatma] *= np.linspace(0, 1, yumusatma)
            sinyal[-yumusatma:] *= np.linspace(1, 0, yumusatma)

        sinyal = sinyal * ses_yuzdesi
        pcm_veri = np.int16(np.clip(sinyal, -1.0, 1.0) * 32767)

        if self.klavye_kayit_aktif:
            zaman_farki = time.time() - self.klavye_kayit_baslangic
            self.klavye_olaylari.append((zaman_farki, frekans, sure, dalga, ses_yuzdesi))

        self.son_tus_etiketi.set_text(f"Son Çalınan Ton: {tus.upper()} tuşu - {nota_etiketi}")
        fd, yol = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        wavfile.write(yol, ornekleme_hizi, pcm_veri)
        self._dosya_oynat(yol)
        GLib.timeout_add(int(sure * 1000) + 500, lambda: os.remove(yol) if os.path.exists(yol) else False)
        return True

    def _klavye_kayit_baslat(self, dugme):
        self.klavye_olaylari = []
        self.klavye_kayit_baslangic = time.time()
        self.klavye_kayit_aktif = True
        self.klavye_kayit_baslat_btn.set_sensitive(False)
        self.klavye_kayit_bitir_btn.set_sensitive(True)
        self.klavye_alani.grab_focus()
        self.durum_etiketi.set_text("Klavye kaydı başladı. Tuşlara basarak kendi siren melodinizi oluşturun.")

    def _klavye_kayit_bitir_ve_kaydet(self, dugme):
        self.klavye_kayit_aktif = False
        self.klavye_kayit_baslat_btn.set_sensitive(True)
        self.klavye_kayit_bitir_btn.set_sensitive(False)

        if not self.klavye_olaylari:
            self.durum_etiketi.set_text("Kayıt sırasında hiçbir tuşa basılmadı.")
            return

        ornekleme_hizi = 44100
        toplam_sure = max(bas + sur for bas, _, sur, _, _ in self.klavye_olaylari) + 0.2
        ana_kanal = np.zeros(int(ornekleme_hizi * toplam_sure), dtype=np.float64)

        for baslangic, frekans, sure, dalga, ses_yuzdesi in self.klavye_olaylari:
            bas_indeks = int(baslangic * ornekleme_hizi)
            ornek_sayisi = int(sure * ornekleme_hizi)
            t = np.linspace(0, sure, ornek_sayisi, endpoint=False)
            faz = 2 * np.pi * frekans * t
            parca = self._dalga_uret(faz, dalga) * ses_yuzdesi

            yumusatma = int(ornekleme_hizi * 0.015)
            if len(parca) > yumusatma * 2:
                parca[:yumusatma] *= np.linspace(0, 1, yumusatma)
                parca[-yumusatma:] *= np.linspace(1, 0, yumusatma)

            bitis_indeks = min(len(ana_kanal), bas_indeks + len(parca))
            ana_kanal[bas_indeks:bitis_indeks] += parca[:bitis_indeks - bas_indeks]

        maks = np.max(np.abs(ana_kanal))
        if maks > 1.0:
            ana_kanal = ana_kanal / maks

        pcm_veri = np.int16(np.clip(ana_kanal, -1.0, 1.0) * 32767)
        self._pcm_wav_olarak_kaydet(ornekleme_hizi, pcm_veri, "klavye_siren_bestesi.wav")

    def pencere_kapandi(self, pencere):
        self.onizleme_durdur(None)
        Gtk.main_quit()


if __name__ == "__main__":
    pencere = SirenSesiProPenceresi()
    pencere.show_all()
    Gtk.main()
