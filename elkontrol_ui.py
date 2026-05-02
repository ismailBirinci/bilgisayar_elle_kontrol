import os
import json
import subprocess
import tkinter as tk
from tkinter import ttk, colorchooser, messagebox

CONFIG_FILE = "config.json"
CONTROLLER_SCRIPT = "hand_controller.py"

def load_config():
    if not os.path.exists(CONFIG_FILE):
        return {
            "theme": {
                "bg_color": "#1A1A2E",
                "fg_color": "#E0E0FF",
                "btn_bg_color": "#4A4AFF",
                "btn_fg_color": "#FFFFFF",
                "close_btn_bg": "#FF6666",
                "close_btn_fg": "#FFFFFF"
            },
            "timers": {
                "click_hold": 0.6,
                "close_hold": 2.0,
                "fist_hold": 0.4
            },
            "ring_colors": {
                "click_color": "#22CCFF",
                "close_color": "#FF2222",
                "fist_color": "#22FF22"
            },
            "menu_items": [
                {
                    "type": "folder",
                    "name": "Sık Kullanılanlar",
                    "items": [
                        {"type": "link", "name": "Google", "url": "https://www.google.com"}
                    ]
                }
            ]
        }
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        # Eski yapıyı yeni `type` mantığına dönrüşütrme ihtimaline karşı:
        cfg = json.load(f)
        
        # Eğer timers ayarları eski json dosyasında yoksa varsayılanları koy
        if "timers" not in cfg:
            cfg["timers"] = {
                "click_hold": 0.6,
                "close_hold": 2.0,
                "fist_hold": 0.4
            }
            
        if "ring_colors" not in cfg:
            cfg["ring_colors"] = {
                "click_color": "#22CCFF",
                "close_color": "#FF2222",
                "fist_color": "#22FF22"
            }
            
        for i, item in enumerate(cfg.get("menu_items", [])):
            if "type" not in item:
                cfg["menu_items"][i]["type"] = "link"
        return cfg

def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=4, ensure_ascii=False)

class ElKontrolApp:
    def __init__(self, root):
        self.root = root
        self.root.title("El Kontrol 1.1 - Profesyonel Sürüm")
        self.root.geometry("750x550")
        
        # Daha modern bir TTK teması seç
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
            
        style.configure("TButton", font=("Segoe UI", 11), padding=6)
        style.configure("TLabel", font=("Segoe UI", 11))
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 11, "bold"))
        style.configure("Title.TLabel", font=("Segoe UI", 24, "bold"))

        self.config = load_config()
        self.process = None

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.frame_main = ttk.Frame(self.notebook, padding=20)
        self.frame_settings = ttk.Frame(self.notebook, padding=20)
        self.frame_timers = ttk.Frame(self.notebook, padding=20)

        self.notebook.add(self.frame_main, text=" Ana Kontrol ")
        self.notebook.add(self.frame_settings, text=" Menü ve Tema Ayarları ")
        self.notebook.add(self.frame_timers, text=" Hassasiyet ve Süreler ")

        self.setup_main_frame()
        self.setup_settings_frame()
        self.setup_timers_frame()

    def setup_main_frame(self):
        lbl_info = ttk.Label(self.frame_main, text="El Kontrol", style="Title.TLabel")
        lbl_info.pack(pady=(30, 10))
        
        ttk.Label(self.frame_main, text="Sürüm 1.1", font=("Segoe UI", 12, "italic")).pack()

        self.lbl_status = tk.Label(self.frame_main, text="• Durum: Çalışmıyor", font=("Segoe UI", 14, "bold"), fg="#FF4444")
        self.lbl_status.pack(pady=30)

        btn_start = tk.Button(self.frame_main, text="▶ Sistemi Başlat", font=("Segoe UI", 14, "bold"), 
                              bg="#28a745", fg="white", width=20, cursor="hand2",
                              command=self.start_controller, relief="flat", pady=10)
        btn_start.pack(pady=10)

        btn_stop = tk.Button(self.frame_main, text="⏹ Sistemi Durdur", font=("Segoe UI", 14, "bold"), 
                             bg="#dc3545", fg="white", width=20, cursor="hand2",
                             command=self.stop_controller, relief="flat", pady=10)
        btn_stop.pack(pady=10)

    def start_controller(self):
        if self.process is None or self.process.poll() is not None:
            try:
                self.process = subprocess.Popen(["python", CONTROLLER_SCRIPT])
                self.lbl_status.config(text="• Durum: Çalışıyor (Kamera Aktif)", fg="#28a745")
            except Exception as e:
                messagebox.showerror("Hata", f"Uygulama başlatılamadı:\n{e}")
        else:
            messagebox.showinfo("Bilgi", "Uygulama zaten çalışıyor.")

    def stop_controller(self):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            self.process = None
            self.lbl_status.config(text="• Durum: Çalışmıyor", fg="#FF4444")

    def setup_timers_frame(self):
        ttk.Label(self.frame_timers, text="Hareket Bekleme Süreleri", style="Title.TLabel").pack(pady=(10, 20))
        
        ttk.Label(self.frame_timers, text="Bu ekrandan el hareketlerinin bilgisayarda ne kadar sürede algılanıp tetikleneceğini ayarlayabilirsiniz.", 
                  font=("Segoe UI", 10, "italic")).pack(pady=(0, 20))

        timers = self.config.get("timers", {})
        
        self.var_click = tk.DoubleVar(value=timers.get("click_hold", 0.6))
        self.var_close = tk.DoubleVar(value=timers.get("close_hold", 2.0))
        self.var_fist = tk.DoubleVar(value=timers.get("fist_hold", 0.4))
        
        def create_slider(parent, label_text, variable, min_val, max_val):
            frame = ttk.Frame(parent)
            frame.pack(fill="x", padx=40, pady=15)
            
            lbl = ttk.Label(frame, text=label_text, width=30, font=("Segoe UI", 11, "bold"))
            lbl.pack(side="left")
            
            val_lbl = ttk.Label(frame, text=f"{variable.get():.1f} sn", width=8, font=("Segoe UI", 11))
            val_lbl.pack(side="right")
            
            def on_change(val):
                val_lbl.config(text=f"{float(val):.1f} sn")
                
            slider = ttk.Scale(frame, from_=min_val, to=max_val, orient="horizontal", variable=variable, command=on_change)
            slider.pack(side="left", fill="x", expand=True, padx=10)
            
            def snap(event):
                val = round(variable.get(), 1)
                variable.set(val)
                on_change(val)
            slider.bind("<ButtonRelease-1>", snap)

        create_slider(self.frame_timers, "Sol Tık Bekleme Süresi:", self.var_click, 0.1, 3.0)
        create_slider(self.frame_timers, "Pencere Kapatma Süresi:", self.var_close, 0.1, 4.0)
        create_slider(self.frame_timers, "Yumruk (Menü) Süresi:", self.var_fist, 0.1, 3.0)
        
        # Renk seciciler
        frame_colors = ttk.LabelFrame(self.frame_timers, text="İşlem Bar (Halka) Renkleri", padding=10)
        frame_colors.pack(fill="x", padx=40, pady=10)
        
        colors = self.config.get("ring_colors", {})
        self.timer_color_vars = {}
        
        for row_idx, (key, name, default_color) in enumerate([
            ("click_color", "Sol Tık Rengi:", "#22CCFF"),
            ("close_color", "Pencere Kapatma Rengi:", "#FF2222"),
            ("fist_color", "Yumruk (Menü) Rengi:", "#22FF22")
        ]):
            ttk.Label(frame_colors, text=name).grid(row=row_idx, column=0, sticky="w", pady=5)
            var = tk.StringVar(value=colors.get(key, default_color))
            self.timer_color_vars[key] = var
            
            bg_col = var.get()
            lbl_color = tk.Label(frame_colors, textvariable=var, width=10, bg=bg_col, relief="solid", bd=1)
            h = bg_col.lstrip('#') if bg_col.startswith('#') else "FFFFFF"
            if len(h) == 6:
                bg_lum = 0.299*int(h[0:2], 16) + 0.587*int(h[2:4], 16) + 0.114*int(h[4:6], 16)
                lbl_color.config(fg="black" if bg_lum > 128 else "white")
                
            lbl_color.grid(row=row_idx, column=1, padx=10, pady=5)
            ttk.Button(frame_colors, text="Renk Seç", command=lambda k=key, l=lbl_color: self.pick_timer_color(k, l)).grid(row=row_idx, column=2, padx=5, pady=5)
        
        btn_save = tk.Button(self.frame_timers, text="💾 Süreleri ve Renkleri Kaydet", font=("Segoe UI", 12, "bold"), 
                             bg="#2196F3", fg="white", cursor="hand2",
                             command=self.save_timers_config, relief="flat", pady=8, width=32)
        btn_save.pack(pady=20)

    def pick_timer_color(self, key, label):
        color_code = colorchooser.askcolor(title="Renk Seç", initialcolor=self.timer_color_vars[key].get())[1]
        if color_code:
            self.timer_color_vars[key].set(color_code)
            label.config(bg=color_code)
            h = color_code.lstrip('#')
            bg_lum = 0.299*int(h[0:2], 16) + 0.587*int(h[2:4], 16) + 0.114*int(h[4:6], 16)
            label.config(fg="black" if bg_lum > 128 else "white")
            self._save_timers_silent()  # Renk seçilir seçilmez sessizce kaydet

    def _save_timers_silent(self):
        if "timers" not in self.config:
            self.config["timers"] = {}
        self.config["timers"]["click_hold"] = round(self.var_click.get(), 1)
        self.config["timers"]["close_hold"] = round(self.var_close.get(), 1)
        self.config["timers"]["fist_hold"] = round(self.var_fist.get(), 1)
        
        if "ring_colors" not in self.config:
            self.config["ring_colors"] = {}
        for k, v in self.timer_color_vars.items():
            self.config["ring_colors"][k] = v.get()
        save_config(self.config)

    def save_timers_config(self):
        self._save_timers_silent()
        messagebox.showinfo("Başarılı", "Süre ve Renk ayarları başarıyla kaydedildi! Değişikliklerin etkili olması için sistemi durdurup tekrar başlatın.")

    def on_closing(self):
        self.stop_controller()
        self.root.destroy()

    def setup_settings_frame(self):
        # Sol taraf: Tema
        frame_theme = ttk.LabelFrame(self.frame_settings, text="Yumruk Menü Tema Ayarları", padding=15)
        frame_theme.pack(side="left", fill="both", expand=True, padx=(0, 10))

        self.color_vars = {}
        row = 0
        for key, name in [
            ("bg_color", "Arka Plan:"),
            ("fg_color", "Metin Rengi:"),
            ("btn_bg_color", "Buton Rengi:"),
            ("btn_fg_color", "Buton Yazısı:"),
            ("close_btn_bg", "Kapatma Butonu:"),
            ("close_btn_fg", "Kapatma Yazısı:"),
        ]:
            ttk.Label(frame_theme, text=name).grid(row=row, column=0, sticky="w", pady=8)
            var = tk.StringVar(value=self.config["theme"].get(key, "#FFFFFF"))
            self.color_vars[key] = var
            # Colored label preview
            lbl_color = tk.Label(frame_theme, textvariable=var, width=12, bg=var.get(), relief="solid", bd=1)
            lbl_color.grid(row=row, column=1, padx=10, pady=8)
            ttk.Button(frame_theme, text="Renk Seç", command=lambda k=key, l=lbl_color: self.pick_color(k, l)).grid(row=row, column=2, padx=5, pady=8)
            row += 1

        ttk.Button(frame_theme, text="💾 Temayı Kaydet", command=self.save_theme_config).grid(row=row, column=0, columnspan=3, pady=25, ipady=5)

        # Sağ taraf: Klasör ve Link Ağacı
        frame_items = ttk.LabelFrame(self.frame_settings, text="Menü Tasarımı (Klasörler ve Linkler)", padding=10)
        frame_items.pack(side="right", fill="both", expand=True)

        # Treeview (Kategori ağacı tablosu)
        self.tree = ttk.Treeview(frame_items, columns=("URL",), show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="İsim (Öğe)")
        self.tree.heading("URL", text="Web Bağlantısı / URL")
        self.tree.column("#0", width=150, stretch=True)
        self.tree.column("URL", width=150, stretch=True)
        self.tree.pack(fill="both", expand=True, pady=5)
        
        # Scrollbar eklentisi
        scrollbar = ttk.Scrollbar(self.tree, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        
        self.refresh_tree()

        # Alt Butonlar
        f_tree_btns = ttk.Frame(frame_items)
        f_tree_btns.pack(fill="x", pady=5)
        
        ttk.Button(f_tree_btns, text="📁 Klasör Ekle", command=self.add_folder).pack(side="left", padx=2)
        ttk.Button(f_tree_btns, text="🌐 Link Ekle", command=self.add_link).pack(side="left", padx=2)
        ttk.Button(f_tree_btns, text="🗑 Sil", command=self.del_item).pack(side="right", padx=2)
        
        # Sıralama Butonları
        f_sort_btns = ttk.Frame(frame_items)
        f_sort_btns.pack(fill="x", pady=5)
        ttk.Button(f_sort_btns, text="⬆ Yukarı Taşı", command=self.move_up).pack(side="left", padx=2, expand=True, fill="x")
        ttk.Button(f_sort_btns, text="⬇ Aşağı Taşı", command=self.move_down).pack(side="right", padx=2, expand=True, fill="x")

    def pick_color(self, key, label):
        color_code = colorchooser.askcolor(title="Renk Seç", initialcolor=self.color_vars[key].get())[1]
        if color_code:
            self.color_vars[key].set(color_code)
            label.config(bg=color_code)
            h = color_code.lstrip('#')
            bg_lum = 0.299*int(h[0:2], 16) + 0.587*int(h[2:4], 16) + 0.114*int(h[4:6], 16)
            label.config(fg="black" if bg_lum > 128 else "white")

    def save_theme_config(self):
        for k, v in self.color_vars.items():
            self.config["theme"][k] = v.get()
        save_config(self.config)
        messagebox.showinfo("Başarılı", "Tema başarıyla güncellendi!")

    def _sync_config_from_tree(self):
        new_items = []
        for i, root_id in enumerate(self.tree.get_children()):
            props = self.tree.item(root_id, "tags")
            text  = self.tree.item(root_id, "text")
            vals  = self.tree.item(root_id, "values")
            
            if "folder" in props:
                folder_data = {"type": "folder", "name": text, "items": []}
                for child_id in self.tree.get_children(root_id):
                    c_text = self.tree.item(child_id, "text")
                    c_vals = self.tree.item(child_id, "values")
                    folder_data["items"].append({
                        "type": "link", "name": c_text, "url": c_vals[0] if c_vals else "", "action": "browser"
                    })
                new_items.append(folder_data)
            else:
                new_items.append({
                    "type": "link", "name": text, "url": vals[0] if vals else "", "action": "browser"
                })
        self.config["menu_items"] = new_items
        save_config(self.config)

    def refresh_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        for child in self.config.get("menu_items", []):
            if child.get("type") == "folder":
                f_id = self.tree.insert("", tk.END, text=child["name"], values=("---",), tags=("folder",), open=True)
                for l in child.get("items", []):
                    self.tree.insert(f_id, tk.END, text=l["name"], values=(l.get("url", ""),), tags=("link",))
            else:
                self.tree.insert("", tk.END, text=child["name"], values=(child.get("url", ""),), tags=("link",))

    def add_folder(self):
        top = tk.Toplevel(self.root)
        top.title("Yeni Klasör Ekle")
        top.geometry("300x120")
        top.resizable(False, False)

        ttk.Label(top, text="Klasör Adı:").pack(pady=5)
        entry_name = ttk.Entry(top, width=30)
        entry_name.pack(pady=5)
        
        def save():
            name = entry_name.get().strip()
            if name:
                self.tree.insert("", tk.END, text=name, values=("---",), tags=("folder",))
                self._sync_config_from_tree()
                top.destroy()
            else:
                messagebox.showwarning("Uyarı", "Grup adı boş olamaz.")
                
        ttk.Button(top, text="Oluştur", command=save).pack(pady=5)

    def add_link(self):
        sel = self.tree.focus()
        parent_id = ""
        # Eger bir klasör secili ise onun icine at, link seciliyse de onun ana dizinine at (veya root'a eklensin)
        if sel:
            tags = self.tree.item(sel, "tags")
            if "folder" in tags:
                parent_id = sel
            else:
                parent_id = self.tree.parent(sel)
        
        top = tk.Toplevel(self.root)
        top.title("Yeni Link Ekle")
        top.geometry("350x180")
        top.resizable(False, False)

        ttk.Label(top, text="Açıklama Adı:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
        entry_name = ttk.Entry(top, width=25)
        entry_name.grid(row=0, column=1, pady=10)

        ttk.Label(top, text="URL (Site):").grid(row=1, column=0, padx=10, pady=5, sticky="e")
        entry_url = ttk.Entry(top, width=25)
        entry_url.grid(row=1, column=1, pady=5)
        
        def save():
            name = entry_name.get().strip()
            url = entry_url.get().strip()
            if name and url:
                if not url.startswith("http"): url = "https://" + url
                self.tree.insert(parent_id, tk.END, text=name, values=(url,), tags=("link",))
                self.tree.item(parent_id, open=True) if parent_id else None
                self._sync_config_from_tree()
                top.destroy()
            else:
                messagebox.showwarning("Eksik", "Ad ve URL boş bırakılamaz.")
                
        ttk.Button(top, text="Ekle", command=save).grid(row=2, column=0, columnspan=2, pady=15)

    def del_item(self):
        sel = self.tree.focus()
        if sel:
            self.tree.delete(sel)
            self._sync_config_from_tree()

    def move_up(self):
        sel = self.tree.focus()
        if sel:
            idx = self.tree.index(sel)
            if idx > 0:
                parent = self.tree.parent(sel)
                self.tree.move(sel, parent, idx - 1)
                self._sync_config_from_tree()

    def move_down(self):
        sel = self.tree.focus()
        if sel:
            idx = self.tree.index(sel)
            parent = self.tree.parent(sel)
            child_count = len(self.tree.get_children(parent))
            if idx < child_count - 1:
                self.tree.move(sel, parent, idx + 1)
                self._sync_config_from_tree()

if __name__ == "__main__":
    root = tk.Tk()
    app = ElKontrolApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
