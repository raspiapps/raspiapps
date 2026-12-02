#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import threading
import urllib.request
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Atk", "1.0")
from gi.repository import Atk, Gdk, GLib, Gtk

REPO_RAW_BASE = "https://raw.githubusercontent.com/raspiapps/raspiapps/main"
CATALOG_URL = f"{REPO_RAW_BASE}/apps.json"
STATE_DIR = os.path.expanduser("~/.local/share/raspiapps")
INSTALLED_FILE = os.path.join(STATE_DIR, "installed.json")
LOCAL_WEBSITE_PATHS = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "website"),
    "/usr/share/raspiapps/website"
]


class RaspiAppsWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="RaspiApps Uygulama Mağazası")
        self.set_default_size(900, 620)
        self.set_border_width(12)

        os.makedirs(STATE_DIR, exist_ok=True)
        self.apps_data = []
        self.selected_app_id = None
        self.is_busy = False
        self.last_catalog_raw = ""

        self._setup_shortcuts()
        self._build_ui()
        self._fetch_catalog_async()

    def _setup_shortcuts(self):
        accel = Gtk.AccelGroup()
        self.add_accel_group(accel)
        key, mod = Gtk.accelerator_parse("<Control>f")
        accel.connect(key, mod, Gtk.AccelFlags.VISIBLE, self._focus_search)

    def _focus_search(self, *args):
        self.search_entry.grab_focus()
        return True

    def _set_accessible(self, widget, name, description=""):
        accessible = widget.get_accessible()
        if accessible:
            accessible.set_name(name)
            if description:
                accessible.set_description(description)

    def _build_ui(self):
        main_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(main_vbox)

        top_hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        main_vbox.pack_start(top_hbox, False, False, 0)

        search_label = Gtk.Label(label="Uygulama Ara:")
        search_label.set_mnemonic_widget(None)
        top_hbox.pack_start(search_label, False, False, 0)

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Uygulama adı, kategori veya açıklama yazın (Ctrl+F)")
        self._set_accessible(
            self.search_entry,
            "Uygulama arama kutusu",
            "Mağazadaki uygulamaları filtrelemek için metin girin."
        )
        self.search_entry.connect("search-changed", self._on_search_changed)
        top_hbox.pack_start(self.search_entry, True, True, 0)

        self.refresh_btn = Gtk.Button(label="Şimdi Yenile")
        self._set_accessible(self.refresh_btn, "Kataloğu şimdi yenile")
        self.refresh_btn.connect("clicked", lambda _: self._fetch_catalog_async())
        top_hbox.pack_start(self.refresh_btn, False, False, 0)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        paned.set_position(340)
        main_vbox.pack_start(paned, True, True, 0)

        left_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        paned.pack1(left_vbox, True, False)

        list_header = Gtk.Label(label="Uygulamalar", xalign=0)
        left_vbox.pack_start(list_header, False, False, 0)

        list_scroll = Gtk.ScrolledWindow()
        list_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        list_scroll.set_shadow_type(Gtk.ShadowType.IN)
        left_vbox.pack_start(list_scroll, True, True, 0)

        self.app_store = Gtk.ListStore(str, str, str, str)
        self.app_tree = Gtk.TreeView(model=self.app_store)
        self.app_tree.set_headers_visible(True)
        self._set_accessible(
            self.app_tree,
            "Uygulama listesi",
            "Yön tuşları ile uygulamalar arasında gezinebilirsiniz."
        )

        col_name = Gtk.TreeViewColumn("Uygulama Adı", Gtk.CellRendererText(), text=1)
        col_name.set_expand(True)
        self.app_tree.append_column(col_name)

        col_cat = Gtk.TreeViewColumn("Kategori", Gtk.CellRendererText(), text=2)
        self.app_tree.append_column(col_cat)

        col_status = Gtk.TreeViewColumn("Durum", Gtk.CellRendererText(), text=3)
        self.app_tree.append_column(col_status)

        selection = self.app_tree.get_selection()
        selection.connect("changed", self._on_selection_changed)
        list_scroll.add(self.app_tree)

        right_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        right_vbox.set_margin_start(8)
        paned.pack2(right_vbox, True, False)

        self.detail_title = Gtk.Label(label="Uygulama Seçilmedi", xalign=0)
        self.detail_title.set_selectable(True)
        right_vbox.pack_start(self.detail_title, False, False, 0)

        self.detail_meta = Gtk.Label(label="", xalign=0)
        self.detail_meta.set_selectable(True)
        right_vbox.pack_start(self.detail_meta, False, False, 0)

        desc_label = Gtk.Label(label="Uygulama Açıklaması:", xalign=0)
        right_vbox.pack_start(desc_label, False, False, 0)

        desc_scroll = Gtk.ScrolledWindow()
        desc_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        desc_scroll.set_shadow_type(Gtk.ShadowType.IN)
        right_vbox.pack_start(desc_scroll, True, True, 0)

        self.desc_view = Gtk.TextView()
        self.desc_view.set_editable(False)
        self.desc_view.set_cursor_visible(True)
        self.desc_view.set_wrap_mode(Gtk.WrapMode.WORD)
        self.desc_view.set_left_margin(8)
        self.desc_view.set_right_margin(8)
        self.desc_view.set_top_margin(8)
        self.desc_view.set_bottom_margin(8)
        self._set_accessible(
            self.desc_view,
            "Uygulama açıklaması",
            "Seçili uygulamanın ayrıntılı açıklaması."
        )
        desc_scroll.add(self.desc_view)

        action_hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        right_vbox.pack_start(action_hbox, False, False, 0)

        self.install_btn = Gtk.Button(label="Uygulamayı Kur")
        self.install_btn.set_sensitive(False)
        self._set_accessible(self.install_btn, "Seçili uygulamayı kur")
        self.install_btn.connect("clicked", lambda _: self._run_app_script("install"))
        action_hbox.pack_start(self.install_btn, True, True, 0)

        self.uninstall_btn = Gtk.Button(label="Uygulamayı Kaldır")
        self.uninstall_btn.set_sensitive(False)
        self._set_accessible(self.uninstall_btn, "Seçili uygulamayı kaldır")
        self.uninstall_btn.connect("clicked", lambda _: self._run_app_script("uninstall"))
        action_hbox.pack_start(self.uninstall_btn, True, True, 0)

        self.website_btn = Gtk.Button(label="Web Sitesini Aç")
        self.website_btn.set_sensitive(True)
        self._set_accessible(self.website_btn, "Web sitesini tarayıcıda aç")
        self.website_btn.connect("clicked", self._on_open_website)
        action_hbox.pack_start(self.website_btn, False, False, 0)

        log_label = Gtk.Label(label="İşlem Günlüğü:", xalign=0)
        main_vbox.pack_start(log_label, False, False, 0)

        log_scroll = Gtk.ScrolledWindow()
        log_scroll.set_size_request(-1, 130)
        log_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        log_scroll.set_shadow_type(Gtk.ShadowType.IN)
        main_vbox.pack_start(log_scroll, False, False, 0)

        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_cursor_visible(True)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self._set_accessible(
            self.log_view,
            "İşlem günlüğü",
            "Kurulum, kaldırma ve senkronizasyon kayıtları."
        )
        log_scroll.add(self.log_view)

        self.status_bar = Gtk.Statusbar()
        self.status_context = self.status_bar.get_context_id("raspiapps")
        self.status_bar.push(self.status_context, "Hazır. GitHub deposu ile senkronize ediliyor...")
        main_vbox.pack_start(self.status_bar, False, False, 0)

    def _get_installed_apps(self):
        if not os.path.exists(INSTALLED_FILE):
            return set()
        try:
            with open(INSTALLED_FILE, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            return set()

    def _set_app_installed(self, app_id, installed):
        current = self._get_installed_apps()
        if installed:
            current.add(app_id)
        else:
            current.discard(app_id)
        with open(INSTALLED_FILE, "w", encoding="utf-8") as f:
            json.dump(sorted(list(current)), f, ensure_ascii=False, indent=2)

    def _append_log(self, text):
        buf = self.log_view.get_buffer()
        end_iter = buf.get_end_iter()
        buf.insert(end_iter, text + "\n")
        mark = buf.create_mark(None, buf.get_end_iter(), False)
        self.log_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)

    def _fetch_catalog_async(self):
        self.status_bar.push(self.status_context, "Katalog güncelleniyor...")
        threading.Thread(target=self._fetch_catalog_worker, daemon=True).start()

    def _fetch_catalog_worker(self):
        try:
            req = urllib.request.Request(
                CATALOG_URL,
                headers={"Cache-Control": "no-cache", "User-Agent": "RaspiApps/1.0"}
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw_text = resp.read().decode("utf-8")
            if raw_text != self.last_catalog_raw:
                data = json.loads(raw_text)
                apps = data.get("apps", [])
                self.last_catalog_raw = raw_text
                GLib.idle_add(self._update_catalog_ui, apps)
            else:
                GLib.idle_add(
                    self._update_status_only,
                    f"Katalog güncel. Toplam {len(self.apps_data)} uygulama mevcut."
                )
        except Exception as exc:
            GLib.idle_add(self._append_log, f"Katalog erişim hatası: {exc}")
            GLib.idle_add(self._update_status_only, "Bağlantı bekleniyor. GitHub deposu kontrol edilemedi.")

    def _update_status_only(self, message):
        self.status_bar.push(self.status_context, message)

    def _update_catalog_ui(self, apps):
        self.apps_data = apps
        self._populate_list()
        self.status_bar.push(
            self.status_context,
            f"Katalog senkronize edildi. Toplam {len(self.apps_data)} uygulama mevcut."
        )

    def _populate_list(self):
        query = self.search_entry.get_text().strip().lower()
        installed_set = self._get_installed_apps()
        prev_selected = self.selected_app_id

        self.app_store.clear()
        select_path = None

        for app in self.apps_data:
            app_id = app.get("id", "")
            name = app.get("name", app_id)
            category = app.get("category", "Genel")
            summary = app.get("summary", "")
            searchable = f"{name} {category} {summary} {app_id}".lower()

            if query and query not in searchable:
                continue

            status_text = "Kurulu" if app_id in installed_set else "Kurulu Değil"
            tree_iter = self.app_store.append([app_id, name, category, status_text])
            if app_id == prev_selected:
                select_path = self.app_store.get_path(tree_iter)

        if select_path is not None:
            self.app_tree.get_selection().select_path(select_path)
        elif len(self.app_store) > 0 and prev_selected is None:
            self.app_tree.get_selection().select_path(Gtk.TreePath.new_first())

    def _on_search_changed(self, entry):
        self._populate_list()

    def _on_selection_changed(self, selection):
        model, tree_iter = selection.get_selected()
        if tree_iter is None:
            self.selected_app_id = None
            self.detail_title.set_text("Uygulama Seçilmedi")
            self.detail_meta.set_text("")
            self.desc_view.get_buffer().set_text("")
            self.install_btn.set_sensitive(False)
            self.uninstall_btn.set_sensitive(False)
            return

        app_id = model[tree_iter][0]
        self.selected_app_id = app_id
        app_info = next((a for a in self.apps_data if a.get("id") == app_id), {})

        name = app_info.get("name", app_id)
        category = app_info.get("category", "Genel")
        version = app_info.get("version", "1.0.0")
        installed = app_id in self._get_installed_apps()

        self.detail_title.set_markup(f"<b>{GLib.markup_escape_text(name)}</b>")
        self.detail_meta.set_text(
            f"Kategori: {category}  |  Sürüm: {version}  |  Durum: {'Kurulu' if installed else 'Kurulu Değil'}"
        )

        if not self.is_busy:
            self.install_btn.set_sensitive(not installed)
            self.uninstall_btn.set_sensitive(installed)

        self.desc_view.get_buffer().set_text("Açıklama GitHub deposundan yükleniyor...")
        threading.Thread(target=self._fetch_description_worker, args=(app_id, app_info), daemon=True).start()

    def _fetch_description_worker(self, app_id, app_info):
        desc_url = f"{REPO_RAW_BASE}/apps/{app_id}/description"
        try:
            req = urllib.request.Request(desc_url, headers={"Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                text = resp.read().decode("utf-8").strip()
        except Exception:
            text = app_info.get("summary", "Açıklama bilgisi bulunamadı.")

        GLib.idle_add(self._apply_description, app_id, text)

    def _apply_description(self, app_id, text):
        if self.selected_app_id == app_id:
            self.desc_view.get_buffer().set_text(text)

    def _read_local_website_file(self):
        for path in LOCAL_WEBSITE_PATHS:
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        lines = f.read().strip().splitlines()
                        if lines and lines[0].strip().startswith("http"):
                            return lines[0].strip()
                except Exception:
                    pass
        return "https://raspiapps.volkan-ozdemir.com.tr"

    def _on_open_website(self, button):
        target = self._read_local_website_file()
        browser_cmd = None
        for candidate in ("firefox", "firefox-esr", "chromium", "chromium-browser", "google-chrome", "xdg-open"):
            found = shutil.which(candidate)
            if found:
                browser_cmd = found
                break

        if browser_cmd:
            try:
                subprocess.Popen(
                    [browser_cmd, target],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True
                )
                self.status_bar.push(self.status_context, f"Web sitesi açıldı: {target}")
            except Exception as exc:
                self._append_log(f"Tarayıcı açma hatası: {exc}")

    def _run_app_script(self, action):
        if self.is_busy or not self.selected_app_id:
            return

        app_id = self.selected_app_id
        self.is_busy = True
        self.install_btn.set_sensitive(False)
        self.uninstall_btn.set_sensitive(False)

        action_label = "Kurulum" if action == "install" else "Kaldırma"
        self._append_log(f"--- {app_id} için {action_label} işlemi başlatılıyor ---")
        self.status_bar.push(self.status_context, f"{app_id}: {action_label} devam ediyor...")

        threading.Thread(target=self._script_worker, args=(app_id, action), daemon=True).start()

    def _script_worker(self, app_id, action):
        script_url = f"{REPO_RAW_BASE}/apps/{app_id}/{action}"
        tmp_script = f"/tmp/raspiapps_{app_id}_{action}.sh"
        try:
            req = urllib.request.Request(script_url, headers={"Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                script_content = resp.read().decode("utf-8")

            with open(tmp_script, "w", encoding="utf-8") as f:
                f.write(script_content)
            os.chmod(tmp_script, 0o755)

            process = subprocess.Popen(
                ["bash", tmp_script],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )

            for line in process.stdout:
                GLib.idle_add(self._append_log, line.rstrip())

            return_code = process.wait()
            if os.path.exists(tmp_script):
                os.remove(tmp_script)

            success = return_code == 0
            GLib.idle_add(self._on_script_finished, app_id, action, success, return_code)
        except Exception as exc:
            GLib.idle_add(self._append_log, f"İşlem hatası: {exc}")
            GLib.idle_add(self._on_script_finished, app_id, action, False, -1)

    def _on_script_finished(self, app_id, action, success, return_code):
        self.is_busy = False
        if success:
            self._set_app_installed(app_id, action == "install")
            self._append_log(f"İşlem başarıyla tamamlandı ({app_id}).")
            self.status_bar.push(self.status_context, f"{app_id} işlemi başarıyla tamamlandı.")
        else:
            self._append_log(f"İşlem başarısız oldu (Çıkış kodu: {return_code}).")
            self.status_bar.push(self.status_context, f"{app_id} işlemi sırasında hata oluştu.")

        self._populate_list()
        self._on_selection_changed(self.app_tree.get_selection())


def main():
    win = RaspiAppsWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
