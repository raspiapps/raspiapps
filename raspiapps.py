#!/usr/bin/env python3
import hashlib
import json
import os
import shutil
import subprocess
import threading
import urllib.parse
import urllib.request
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Atk", "1.0")
from gi.repository import Atk, Gdk, GLib, Gtk

REPO_OWNER = "raspiapps"
REPO_NAME = "raspiapps"
REPO_BRANCH = "main"
GITHUB_API_APPS_URL = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/contents/apps?ref={REPO_BRANCH}"
REPO_RAW_BASE = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/{REPO_BRANCH}"

STATE_DIR = os.path.expanduser("~/.local/share/raspiapps")
INSTALLED_FILE = os.path.join(STATE_DIR, "installed.json")
LOCAL_WEBSITE_PATHS = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "website"),
    "/usr/share/raspiapps/website"
]
AUTO_REFRESH_SECONDS = 600


class RaspiAppsWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="RaspiApps Uygulama Mağazası")
        self.set_default_size(900, 620)
        self.set_border_width(12)

        os.makedirs(STATE_DIR, exist_ok=True)
        self.apps_data = []
        self.descriptions_cache = {}
        self.updates_available = set()
        self.selected_app_id = None
        self.is_busy = False

        self._setup_shortcuts()
        self._build_ui()
        self._fetch_catalog_async(is_auto=False)
        GLib.timeout_add_seconds(AUTO_REFRESH_SECONDS, self._on_auto_refresh_timer)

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
        top_hbox.pack_start(search_label, False, False, 0)

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Uygulama adı veya açıklama yazın (Ctrl+F)")
        search_label.set_mnemonic_widget(self.search_entry)
        self._set_accessible(
            self.search_entry,
            "Uygulama arama kutusu",
            "Mağazadaki uygulamaları filtrelemek için metin girin."
        )
        self.search_entry.connect("search-changed", self._on_search_changed)
        top_hbox.pack_start(self.search_entry, True, True, 0)

        self.refresh_btn = Gtk.Button(label="Şimdi Yenile")
        self._set_accessible(self.refresh_btn, "Mağazayı şimdi yenile")
        self.refresh_btn.connect("clicked", lambda _: self._fetch_catalog_async(is_auto=False))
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

        self.app_store = Gtk.ListStore(str, str, str)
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

        col_status = Gtk.TreeViewColumn("Durum", Gtk.CellRendererText(), text=2)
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
        self.install_btn.connect("clicked", lambda _: self._run_app_script("install.sh"))
        action_hbox.pack_start(self.install_btn, True, True, 0)

        self.update_btn = Gtk.Button(label="Uygulamayı Güncelle")
        self.update_btn.set_sensitive(False)
        self._set_accessible(self.update_btn, "Seçili uygulamayı güncelle")
        self.update_btn.connect("clicked", lambda _: self._run_app_script("install.sh", is_update=True))
        action_hbox.pack_start(self.update_btn, True, True, 0)

        self.uninstall_btn = Gtk.Button(label="Uygulamayı Kaldır")
        self.uninstall_btn.set_sensitive(False)
        self._set_accessible(self.uninstall_btn, "Seçili uygulamayı kaldır")
        self.uninstall_btn.connect("clicked", lambda _: self._run_app_script("uninstall.sh"))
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
        self.status_bar.get_accessible().set_role(Atk.Role.STATUSBAR)
        self.status_bar.push(self.status_context, "Hazır. GitHub deposu ile senkronize ediliyor...")
        main_vbox.pack_start(self.status_bar, False, False, 0)

    def _on_auto_refresh_timer(self):
        if not self.is_busy:
            self._fetch_catalog_async(is_auto=True)
        return True

    def _get_installed_map(self):
        if not os.path.exists(INSTALLED_FILE):
            return {}
        try:
            with open(INSTALLED_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return {item: "" for item in data}
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return {}

    def _set_app_installed(self, app_id, installed, script_hash=""):
        current = self._get_installed_map()
        if installed:
            current[app_id] = script_hash
            self.updates_available.discard(app_id)
        else:
            current.pop(app_id, None)
            self.updates_available.discard(app_id)
        with open(INSTALLED_FILE, "w", encoding="utf-8") as f:
            json.dump(current, f, ensure_ascii=False, indent=2)

    def _compute_hash(self, text):
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _append_log(self, text):
        buf = self.log_view.get_buffer()
        end_iter = buf.get_end_iter()
        buf.insert(end_iter, text + "\n")
        mark = buf.create_mark(None, buf.get_end_iter(), False)
        self.log_view.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)

    def _fetch_catalog_async(self, is_auto=False):
        self.status_bar.push(self.status_context, "Mağaza GitHub deposundan güncelleniyor...")
        threading.Thread(target=self._fetch_catalog_worker, args=(is_auto,), daemon=True).start()

    def _fetch_catalog_worker(self, is_auto):
        try:
            req = urllib.request.Request(
                GITHUB_API_APPS_URL,
                headers={
                    "Accept": "application/vnd.github.v3+json",
                    "Cache-Control": "no-cache",
                    "User-Agent": "RaspiApps/1.0"
                }
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw_text = resp.read().decode("utf-8")

            entries = json.loads(raw_text)
            apps = []
            if isinstance(entries, list):
                for item in entries:
                    if item.get("type") == "dir":
                        folder_name = item.get("name", "")
                        if folder_name and not folder_name.startswith("."):
                            apps.append({
                                "id": folder_name,
                                "name": folder_name
                            })

            apps.sort(key=lambda x: x["name"].lower())
            self.descriptions_cache.clear()

            installed_map = self._get_installed_map()
            new_updates = set()
            valid_ids = {a["id"] for a in apps}

            for app_id, saved_hash in installed_map.items():
                if app_id not in valid_ids:
                    continue
                try:
                    encoded_id = urllib.parse.quote(app_id)
                    script_url = f"{REPO_RAW_BASE}/apps/{encoded_id}/install.sh"
                    s_req = urllib.request.Request(script_url, headers={"Cache-Control": "no-cache"})
                    with urllib.request.urlopen(s_req, timeout=8) as s_resp:
                        remote_script = s_resp.read().decode("utf-8")
                    remote_hash = self._compute_hash(remote_script)
                    if saved_hash != remote_hash:
                        new_updates.add(app_id)
                except Exception:
                    pass

            GLib.idle_add(self._update_catalog_ui, apps, new_updates, is_auto)
        except Exception as exc:
            GLib.idle_add(self._append_log, f"Mağaza güncelleme hatası: {exc}")
            GLib.idle_add(self._update_status_only, "GitHub deposuna erişilemedi.")

    def _update_status_only(self, message):
        self.status_bar.push(self.status_context, message)

    def _update_catalog_ui(self, apps, new_updates, is_auto):
        self.apps_data = apps
        self.updates_available = new_updates
        self._populate_list()
        if self.selected_app_id:
            self._on_selection_changed(self.app_tree.get_selection())

        if self.updates_available:
            guncel_listesi = ", ".join(sorted(self.updates_available))
            bilgi = f"Mağaza güncellendi. Güncelleme mevcut: {guncel_listesi}"
        else:
            bilgi = f"Mağaza güncellendi. Toplam {len(self.apps_data)} uygulama mevcut."

        self.status_bar.push(self.status_context, bilgi)
        self._append_log(bilgi)

    def _populate_list(self):
        query = self.search_entry.get_text().strip().lower()
        installed_map = self._get_installed_map()
        prev_selected = self.selected_app_id

        self.app_store.clear()
        select_path = None

        for app in self.apps_data:
            app_id = app["id"]
            name = app["name"]
            cached_desc = self.descriptions_cache.get(app_id, "")
            searchable = f"{name} {cached_desc}".lower()

            if query and query not in searchable:
                continue

            if app_id in self.updates_available:
                status_text = "Güncelleme Mevcut"
            elif app_id in installed_map:
                status_text = "Kurulu"
            else:
                status_text = "Kurulu Değil"

            tree_iter = self.app_store.append([app_id, name, status_text])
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
            self.update_btn.set_sensitive(False)
            self.uninstall_btn.set_sensitive(False)
            return

        app_id = model[tree_iter][0]
        self.selected_app_id = app_id
        installed_map = self._get_installed_map()
        installed = app_id in installed_map
        has_update = app_id in self.updates_available

        if has_update:
            durum_metni = "Güncelleme Mevcut"
        elif installed:
            durum_metni = "Kurulu"
        else:
            durum_metni = "Kurulu Değil"

        self.detail_title.set_markup(f"<b>{GLib.markup_escape_text(app_id)}</b>")
        self.detail_meta.set_text(f"Durum: {durum_metni}")

        if not self.is_busy:
            self.install_btn.set_sensitive(not installed)
            self.update_btn.set_sensitive(has_update)
            self.uninstall_btn.set_sensitive(installed)

        if app_id in self.descriptions_cache:
            self.desc_view.get_buffer().set_text(self.descriptions_cache[app_id])
        else:
            self.desc_view.get_buffer().set_text("Açıklama GitHub deposundan yükleniyor...")
            threading.Thread(target=self._fetch_description_worker, args=(app_id,), daemon=True).start()

    def _fetch_description_worker(self, app_id):
        encoded_id = urllib.parse.quote(app_id)
        desc_url = f"{REPO_RAW_BASE}/apps/{encoded_id}/description"
        try:
            req = urllib.request.Request(desc_url, headers={"Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                text = resp.read().decode("utf-8").strip()
        except Exception:
            text = "Bu uygulama için açıklama dosyası bulunamadı."

        self.descriptions_cache[app_id] = text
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

    def _run_app_script(self, script_name, is_update=False):
        if self.is_busy or not self.selected_app_id:
            return

        app_id = self.selected_app_id
        self.is_busy = True
        self.install_btn.set_sensitive(False)
        self.update_btn.set_sensitive(False)
        self.uninstall_btn.set_sensitive(False)

        if is_update:
            action_label = "Güncelleme"
        elif script_name == "install.sh":
            action_label = "Kurulum"
        else:
            action_label = "Kaldırma"

        self._append_log(f"--- {app_id} için {action_label} işlemi başlatılıyor ---")
        self.status_bar.push(self.status_context, f"{app_id}: {action_label} devam ediyor...")

        threading.Thread(target=self._script_worker, args=(app_id, script_name), daemon=True).start()

    def _script_worker(self, app_id, script_name):
        encoded_id = urllib.parse.quote(app_id)
        script_url = f"{REPO_RAW_BASE}/apps/{encoded_id}/{script_name}"
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in app_id)
        tmp_script = f"/tmp/raspiapps_{safe_name}_{script_name}"

        try:
            req = urllib.request.Request(script_url, headers={"Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                script_content = resp.read().decode("utf-8")

            script_hash = self._compute_hash(script_content)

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
            GLib.idle_add(self._on_script_finished, app_id, script_name, success, return_code, script_hash)
        except Exception as exc:
            GLib.idle_add(self._append_log, f"İşlem hatası ({script_name}): {exc}")
            GLib.idle_add(self._on_script_finished, app_id, script_name, False, -1, "")

    def _on_script_finished(self, app_id, script_name, success, return_code, script_hash):
        self.is_busy = False
        if success:
            self._set_app_installed(app_id, script_name == "install.sh", script_hash)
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
