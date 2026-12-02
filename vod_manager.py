import vod_addons
import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
import subprocess
import threading
import hashlib
import shutil
import json
import os
import urllib.request

HOME = os.path.expanduser("~")
CONFIG_FILE = os.path.join(HOME, ".vod_config.json")
XTREAM_SCRIPT = os.path.join(HOME, "xtream_server.py")
XTREAM_LOG = os.path.join(HOME, "xtream.log")
MEDIA_DIR = os.path.join(HOME, "media")
POSTER_DIR = os.path.join(MEDIA_DIR, ".posters")
VALID_EXTS = (".mp4", ".mkv", ".avi", ".mov", ".ts", ".webm")

class VODControlPanel:
    def __init__(self, root):
        self.root = root
        self.root.title("Linux Home VOD & IPTV Control Panel v20.0")
        self.root.geometry("940x760")
        self.root.configure(bg="#0f172a")
        self.cfg = self.load_config()

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#0f172a")
        style.configure("Card.TFrame", background="#1e293b", relief="solid", borderwidth=1)
        style.configure("TLabel", background="#1e293b", foreground="#f8fafc", font=("Sans", 10))
        style.configure("Header.TLabel", background="#0f172a", foreground="#ffffff", font=("Sans", 16, "bold"))
        style.configure("Sub.TLabel", background="#0f172a", foreground="#94a3b8", font=("Sans", 9))
        style.configure("Title.TLabel", background="#1e293b", foreground="#38bdf8", font=("Sans", 11, "bold"))
        style.configure("TButton", background="#334155", foreground="#f8fafc", font=("Sans", 8, "bold"), padding=(5, 3), borderwidth=0)
        style.configure("Success.TButton", background="#15803d", foreground="#ffffff", font=("Sans", 8, "bold"), padding=(5, 3), borderwidth=0)
        style.map("Success.TButton", background=[("active", "#16a34a")])
        style.configure("Danger.TButton", background="#b91c1c", foreground="#ffffff", font=("Sans", 8, "bold"), padding=(5, 3), borderwidth=0)
        style.map("Danger.TButton", background=[("active", "#dc2626")])
        style.configure("Accent.TButton", background="#0369a1", foreground="#ffffff", font=("Sans", 8, "bold"), padding=(5, 3), borderwidth=0)
        style.map("Accent.TButton", background=[("active", "#0284c7")])
        style.configure("TNotebook.Tab", padding=(14, 7), font=("Sans", 9, "bold"), background="#1e293b", foreground="#94a3b8")
        style.map("TNotebook.Tab", background=[("selected", "#0f172a")], foreground=[("selected", "#38bdf8")])
        style.configure("Treeview", rowheight=28, font=("Sans", 9), background="#0f172a", fieldbackground="#0f172a", foreground="#f8fafc")
        style.configure("Treeview.Heading", font=("Sans", 9, "bold"), background="#1e293b", foreground="#38bdf8", padding=(4, 5))
        style.map("TButton", background=[("active", "#2563eb"), ("pressed", "#1d4ed8")], foreground=[("active", "#ffffff")])
        style.configure("TNotebook", background="#0f172a", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1e293b", foreground="#cbd5e1", padding=(12, 6), font=("Sans", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#2563eb")], foreground=[("selected", "#ffffff")])
        style.configure("Treeview", background="#020617", foreground="#f8fafc", fieldbackground="#020617", rowheight=24)
        style.configure("Treeview.Heading", background="#1e293b", foreground="#38bdf8", font=("Sans", 9, "bold"))

        header_frame = ttk.Frame(root)
        header_frame.pack(fill="x", padx=16, pady=(12, 6))
        ttk.Label(header_frame, text="Home VOD & IPTV Server Manager v20.0", style="Header.TLabel").pack(anchor="w")
        ttk.Label(header_frame, text="Web Video Downloader • Custom Movie Posters • CPU/RAM Telemetry • Multi-Category Xtream API", style="Sub.TLabel").pack(anchor="w")

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(6, 14))

        self.tab_dash = ttk.Frame(self.notebook)
        self.tab_media = ttk.Frame(self.notebook)
        self.tab_dl = ttk.Frame(self.notebook)
        self.tab_clients = ttk.Frame(self.notebook)
        self.tab_settings = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_dash, text="  Dashboard  ")
        self.notebook.add(self.tab_media, text="  Media Library  ")
        self.notebook.add(self.tab_dl, text="  URL Downloader  ")
        self.notebook.add(self.tab_clients, text="  Active Devices  ")
        self.notebook.add(self.tab_settings, text="  Settings & Boot  ")

        self.tab_dash = vod_addons.make_tab_scrollable(self.tab_dash)
        self.tab_media = vod_addons.make_tab_scrollable(self.tab_media)
        self.tab_dl = vod_addons.make_tab_scrollable(self.tab_dl)
        self.tab_clients = vod_addons.make_tab_scrollable(self.tab_clients)
        self.tab_settings = vod_addons.make_tab_scrollable(self.tab_settings)

        self.build_dashboard_tab()
        vod_addons.build_tailscale_card(self.tab_dash, self)
        vod_addons.build_pro_media_tab(self.tab_media, self)
        vod_addons.attach_studio_chrome(self)
        vod_addons.start_mobile_admin_dashboard(self.log)
        def show_toast(msg):
            t = tk.Label(self.root, text=f"  {msg}  ", bg="#0284c7", fg="#ffffff", font=("Sans", 9, "bold"), pady=6, padx=10)
            t.place(relx=0.98, rely=0.95, anchor="se")
            self.root.after(2800, t.destroy)
        self.show_toast = show_toast
        for idx_t in range(5):
            self.root.bind(f"<Alt-Key-{idx_t + 1}>", lambda e, i=idx_t: self.notebook.select(i))
        self.root.bind("<F5>", lambda e: (self.populate_media_tree(), self.show_toast("Library Refreshed")))
        self.root.bind("<Control-f>", lambda e: (self.notebook.select(self.tab_media), self.show_toast("Search Ready")))
        vod_addons.build_pro_downloader_tab(self.tab_dl, self.log, self.populate_media_tree, self.generate_thumbnails)
        vod_addons.build_pro_clients_tab(self.tab_clients, self.log)
        vod_addons.build_pro_settings_tab(self.tab_settings, self)

        self.log("VOD Manager v20.0 initialized.")
        self.update_conn_banner()
        self.auto_refresh_loop()
        vod_addons.start_folder_watcher(self.log, lambda: self.root.after(0, self.populate_media_tree))
        vod_addons.start_watch_pipeline_bg(self.log, lambda: self.root.after(0, self.populate_media_tree))
        vod_addons.start_watchdog(XTREAM_SCRIPT, XTREAM_LOG, self.log)

    def build_dashboard_tab(self):
        status_card = ttk.Frame(self.tab_dash, style="Card.TFrame", padding=12)
        status_card.pack(fill="x", pady=(10, 6))
        ttk.Label(status_card, text="Live System Telemetry & Status", style="Title.TLabel").grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, 8))

        self.ips = self.get_all_ips()
        default_ip = self.cfg.get("ip") if self.cfg.get("ip") in self.ips else self.ips
        self.ip_var = tk.StringVar(value=default_ip)
        self.nginx_var = tk.StringVar(value="Checking...")
        self.xtream_var = tk.StringVar(value="Checking...")
        self.media_count_var = tk.StringVar(value="0 files")
        self.disk_var = tk.StringVar(value="...")
        self.sysload_var = tk.StringVar(value="...")

        ttk.Label(status_card, text="LAN IP:").grid(row=1, column=0, sticky="w", padx=(0, 4))
        self.ip_combo = ttk.Combobox(status_card, textvariable=self.ip_var, values=self.ips, width=15, state="readonly")
        self.ip_combo.grid(row=1, column=1, sticky="w", padx=(0, 18))
        self.ip_combo.bind("<<ComboboxSelected>>", lambda e: self.on_ip_change())

        ttk.Label(status_card, text="Media:").grid(row=1, column=2, sticky="w", padx=(0, 4))
        ttk.Label(status_card, textvariable=self.media_count_var, font=("Monospace", 10, "bold")).grid(row=1, column=3, sticky="w", padx=(0, 18))

        ttk.Label(status_card, text="Free Disk:").grid(row=1, column=4, sticky="w", padx=(0, 4))
        ttk.Label(status_card, textvariable=self.disk_var, font=("Monospace", 10, "bold")).grid(row=1, column=5, sticky="w")

        ttk.Label(status_card, text="Nginx (80):").grid(row=2, column=0, sticky="w", padx=(0, 4), pady=(8, 0))
        self.nginx_lbl = ttk.Label(status_card, textvariable=self.nginx_var, font=("Sans", 10, "bold"))
        self.nginx_lbl.grid(row=2, column=1, sticky="w", padx=(0, 18), pady=(8, 0))

        ttk.Label(status_card, text="Xtream (8080):").grid(row=2, column=2, sticky="w", padx=(0, 4), pady=(8, 0))
        self.xtream_lbl = ttk.Label(status_card, textvariable=self.xtream_var, font=("Sans", 10, "bold"))
        self.xtream_lbl.grid(row=2, column=3, sticky="w", padx=(0, 18), pady=(8, 0))

        ttk.Label(status_card, text="CPU / RAM:").grid(row=2, column=4, sticky="w", padx=(0, 4), pady=(8, 0))
        ttk.Label(status_card, textvariable=self.sysload_var, font=("Monospace", 10, "bold")).grid(row=2, column=5, sticky="w", pady=(8, 0))

        conn_card = ttk.Frame(self.tab_dash, style="Card.TFrame", padding=12)
        conn_card.pack(fill="x", pady=6)
        conn_top = ttk.Frame(conn_card, style="Card.TFrame")
        conn_top.pack(fill="x")
        ttk.Label(conn_top, text="IPTV App Login Details (Xtream Codes API)", style="Title.TLabel").pack(side="left")
        ttk.Button(conn_top, text="📋 Copy M3U URL", command=self.copy_m3u).pack(side="right", padx=(4, 0))
        ttk.Button(conn_top, text="📱 QR Code", command=lambda: vod_addons.show_qr_popup(self.root, self.ip_var.get(), self.user_var.get(), self.pass_var.get())).pack(side="right", padx=(4, 0))
        ttk.Button(conn_top, text="📋 Copy Server URL", command=self.copy_url).pack(side="right")

        self.conn_info_var = tk.StringVar()
        ttk.Label(conn_card, textvariable=self.conn_info_var, font=("Monospace", 9)).pack(anchor="w", pady=(4, 0))

        ctrl_card = ttk.Frame(self.tab_dash, style="Card.TFrame", padding=12)
        ctrl_card.pack(fill="x", pady=6)

        ctrl_hdr = ttk.Frame(ctrl_card, style="Card.TFrame")
        ctrl_hdr.pack(fill="x", pady=(0, 8))
        ttk.Label(ctrl_hdr, text="⚡ Quick Daily Actions", style="Title.TLabel").pack(side="left")

        primary_btns = [
            ("▶ Start / Restart All", self.start_all, "Success.TButton"),
            ("⏹ Stop Xtream API", self.stop_xtream, "Danger.TButton"),
            ("🔄 Sync Backend & IP", self.sync_ip, "Accent.TButton"),
            ("🌍 Start Web Player", lambda: vod_addons.start_pro_cinema_player(self.ip_var.get(), self.log), "Success.TButton"),
            ("🖼 Auto-Thumbnails", self.generate_thumbnails, "Accent.TButton"),
            ("📡 Live TV Channels", lambda: vod_addons.open_live_channels_editor(self.root, self.log), "Accent.TButton"),
            ("📤 Wi-Fi Uploader", lambda: vod_addons.start_wifi_upload_portal(self.ip_var.get(), self.log, lambda: self.root.after(0, self.populate_media_tree)), "TButton"),
            ("📂 Open Media Folder", self.open_media_folder, "TButton"),
        ]

        prim_grid = ttk.Frame(ctrl_card, style="Card.TFrame")
        prim_grid.pack(fill="x")
        for idx_p, (p_lbl, p_cmd, p_sty) in enumerate(primary_btns):
            ttk.Button(prim_grid, text=p_lbl, command=p_cmd, width=20, style=p_sty).grid(row=idx_p // 4, column=idx_p % 4, padx=3, pady=3, sticky="ew")
        for c_i in range(4):
            prim_grid.columnconfigure(c_i, weight=1)

        adv_drawer = ttk.Frame(ctrl_card, style="Card.TFrame")
        adv_open = {"on": False}

        def toggle_adv_drawer():
            if adv_open["on"]:
                adv_drawer.pack_forget()
                adv_open["on"] = False
                adv_btn.configure(text="▾ Advanced Tools, EPG & Diagnostics (17)")
            else:
                adv_drawer.pack(fill="x", pady=(8, 0))
                adv_open["on"] = True
                adv_btn.configure(text="▴ Hide Advanced Tools")

        adv_btn = ttk.Button(ctrl_hdr, text="▾ Advanced Tools, EPG & Diagnostics (17)", command=toggle_adv_drawer)
        adv_btn.pack(side="right")

        adv_groups = [
            ("📺 EPG & Stream Tools", [
                ("📶 Test Live Streams", lambda: vod_addons.test_live_channels(self.log), "TButton"),
                ("📅 Generate EPG", lambda: vod_addons.generate_xmltv_epg(self.log), "TButton"),
                ("📝 Edit EPG Guide", lambda: vod_addons.open_epg_schedule_editor(self.root, self.log), "TButton"),
                ("📋 Copy EPG URL", self.copy_epg_url, "TButton"),
            ]),
            ("🎬 Media & Network", [
                ("🎬 Convert File to MP4", self.convert_video_dialog, "TButton"),
                ("🔒 Fix Permissions (403)", self.fix_permissions, "TButton"),
                ("📊 Library Stats", lambda: vod_addons.show_library_stats(self.log), "TButton"),
                ("🖧 Enable Wi-Fi Share", lambda: vod_addons.setup_samba_share(self.log), "TButton"),
            ]),
            ("🛠 Diagnostics & System", [
                ("🩺 Run Health Check", self.health_check, "TButton"),
                ("🔌 Change API Port", self.prompt_change_port, "TButton"),
                ("🛡 Open Firewall Ports", lambda: vod_addons.open_firewall_ports(self.log), "TButton"),
                ("⚡ Speed Benchmark", lambda: vod_addons.run_speed_benchmark(self.ip_var.get(), self.log), "TButton"),
                ("📄 Export Diagnostics", lambda: vod_addons.export_diagnostics_report(self.ip_var.get(), self.log), "TButton"),
                ("🧽 Purge Logs", lambda: vod_addons.purge_server_logs(self.log), "TButton"),
                ("☕ Keep PC Awake", lambda: vod_addons.toggle_prevent_sleep(self.log), "TButton"),
                ("🖥 Desktop Icon", lambda: vod_addons.create_desktop_shortcut(self.log), "TButton"),
                ("🔽 Minimize Window", self.root.iconify, "TButton"),
            ]),
        ]

        for grp_title, items in adv_groups:
            grp_box = ttk.Frame(adv_drawer, style="Card.TFrame")
            grp_box.pack(fill="x", pady=(4, 4))
            ttk.Label(grp_box, text=grp_title, font=("DejaVu Sans", 8, "bold"), foreground="#93c5fd").pack(anchor="w", pady=(0, 3))
            btn_row_g = ttk.Frame(grp_box, style="Card.TFrame")
            btn_row_g.pack(fill="x")
            for idx_b, (b_lbl, b_cmd, b_sty) in enumerate(items):
                ttk.Button(btn_row_g, text=b_lbl, command=b_cmd, width=20, style=b_sty).grid(row=idx_b // 4, column=idx_b % 4, padx=3, pady=2, sticky="ew")
            for c_i in range(4):
                btn_row_g.columnconfigure(c_i, weight=1)

        log_card = ttk.Frame(self.tab_dash, style="Card.TFrame", padding=12)
        log_card.pack(fill="both", expand=True, pady=(6, 0))
        log_header = ttk.Frame(log_card, style="Card.TFrame")
        log_header.pack(fill="x", pady=(0, 6))
        ttk.Label(log_header, text="Activity Console & Server Logs", style="Title.TLabel").pack(side="left")
        ttk.Button(log_header, text="Clear Console", command=self.clear_console).pack(side="right", padx=(4, 0))
        ttk.Button(log_header, text="Load xtream.log", command=self.load_xtream_log).pack(side="right")

        self.log_box = scrolledtext.ScrolledText(log_card, height=11, bg="#020617", fg="#e2e8f0", font=("Monospace", 9), relief="flat")
        self.log_box.pack(fill="both", expand=True)

    def build_media_tab(self):
        top_bar = ttk.Frame(self.tab_media, style="Card.TFrame", padding=12)
        top_bar.pack(fill="x", pady=(10, 6))

        search_row = ttk.Frame(top_bar, style="Card.TFrame")
        search_row.pack(fill="x", pady=(0, 8))
        ttk.Label(search_row, text="Media Library Controls", style="Title.TLabel").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.populate_media_tree())
        ttk.Entry(search_row, textvariable=self.search_var, width=26).pack(side="right", padx=(6, 0))
        ttk.Label(search_row, text="🔍 Search:", style="TLabel").pack(side="right")

        m_grid = ttk.Frame(top_bar, style="Card.TFrame")
        m_grid.pack(fill="x")
        m_btns = [
            ("↻ Refresh List", self.populate_media_tree),
            ("▶ Play Video", self.play_selected_media),
            ("🖼 Set Poster", self.set_custom_poster),
            ("🌐 Online Posters", lambda: vod_addons.fetch_online_posters(self.log, self.populate_media_tree)),
            ("💬 Add .SRT", lambda: vod_addons.attach_srt_subtitle(self.media_tree, self.log)),
            ("✨ Auto-Organize", lambda: vod_addons.smart_organize_media(self.log, self.populate_media_tree)),
            ("📦 Batch MP4", self.batch_convert_folder),
            ("💾 Link USB Drive", lambda: vod_addons.link_external_folder(self.log, self.populate_media_tree)),
            ("🔍 Find Duplicates", lambda: vod_addons.find_and_clean_duplicates(self.log, self.populate_media_tree)),
            ("🧹 Clean Posters", lambda: vod_addons.clean_orphan_posters(self.log, self.populate_media_tree)),
            ("🗑 Delete File", self.delete_selected_media),
        ]
        for idx, (lbl, cmd) in enumerate(m_btns):
            ttk.Button(m_grid, text=lbl, command=cmd).grid(row=idx // 4, column=idx % 4, padx=2, pady=2, sticky="ew")
        for c in range(4):
            m_grid.columnconfigure(c, weight=1)

        tree_frame = ttk.Frame(self.tab_media, style="Card.TFrame", padding=10)
        tree_frame.pack(fill="both", expand=True, pady=(0, 6))
        cols = ("category", "filename", "thumb", "size")
        self.media_tree = ttk.Treeview(tree_frame, columns=cols, show="headings")
        self.media_tree.heading("category", text="IPTV Category")
        self.media_tree.heading("filename", text="File Path")
        self.media_tree.heading("thumb", text="Poster")
        self.media_tree.heading("size", text="Size (MB)")
        self.media_tree.column("category", width=150)
        self.media_tree.column("filename", width=480)
        self.media_tree.column("thumb", width=80, anchor="center")
        self.media_tree.column("size", width=90, anchor="e")
        self.media_tree.pack(fill="both", expand=True)

        tip_lbl = ttk.Label(self.tab_media, text="Select any video and click 'Set Poster' to assign a custom movie cover (.jpg/.png).", style="Sub.TLabel")
        tip_lbl.pack(anchor="w", pady=(2, 0))

    def build_downloader_tab(self):
        dl_card = ttk.Frame(self.tab_dl, style="Card.TFrame", padding=14)
        dl_card.pack(fill="x", pady=(10, 8))
        ttk.Label(dl_card, text="Download Web / YouTube Video Directly to Home VOD", style="Title.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        self.dl_url_var = tk.StringVar()
        self.dl_folder_var = tk.StringVar(value="Movies")

        ttk.Label(dl_card, text="Video URL:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(dl_card, textvariable=self.dl_url_var, width=58).grid(row=1, column=1, columnspan=2, sticky="ew", pady=6)

        ttk.Label(dl_card, text="Save To Folder:").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=6)
        ttk.Combobox(dl_card, textvariable=self.dl_folder_var, values=["Movies", "Movies/Action", "Movies/Arabic", "Movies/Kids", "Series"], width=24).grid(row=2, column=1, sticky="w", pady=6)

        ttk.Button(dl_card, text="⬇ Download & Add to VOD", command=self.download_video_url).grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        dl_card.columnconfigure(1, weight=1)

        note_card = ttk.Frame(self.tab_dl, style="Card.TFrame", padding=12)
        note_card.pack(fill="x", pady=6)
        ttk.Label(note_card, text="Requires yt-dlp (install via: sudo apt install yt-dlp -y). Downloads automatically convert to MP4 and generate a thumbnail.", style="Sub.TLabel").pack(anchor="w")

    def build_clients_tab(self):
        c_top = ttk.Frame(self.tab_clients, style="Card.TFrame", padding=10)
        c_top.pack(fill="x", pady=(10, 6))
        ttk.Label(c_top, text="Recent IPTV Device Connections & Requests", style="Title.TLabel").pack(side="left")
        ttk.Button(c_top, text="↻ Refresh Devices", command=self.refresh_clients_table).pack(side="right")

        c_frame = ttk.Frame(self.tab_clients, style="Card.TFrame", padding=10)
        c_frame.pack(fill="both", expand=True)
        cols = ("device_ip", "timestamp", "request")
        self.clients_tree = ttk.Treeview(c_frame, columns=cols, show="headings")
        self.clients_tree.heading("device_ip", text="Client IP Address")
        self.clients_tree.heading("timestamp", text="Time")
        self.clients_tree.heading("request", text="Last Action / Stream")
        self.clients_tree.column("device_ip", width=160)
        self.clients_tree.column("timestamp", width=190)
        self.clients_tree.column("request", width=480)
        self.clients_tree.pack(fill="both", expand=True)

    def build_settings_tab(self):
        cred_card = ttk.Frame(self.tab_settings, style="Card.TFrame", padding=14)
        cred_card.pack(fill="x", pady=(10, 8))
        ttk.Label(cred_card, text="Xtream Codes API Credentials", style="Title.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        self.user_var = tk.StringVar(value=self.cfg.get("user", "abbas"))
        self.pass_var = tk.StringVar(value=self.cfg.get("pass", "123"))

        ttk.Label(cred_card, text="Username:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(cred_card, textvariable=self.user_var, width=24).grid(row=1, column=1, sticky="w", pady=4)

        ttk.Label(cred_card, text="Password:").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(cred_card, textvariable=self.pass_var, width=24).grid(row=2, column=1, sticky="w", pady=4)

        ttk.Button(cred_card, text="💾 Save Credentials & Restart API", command=self.save_credentials).grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))

        iptv_f = os.path.join(HOME, ".vod_iptv_user.json")
        cur_iu, cur_ip = "iptv", "vod1234"
        if os.path.exists(iptv_f):
            try:
                d_iu = json.load(open(iptv_f, "r", encoding="utf-8"))
                cur_iu = d_iu.get("user", "iptv")
                cur_ip = d_iu.get("pass", "vod1234")
            except Exception:
                pass

        iu_card = ttk.Frame(self.tab_settings, style="Card.TFrame", padding=14)
        iu_card.pack(fill="x", pady=8)
        ttk.Label(iu_card, text="👤 IPTV-Only Viewer Account (Stream & Web Player Only — No Admin Access)", style="Title.TLabel").pack(anchor="w", pady=(0, 8))

        iu_row = ttk.Frame(iu_card, style="Card.TFrame")
        iu_row.pack(fill="x")

        self.iptv_user_var = tk.StringVar(value=cur_iu)
        self.iptv_pass_var = tk.StringVar(value=cur_ip)

        ttk.Label(iu_row, text="IPTV Username:").pack(side="left", padx=(0, 6))
        ttk.Entry(iu_row, textvariable=self.iptv_user_var, width=15).pack(side="left", padx=(0, 14))

        ttk.Label(iu_row, text="IPTV Password:").pack(side="left", padx=(0, 6))
        ip_entry = ttk.Entry(iu_row, textvariable=self.iptv_pass_var, width=16, show="*")
        ip_entry.pack(side="left", padx=(0, 6))

        def toggle_ip_vis():
            ip_entry.configure(show="" if ip_entry.cget("show") == "*" else "*")

        def gen_ip_pass():
            import secrets, string
            alphabet = string.ascii_letters + string.digits
            self.iptv_pass_var.set("".join(secrets.choice(alphabet) for _ in range(10)))
            ip_entry.configure(show="")

        def save_iptv_user():
            u_new = self.iptv_user_var.get().strip() or "iptv"
            p_new = self.iptv_pass_var.get().strip() or "vod1234"
            with open(iptv_f, "w", encoding="utf-8") as f_out:
                json.dump({"user": u_new, "pass": p_new}, f_out, indent=2)
            self.log(f"[IPTV USER] Saved IPTV-Only account: {u_new} / {p_new}")
            if hasattr(self, "show_toast"):
                self.show_toast(f"Saved IPTV User: {u_new}")
            else:
                messagebox.showinfo("Saved", f"IPTV-Only Viewer updated to:\nUser: {u_new}\nPass: {p_new}")

        def copy_iptv_invite():
            u_cur = self.iptv_user_var.get().strip()
            p_cur = self.iptv_pass_var.get().strip()
            lan_ip = self.ip_var.get()
            msg = f"Home VOD IPTV Login\nLAN URL: http://{lan_ip}:8080\nWeb Player: http://{lan_ip}:8093\nUsername: {u_cur}\nPassword: {p_cur}"
            self.root.clipboard_clear()
            self.root.clipboard_append(msg)
            if hasattr(self, "show_toast"):
                self.show_toast("Copied IPTV Viewer Login Details!")

        ttk.Button(iu_row, text="👁", command=toggle_ip_vis, width=3).pack(side="left", padx=(0, 4))
        ttk.Button(iu_row, text="🎲 Gen", command=gen_ip_pass, width=7).pack(side="left", padx=(0, 6))
        ttk.Button(iu_row, text="💾 Save IPTV User", command=save_iptv_user, width=16, style="Success.TButton").pack(side="left", padx=(0, 4))
        ttk.Button(iu_row, text="📋 Copy Login", command=copy_iptv_invite, width=13, style="Accent.TButton").pack(side="left")

        boot_card = ttk.Frame(self.tab_settings, style="Card.TFrame", padding=14)
        boot_card.pack(fill="x", pady=8)
        ttk.Label(boot_card, text="Systemd Auto-Start on Boot", style="Title.TLabel").pack(anchor="w", pady=(0, 6))
        ttk.Label(boot_card, text="Enable systemd services so Nginx and Xtream API start automatically when Linux boots.", wraplength=760).pack(anchor="w", pady=(0, 10))

        btn_row = ttk.Frame(boot_card, style="Card.TFrame")
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="✅ Enable Auto-Start on Boot", command=self.enable_autoboot).pack(side="left", padx=(0, 8))
        ttk.Button(btn_row, text="❌ Disable Auto-Start", command=self.disable_autoboot).pack(side="left")
        ttk.Button(btn_row, text="📦 Backup VOD Config to Desktop", command=lambda: vod_addons.backup_vod_config(self.log)).pack(side="right")

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"ip": "192.168.3.38", "user": "abbas", "pass": "123"}

    def save_config(self):
        data = {"ip": self.ip_var.get(), "user": self.user_var.get(), "pass": self.pass_var.get()}
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def on_ip_change(self):
        self.save_config()
        self.update_conn_banner()

    def log(self, msg):
        self.log_box.insert(tk.END, f"> {msg}\n")
        self.log_box.see(tk.END)

    def clear_console(self):
        self.log_box.delete("1.0", tk.END)

    def get_all_ips(self):
        try:
            out = subprocess.check_output(["hostname", "-I"], text=True).strip()
            ips = [ip for ip in out.split() if "." in ip]
            return ips if ips else ["127.0.0.1"]
        except Exception:
            return ["127.0.0.1"]

    def update_conn_banner(self):
        ip = self.ip_var.get()
        u, p = self.user_var.get(), self.pass_var.get()
        self.conn_info_var.set(f"Server URL: http://{ip}:8080  |  User: {u}  |  Pass: {p}")

    def copy_url(self):
        url = f"http://{self.ip_var.get()}:8080"
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        self.log(f"Copied Server URL: {url}")

    def copy_m3u(self):
        ip = self.ip_var.get()
        u, p = self.user_var.get(), self.pass_var.get()
        url = f"http://{ip}:8080/get.php?username={u}&password={p}&type=m3u_plus"
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        self.log(f"Copied M3U Plus URL: {url}")

    def auto_refresh_loop(self):
        self.refresh_status()
        self.root.after(5000, self.auto_refresh_loop)

    def refresh_status(self):
        nginx_res = subprocess.run(["systemctl", "is-active", "nginx"], capture_output=True, text=True)
        if nginx_res.stdout.strip() == "active":
            self.nginx_var.set("● RUNNING")
            self.nginx_lbl.configure(foreground="#4ade80")
        else:
            self.nginx_var.set("● STOPPED")
            self.nginx_lbl.configure(foreground="#f87171")

        xtream_res = subprocess.run(["pgrep", "-f", "xtream_server.py"], capture_output=True, text=True)
        if xtream_res.returncode == 0:
            self.xtream_var.set("● RUNNING")
            self.xtream_lbl.configure(foreground="#4ade80")
        else:
            self.xtream_var.set("● STOPPED")
            self.xtream_lbl.configure(foreground="#f87171")

        count = 0
        if os.path.exists(MEDIA_DIR):
            for _, _, files in os.walk(MEDIA_DIR):
                count += sum(1 for f in files if f.lower().endswith(VALID_EXTS))
        self.media_count_var.set(f"{count} video(s)")

        try:
            _, _, free = shutil.disk_usage(HOME)
            self.disk_var.set(f"{free // (1024**3)} GB")
        except Exception:
            self.disk_var.set("N/A")

        try:
            load1 = os.getloadavg()
            mem_out = subprocess.check_output(["free", "-m"], text=True).splitlines().split()
            ram_pct = int((int(mem_out) / int(mem_out)) * 100)
            self.sysload_var.set(f"{load1:.2f} | {ram_pct}%")
        except Exception:
            self.sysload_var.set("N/A")

    def refresh_clients_table(self):
        for item in self.clients_tree.get_children():
            self.clients_tree.delete(item)
        if not os.path.exists(XTREAM_LOG):
            return
        with open(XTREAM_LOG, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-40:]
        for line in reversed(lines):
            if " - - [" in line and '"GET ' in line:
                try:
                    ip_part = line.split(" - - [").strip()
                    time_part = line.split("[").split("]")
                    req_part = line.split('"GET ').split(" HTTP/")
                    self.clients_tree.insert("", tk.END, values=(ip_part, time_part, req_part))
                except Exception:
                    continue

    def start_all(self):
        self.log("Starting Nginx and Xtream API server...")
        subprocess.run(["pkexec", "systemctl", "start", "nginx"])
        subprocess.run(["pkill", "-f", "xtream_server.py"])
        if not os.path.exists(XTREAM_SCRIPT):
            self.deploy_full_xtream_backend(restart=False)
        with open(XTREAM_LOG, "a") as lf:
            subprocess.Popen(["python3", XTREAM_SCRIPT], stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
        self.log("Xtream API server started on port 8080.")
        self.root.after(800, self.refresh_status)

    def stop_xtream(self):
        subprocess.run(["pkill", "-f", "xtream_server.py"])
        self.log("Stopped Xtream API server.")
        self.root.after(500, self.refresh_status)

    def sync_ip(self):
        self.save_config()
        self.deploy_full_xtream_backend(restart=True)
        self.update_conn_banner()

    def save_credentials(self):
        self.save_config()
        self.deploy_full_xtream_backend(restart=True)
        self.update_conn_banner()
        messagebox.showinfo("Saved", f"Updated credentials to {self.user_var.get()} / {self.pass_var.get()} and restarted server.")

    def deploy_full_xtream_backend(self, restart=True):
        ip = self.ip_var.get()
        user = self.user_var.get().strip() or "abbas"
        pw = self.pass_var.get().strip() or "123"
        os.makedirs(os.path.join(MEDIA_DIR, "Movies"), exist_ok=True)
        os.makedirs(os.path.join(MEDIA_DIR, "Series"), exist_ok=True)
        os.makedirs(POSTER_DIR, exist_ok=True)

        backend_code = f'''import http.server, socketserver, urllib.parse, json, os, hashlib

PORT = 8080
SERVER_IP = "{ip}"
USERNAME = "{user}"
PASSWORD = "{pw}"
MEDIA_DIR = os.path.expanduser("~/media")
POSTER_DIR = os.path.join(MEDIA_DIR, ".posters")
VALID_EXTS = (".mp4", ".mkv", ".avi", ".mov", ".ts", ".webm")

def get_poster_url(rel_path):
    h = hashlib.md5(rel_path.encode("utf-8")).hexdigest() + ".jpg"
    if os.path.exists(os.path.join(POSTER_DIR, h)):
        return f"http://{{SERVER_IP}}/media/.posters/{{h}}"
    return ""

def scan_library():
    movies, vod_cats, series_map, ep_map = [], {{"Linux Movies": "1"}}, {{}}, {{}}
    m_idx, c_idx, s_idx, e_idx = 1, 10, 1, 1
    for root, dirs, files in sorted(os.walk(MEDIA_DIR)):
        if ".posters" in root:
            continue
        for file in sorted(files):
            if not file.lower().endswith(VALID_EXTS):
                continue
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, MEDIA_DIR)
            parts = rel_path.split(os.sep)
            ext = os.path.splitext(file)[1].lstrip(".")
            title = os.path.splitext(file)
            encoded = urllib.parse.quote(rel_path)
            direct_url = f"http://{{SERVER_IP}}/media/{{encoded}}"
            poster_url = get_poster_url(rel_path)

            if len(parts) >= 2 and parts.lower() == "series":
                show_name = parts
                if show_name not in series_map:
                    sid = s_idx
                    s_idx += 1
                    series_map[show_name] = {{
                        "num": sid, "name": show_name, "series_id": sid,
                        "cover": poster_url, "plot": "Home TV Series", "cast": "",
                        "director": "", "genre": "Series", "releaseDate": "2026-01-01",
                        "rating": "5", "rating_5based": 5, "category_id": "2"
                    }}
                    ep_map[sid] = {{}}
                elif not series_map[show_name]["cover"] and poster_url:
                    series_map[show_name]["cover"] = poster_url
                sid = series_map[show_name]["series_id"]
                season_num = "1"
                if len(parts) >= 4 and "season" in parts.lower():
                    digits = "".join(c for c in parts if c.isdigit())
                    season_num = digits or "1"
                ep_map[sid].setdefault(season_num, []).append({{
                    "id": str(e_idx), "episode_num": len(ep_map[sid][season_num]) + 1,
                    "title": title, "container_extension": ext,
                    "info": {{"plot": title, "movie_image": poster_url}}, "season": int(season_num),
                    "direct_source": direct_url
                }})
                e_idx += 1
            else:
                cat_name = "Linux Movies"
                if len(parts) >= 3 and parts.lower() == "movies":
                    cat_name = parts
                elif len(parts) >= 2 and parts.lower() != "movies":
                    cat_name = parts
                if cat_name not in vod_cats:
                    vod_cats[cat_name] = str(c_idx)
                    c_idx += 1
                movies.append({{
                    "num": m_idx, "name": title, "stream_type": "movie",
                    "stream_id": m_idx, "stream_icon": poster_url, "rating": "5",
                    "rating_5based": 5, "added": "1700000000",
                    "category_id": vod_cats[cat_name], "category_name": cat_name,
                    "container_extension": ext, "custom_sid": "", "direct_source": direct_url
                }})
                m_idx += 1
    cat_list = [{{"category_id": cid, "category_name": cname, "parent_id": 0}} for cname, cid in vod_cats.items()]
    return movies, cat_list, list(series_map.values()), ep_map

class XtreamHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        action = params.get("action", [""])
        movies, cat_list, series_list, ep_map = scan_library()

        if parsed.path.startswith("/movie/"):
            stream_id = int(os.path.splitext(parsed.path.strip("/").split("/")[-1]))
            for m in movies:
                if m["stream_id"] == stream_id:
                    self.send_response(302)
                    self.send_header("Location", m["direct_source"])
                    self.end_headers()
                    return
            self.send_error(404)
            return

        if parsed.path.startswith("/series/"):
            ep_id = os.path.splitext(parsed.path.strip("/").split("/")[-1])
            for seasons in ep_map.values():
                for eps in seasons.values():
                    for ep in eps:
                        if ep["id"] == ep_id:
                            self.send_response(302)
                            self.send_header("Location", ep["direct_source"])
                            self.end_headers()
                            return
            self.send_error(404)
            return

        if parsed.path.endswith("/get.php"):
            self.send_response(200)
            self.send_header("Content-Type", "audio/x-mpegurl; charset=utf-8")
            self.end_headers()
            lines = ["#EXTM3U"]
            for m in movies:
                lines.append(f'#EXTINF:-1 tvg-name="{{m["name"]}}" tvg-logo="{{m["stream_icon"]}}" group-title="{{m["category_name"]}}",{{m["name"]}}')
                lines.append(f'http://{{SERVER_IP}}:{{PORT}}/movie/{{USERNAME}}/{{PASSWORD}}/{{m["stream_id"]}}.{{m["container_extension"]}}')
            self.wfile.write(("\\n".join(lines) + "\\n").encode("utf-8"))
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()

        if action == "get_vod_categories":
            resp = cat_list
        elif action == "get_vod_streams":
            cid = params.get("category_id", [None])
            resp = [m for m in movies if m["category_id"] == cid] if cid else movies
        elif action == "get_vod_info":
            vod_id = int(params.get("vod_id", ["1"]))
            movie = next((m for m in movies if m["stream_id"] == vod_id), {{}})
            resp = {{"info": {{"name": movie.get("name", "Movie"), "movie_image": movie.get("stream_icon", ""), "plot": "Home VOD", "rating": "5"}}, "movie_data": movie}}
        elif action == "get_series_categories":
            resp = [{{"category_id": "2", "category_name": "Linux TV Series", "parent_id": 0}}]
        elif action == "get_series":
            resp = series_list
        elif action == "get_series_info":
            sid = int(params.get("series_id", ["1"]))
            info = next((s for s in series_list if s["series_id"] == sid), {{}})
            resp = {{"seasons": [], "info": info, "episodes": ep_map.get(sid, {{}})}}
        elif action == "get_live_categories":
            resp = [{{"category_id": "99", "category_name": "Custom Live TV", "parent_id": 0}}]
        elif action == "get_live_streams":
            live_file = os.path.expanduser("~/live_channels.m3u")
            streams, l_idx, cur_name = [], 1, "Live Channel"
            if os.path.exists(live_file):
                with open(live_file, "r", encoding="utf-8") as lf:
                    for line in lf:
                        line = line.strip()
                        if line.startswith("#EXTINF:"):
                            cur_name = line.split(",")[-1].strip() or f"Channel {{l_idx}}"
                        elif line.startswith("http"):
                            streams.append({{"num": l_idx, "name": cur_name, "stream_type": "live", "stream_id": l_idx, "stream_icon": "", "epg_channel_id": "", "added": "1700000000", "category_id": "99", "custom_sid": "", "tv_archive": 0, "direct_source": line, "tv_archive_duration": 0}})
                            l_idx += 1
            resp = streams
        else:
            resp = {{
                "user_info": {{"username": USERNAME, "password": PASSWORD, "auth": 1, "status": "Active",
                              "exp_date": "1999999999", "is_trial": "0", "active_cons": "0",
                              "created_at": "1700000000", "max_connections": "10",
                              "allowed_output_formats": ["m3u8", "ts", "mp4"]}},
                "server_info": {{"url": SERVER_IP, "port": str(PORT), "https_port": "443",
                                "server_protocol": "http", "rtmp_port": "1935", "timezone": "Asia/Riyadh"}}
            }}
        self.wfile.write(json.dumps(resp).encode("utf-8"))

socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("", PORT), XtreamHandler) as httpd:
    httpd.serve_forever()
'''
        with open(XTREAM_SCRIPT, "w", encoding="utf-8") as f:
            f.write(backend_code)
        self.log(f"Synced Xtream v20.0 backend for IP {ip} and user '{user}'.")
        if restart:
            self.start_all()

    def set_custom_poster(self):
        sel = self.media_tree.selection()
        if not sel:
            messagebox.showinfo("Select Video", "Select a video in the list first.")
            return
        rel_path = self.media_tree.item(sel)["values"]
        img_path = filedialog.askopenfilename(title="Select Cover Poster Image", filetypes=[("Images", "*.jpg *.jpeg *.png *.webp")])
        if not img_path:
            return
        os.makedirs(POSTER_DIR, exist_ok=True)
        h = hashlib.md5(rel_path.encode("utf-8")).hexdigest() + ".jpg"
        out_jpg = os.path.join(POSTER_DIR, h)
        cmd = ["ffmpeg", "-y", "-i", img_path, out_jpg]
        if subprocess.run(cmd, capture_output=True).returncode == 0:
            self.fix_permissions()
            self.populate_media_tree()
            self.log(f"Assigned custom cover poster to {rel_path}")
        else:
            shutil.copyfile(img_path, out_jpg)
            self.fix_permissions()
            self.populate_media_tree()

    def download_video_url(self):
        url = self.dl_url_var.get().strip()
        sub = self.dl_folder_var.get().strip() or "Movies"
        if not url:
            return
        dest_dir = os.path.join(MEDIA_DIR, sub)
        os.makedirs(dest_dir, exist_ok=True)
        self.log(f"Downloading video to ~/media/{sub}...")

        def worker():
            out_tmpl = os.path.join(dest_dir, "%(title)s.%(ext)s")
            cmd = ["yt-dlp", "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b", "--merge-output-format", "mp4", "-o", out_tmpl, url]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0:
                self.root.after(0, lambda: self.log("[DONE] Video downloaded successfully!"))
                self.root.after(0, self.generate_thumbnails)
            else:
                self.root.after(0, lambda: self.log("[FAIL] Download error (ensure yt-dlp is installed: sudo apt install yt-dlp)"))

        threading.Thread(target=worker, daemon=True).start()

    def generate_thumbnails(self):
        os.makedirs(POSTER_DIR, exist_ok=True)
        self.log("Generating video thumbnails via FFmpeg...")

        def worker():
            created = 0
            for root_dir, _, files in os.walk(MEDIA_DIR):
                if ".posters" in root_dir:
                    continue
                for f in files:
                    if f.lower().endswith(VALID_EXTS):
                        full = os.path.join(root_dir, f)
                        rel = os.path.relpath(full, MEDIA_DIR)
                        h = hashlib.md5(rel.encode("utf-8")).hexdigest() + ".jpg"
                        out_jpg = os.path.join(POSTER_DIR, h)
                        if not os.path.exists(out_jpg):
                            cmd = ["ffmpeg", "-y", "-ss", "00:00:10", "-i", full, "-vframes", "1", "-q:v", "3", out_jpg]
                            if subprocess.run(cmd, capture_output=True).returncode == 0:
                                created += 1
            self.root.after(0, self.fix_permissions)
            self.root.after(0, self.populate_media_tree)
            self.root.after(0, lambda: self.log(f"[DONE] Generated {created} new thumbnail(s)."))

        threading.Thread(target=worker, daemon=True).start()

    def fix_permissions(self):
        os.makedirs(MEDIA_DIR, exist_ok=True)
        subprocess.run(["chmod", "o+x", HOME])
        subprocess.run(["chmod", "-R", "o+rX", MEDIA_DIR])
        self.log("Permissions fixed on home and ~/media directories.")

    def open_media_folder(self):
        os.makedirs(MEDIA_DIR, exist_ok=True)
        subprocess.Popen(["xdg-open", MEDIA_DIR])
        self.log(f"Opened {MEDIA_DIR}")

    def populate_media_tree(self):
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, self.populate_media_tree)
            return
        query = self.search_var.get().lower().strip() if hasattr(self, "search_var") else ""
        for item in self.media_tree.get_children():
            self.media_tree.delete(item)
        if not os.path.exists(MEDIA_DIR):
            return
        for root_dir, _, files in sorted(os.walk(MEDIA_DIR)):
            if ".posters" in root_dir:
                continue
            for f in sorted(files):
                if f.lower().endswith(VALID_EXTS):
                    full = os.path.join(root_dir, f)
                    rel = os.path.relpath(full, MEDIA_DIR)
                    if query and query not in rel.lower():
                        continue
                    parts = rel.split(os.sep)
                    cat = parts if len(parts) >= 3 and parts.lower() == "movies" else (parts if len(parts) > 1 else "Movies")
                    h = hashlib.md5(rel.encode("utf-8")).hexdigest() + ".jpg"
                    has_thumb = "Yes" if os.path.exists(os.path.join(POSTER_DIR, h)) else "No"
                    size_mb = f"{os.path.getsize(full) / (1024 * 1024):.1f}"
                    self.media_tree.insert("", tk.END, values=(cat, rel, has_thumb, size_mb))

    def play_selected_media(self):
        sel = self.media_tree.selection()
        if not sel:
            return
        rel_path = self.media_tree.item(sel)["values"]
        subprocess.Popen(["xdg-open", os.path.join(MEDIA_DIR, rel_path)])

    def delete_selected_media(self):
        sel = self.media_tree.selection()
        if not sel:
            return
        rel_path = self.media_tree.item(sel)["values"]
        if messagebox.askyesno("Confirm Delete", f"Permanently delete {rel_path}?"):
            os.remove(os.path.join(MEDIA_DIR, rel_path))
            self.populate_media_tree()
            self.refresh_status()
            self.log(f"Deleted {rel_path}")

    def convert_video_dialog(self):
        filepath = filedialog.askopenfilename(initialdir=MEDIA_DIR, title="Select Video to Convert to MP4", filetypes=[("Video Files", "*.webm *.mkv *.avi *.mov *.ts *.mp4")])
        if not filepath:
            return
        base, _ = os.path.splitext(filepath)
        out_path = f"{base}_tv.mp4"
        self.log(f"Converting {os.path.basename(filepath)} -> {os.path.basename(out_path)}...")

        def run_ffmpeg():
            cmd = ["ffmpeg", "-y", "-i", filepath, "-c:v", "libx264", "-crf", "22", "-preset", "fast", "-c:a", "aac", "-b:a", "192k", out_path]
            if subprocess.run(cmd, capture_output=True).returncode == 0:
                self.root.after(0, lambda: self.log(f"[DONE] Converted: {os.path.basename(out_path)}"))
                self.root.after(0, self.fix_permissions)
                self.root.after(0, self.populate_media_tree)
            else:
                self.root.after(0, lambda: self.log("[FAIL] FFmpeg error (sudo apt install ffmpeg)"))

        threading.Thread(target=run_ffmpeg, daemon=True).start()

    def batch_convert_folder(self):
        folder = filedialog.askdirectory(initialdir=MEDIA_DIR, title="Select Folder to Batch Convert Non-MP4 Videos")
        if not folder:
            return
        self.log(f"Batch converting videos in {folder}...")

        def worker():
            count = 0
            for f in sorted(os.listdir(folder)):
                if f.lower().endswith((".webm", ".mkv", ".avi", ".mov", ".ts")):
                    src = os.path.join(folder, f)
                    dst = os.path.join(folder, f"{os.path.splitext(f)}_tv.mp4")
                    if not os.path.exists(dst):
                        cmd = ["ffmpeg", "-y", "-i", src, "-c:v", "libx264", "-crf", "22", "-preset", "fast", "-c:a", "aac", "-b:a", "192k", dst]
                        if subprocess.run(cmd, capture_output=True).returncode == 0:
                            count += 1
            self.root.after(0, self.fix_permissions)
            self.root.after(0, self.populate_media_tree)
            self.root.after(0, lambda: self.log(f"[DONE] Batch converted {count} video(s)."))

        threading.Thread(target=worker, daemon=True).start()

    def enable_autoboot(self):
        user = os.getenv("USER") or "abbas"
        service_txt = f"[Unit]\nDescription=Home Xtream VOD API\nAfter=network.target nginx.service\n\n[Service]\nType=simple\nUser={user}\nWorkingDirectory={HOME}\nExecStart=/usr/bin/python3 {XTREAM_SCRIPT}\nRestart=always\nRestartSec=5\n\n[Install]\nWantedBy=multi-user.target\n"
        with open("/tmp/xtream-vod.service", "w") as f:
            f.write(service_txt)
        cmd = "cp /tmp/xtream-vod.service /etc/systemd/system/xtream-vod.service && systemctl daemon-reload && systemctl enable --now nginx xtream-vod.service"
        res = subprocess.run(["pkexec", "bash", "-c", cmd], capture_output=True, text=True)
        if res.returncode == 0:
            self.log("[OK] Systemd auto-start enabled.")
            messagebox.showinfo("Success", "Auto-start on boot enabled!")
        else:
            self.log(f"[FAIL] {res.stderr.strip()}")

    def disable_autoboot(self):
        res = subprocess.run(["pkexec", "bash", "-c", "systemctl disable --now xtream-vod.service"], capture_output=True, text=True)
        self.log("Disabled auto-start." if res.returncode == 0 else f"[FAIL] {res.stderr.strip()}")

    def health_check(self):
        ip = self.ip_var.get()
        u, p = self.user_var.get(), self.pass_var.get()
        self.log(f"Running health check against {ip}...")
        for label, url in [("Xtream API", f"http://{ip}:8080/player_api.php?username={u}&password={p}"), ("M3U Playlist", f"http://{ip}/playlist.m3u")]:
            try:
                req = urllib.request.urlopen(url, timeout=3)
                self.log(f"[OK] {label} -> HTTP {req.getcode()}")
            except Exception as e:
                self.log(f"[FAIL] {label} -> {e}")

    def load_xtream_log(self):
        if os.path.exists(XTREAM_LOG):
            with open(XTREAM_LOG, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()[-20:]
            self.log("--- Last 20 lines of xtream.log ---")
        else:
            self.log("No xtream.log file found yet.")


    def prompt_change_port(self):
        from tkinter import simpledialog
        new_p = simpledialog.askstring("Change Xtream Port", "Enter new port (default 8080):", initialvalue="8080", parent=self.root)
        if new_p:
            vod_addons.apply_custom_port(new_p.strip(), XTREAM_SCRIPT, self.log, self.start_all)


    def copy_epg_url(self):
        url = f"http://{self.ip_var.get()}/epg.xml"
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        self.log(f"Copied XMLTV EPG URL: {url}")

if __name__ == "__main__":
    root = tk.Tk()
    app = VODControlPanel(root)
    app.populate_media_tree()
    
    root.mainloop()
