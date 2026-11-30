"""Simple ID/EN translations for Darklyra."""

from __future__ import annotations

LANG_ID = "id"
LANG_EN = "en"
DEFAULT_LANG = LANG_ID

_STRINGS: dict[str, dict[str, str]] = {
    LANG_ID: {
        "app_title": "Darklyra",
        "video_new": "Video baru",
        "browse": "Browse",
        "drop_placeholder": "Tarik & lepas video ke sini…",
        "candidates": "Jumlah kandidat",
        "candidates_hint": "Berapa frame di-preview",
        "sample_every": "Sample tiap N",
        "sample_hint": "Interval scan",
        "min_gap": "Min gap (detik)",
        "min_gap_hint": "Hindari frame mirip",
        "save_format": "Format simpan",
        "save_format_hint": "Hanya dipakai saat Simpan",
        "crop_aspect": "Crop",
        "crop_hint": "Aspect saat simpan",
        "resize_export": "Resize",
        "resize_hint": "Ukuran export",
        "timestamp_overlay": "Timestamp",
        "timestamp_hint": "Tulis waktu di gambar",
        "prefer_faces": "Prefer wajah",
        "prefer_faces_hint": "Utamakan frame berwajah",
        "exclude_dark": "Exclude gelap",
        "exclude_dark_hint": "Buang frame underexposed",
        "exclude_blur": "Exclude blur",
        "exclude_blur_hint": "Buang yang paling blur",
        "find_sharp": "Cari Frame Terbaik",
        "scanning": "Memindai…",
        "save_selected": "Simpan pilihan…",
        "collage": "Contact sheet",
        "select_all": "Pilih semua",
        "clear_sel": "Kosongkan",
        "scrub": "Scrub…",
        "sort_by": "Urut",
        "sort_score": "Skor",
        "sort_time": "Waktu",
        "sort_faces": "Wajah",
        "hide_dark": "Sembunyi gelap",
        "hide_blur": "Sembunyi blur",
        "preview": "Hasil foto",
        "no_preview": "Belum ada preview.",
        "no_candidates": "Tidak ada kandidat.",
        "preview_fail_card": "(gagal preview)",
        "card_meta": "{score:.0f} · {time}",
        "scrub_title": "Scrub frame",
        "scrub_add": "Tambah frame ini",
        "scrub_added": "Frame ditambah @ {time}",
        "scrub_need_video": "Pilih video dulu sebelum scrub.",
        "video_preview": "Preview video",
        "video_preview_hint": "Klik foto = loncat waktu, dobel-klik / Fullscreen",
        "video_preview_empty": "Drop / pilih video untuk preview di sini.",
        "video_open_fail": "Gagal membuka video.",
        "capture_frame": "Ambil frame ini",
        "capture_need_temp": "Siapkan temp dulu (jalankan scan atau pilih video).",
        "settings_btn": "Settings",
        "settings_panel_title": "Settings & export",
        "settings_done": "Selesai",
        "filmstrip": "Hasil (urut waktu)",
        "filmstrip_empty": "Belum ada frame - cari terbaik atau ambil manual.",
        "viewer_exit_fs": "Keluar",
        "tip_bar": "Drop video, scrub / fullscreen, ambil frame atau cari terbaik, lalu simpan.",
        "ready": "Siap. Drop / Browse video.",
        "ready_new": "Siap untuk video baru. Drop / Browse.",
        "status_ready_named": "Siap: {name}",
        "menu_app": "App",
        "menu_help": "Help",
        "menu_language": "Bahasa",
        "menu_lang_id": "Indonesia",
        "menu_lang_en": "English",
        "menu_exit": "Keluar",
        "menu_settings_folder": "Buka folder settings…",
        "menu_about": "About",
        "menu_howto": "How to",
        "menu_updates": "Cek pembaruan…",
        "menu_github": "Buka GitHub",
        "menu_releases": "Releases / changelog",
        "menu_license": "Lisensi (MIT)",
        "about_title": "About {title}",
        "about_body": (
            "{title}  v{version}\n\n"
            "Ambil frame terbaik (sharpness + exposure + contrast + color),\n"
            "crop preset, ambil frame manual, contact sheet, & export WebP.\n\n"
            "Open source · MIT License\n"
            "{url}\n\n"
            "© Dark-StarFace"
        ),
        "howto_title": "Cara pakai Darklyra",
        "howto_body": (
            "1) Drop / Browse video di bilah atas.\n"
            "2) Settings (opsional): kandidat, filter, crop, format.\n"
            "3) Cari Frame Terbaik — hasil muncul sebagai filmstrip di bawah.\n"
            "4) Klik foto → video loncat ke timestamp. Dobel-klik video = fullscreen.\n"
            "5) Atau scrub + Ambil frame ini untuk foto manual.\n"
            "6) Simpan pilihan… ke folder.\n\n"
            "Tips: hasil diurutkan by waktu. Edit warna di app lain."
        ),
        "tip_1": "① Drop video — preview memenuhi layar.",
        "tip_2": "② Scrub / fullscreen, atau cari frame terbaik.",
        "tip_3": "③ Filmstrip di bawah · klik = loncat · simpan pilihan.",
        "lang_changed": "Bahasa diganti ke Indonesia.",
        "wait_busy": "Tunggu proses selesai dulu.",
        "need_video": "Drop / pilih file video dulu.",
        "bad_number": "Setting harus angka yang valid.",
        "bad_settings": "Cek setting angka.",
        "pick_one": "Pilih minimal 1 thumbnail dulu.",
        "pick_video": "Pilih video",
        "filetype_video": "Video",
        "filetype_all": "Semua file",
        "save_dir_title": "Pilih folder untuk menyimpan thumbnail terpilih",
        "saved_n": "Tersimpan {n} file ke:\n{path}",
        "saved_status": "Tersimpan {n} pilihan → {path}",
        "open_folder_q": "Buka folder tujuan?",
        "collage_title": "Simpan collage",
        "open_collage_q": "Buka collage sekarang?",
        "not_video": "Bukan video yang didukung.",
        "dnd_fail": "Drag & drop gagal:\n{error}",
        "open_preview_fail": "Gagal membuka preview:\n{error}",
        "selected_count": "Terpilih {n} / {total}",
        "no_results": "Belum ada hasil",
        "preview_ready": (
            "Preview siap · {n} kandidat{extra}. "
            "Pilih → Simpan pilihan (belum tersimpan permanen)."
        ),
        "filter_extra": " · filter buang {n}",
        "scanning_status": "Scan ketajaman (hasil sementara)…",
        "failed": "Gagal.",
        "checking_updates": "Mengecek pembaruan…",
        "updates_done": "Cek pembaruan selesai.",
        "update_none": "Belum ada release di GitHub (masih development).",
        "update_none_ver": "{msg}\n\nVersi sekarang: v{version}",
        "update_fail": "Gagal cek update:\n{error}\n\nBuka halaman Releases?",
        "open_releases_q": "Buka Releases di browser?",
        "update_available": (
            "Ada versi baru!\n\nSekarang: v{local}\nTerbaru: v{remote}\n\nBuka halaman download?"
        ),
        "up_to_date": "Kamu sudah di versi terbaru.\n\nv{local}{remote}",
        "up_to_date_remote": " (remote: v{remote})",
        "viewer_fit": "Fit",
        "viewer_fullscreen": "Fullscreen",
        "viewer_maximize": "Maximize",
        "viewer_title": "Preview — {name}",
        "license_title": "Lisensi — MIT",
        "collage_status": "Collage: {path}",
    },
    LANG_EN: {
        "app_title": "Darklyra",
        "video_new": "New video",
        "browse": "Browse",
        "drop_placeholder": "Drag & drop a video here…",
        "candidates": "Candidate count",
        "candidates_hint": "How many frames to preview",
        "sample_every": "Sample every N",
        "sample_hint": "Scan interval",
        "min_gap": "Min gap (sec)",
        "min_gap_hint": "Avoid near-duplicate frames",
        "save_format": "Save format",
        "save_format_hint": "Used only when saving",
        "crop_aspect": "Crop",
        "crop_hint": "Aspect when saving",
        "resize_export": "Resize",
        "resize_hint": "Export size",
        "timestamp_overlay": "Timestamp",
        "timestamp_hint": "Burn timecode onto image",
        "prefer_faces": "Prefer faces",
        "prefer_faces_hint": "Boost frames with faces",
        "exclude_dark": "Exclude dark",
        "exclude_dark_hint": "Drop underexposed frames",
        "exclude_blur": "Exclude blur",
        "exclude_blur_hint": "Drop the blurriest frames",
        "find_sharp": "Find Best Frames",
        "scanning": "Scanning…",
        "save_selected": "Save selected…",
        "collage": "Contact sheet",
        "select_all": "Select all",
        "clear_sel": "Clear",
        "scrub": "Scrub…",
        "sort_by": "Sort",
        "sort_score": "Score",
        "sort_time": "Time",
        "sort_faces": "Faces",
        "hide_dark": "Hide dark",
        "hide_blur": "Hide blur",
        "preview": "Photo results",
        "no_preview": "No preview yet.",
        "no_candidates": "No candidates.",
        "preview_fail_card": "(preview failed)",
        "card_meta": "{score:.0f} · {time}",
        "scrub_title": "Scrub frame",
        "scrub_add": "Add this frame",
        "scrub_added": "Frame added @ {time}",
        "scrub_need_video": "Choose a video before scrubbing.",
        "video_preview": "Video preview",
        "video_preview_hint": "Click a photo = jump time, double-click / Fullscreen",
        "video_preview_empty": "Drop / choose a video to preview here.",
        "video_open_fail": "Could not open video.",
        "capture_frame": "Capture this frame",
        "capture_need_temp": "Temp not ready yet (run a scan or pick a video).",
        "settings_btn": "Settings",
        "settings_panel_title": "Settings & export",
        "settings_done": "Done",
        "filmstrip": "Results (by time)",
        "filmstrip_empty": "No frames yet - find best or capture manually.",
        "viewer_exit_fs": "Exit",
        "tip_bar": "Drop video, scrub / fullscreen, capture or find best, then save.",
        "ready": "Ready. Drop / Browse a video.",
        "ready_new": "Ready for a new video. Drop / Browse.",
        "status_ready_named": "Ready: {name}",
        "menu_app": "App",
        "menu_help": "Help",
        "menu_language": "Language",
        "menu_lang_id": "Indonesian",
        "menu_lang_en": "English",
        "menu_exit": "Exit",
        "menu_settings_folder": "Open settings folder…",
        "menu_about": "About",
        "menu_howto": "How to",
        "menu_updates": "Check for updates…",
        "menu_github": "Open GitHub",
        "menu_releases": "Releases / changelog",
        "menu_license": "License (MIT)",
        "about_title": "About {title}",
        "about_body": (
            "{title}  v{version}\n\n"
            "Pick the best frames (sharpness + exposure + contrast + color),\n"
            "crop presets, manual capture, contact sheets, and WebP export.\n\n"
            "Open source · MIT License\n"
            "{url}\n\n"
            "© Dark-StarFace"
        ),
        "howto_title": "How to use Darklyra",
        "howto_body": (
            "1) Drop / Browse a video in the top bar.\n"
            "2) Settings (optional): candidates, filters, crop, format.\n"
            "3) Find Best Frames — results appear as a filmstrip below.\n"
            "4) Click a photo → video jumps to that time. Double-click video = fullscreen.\n"
            "5) Or scrub + Capture this frame for a manual still.\n"
            "6) Save selected… to a folder.\n\n"
            "Tip: results are sorted by time. Edit color in another app."
        ),
        "tip_1": "① Drop a video — preview fills the screen.",
        "tip_2": "② Scrub / fullscreen, or find best frames.",
        "tip_3": "③ Filmstrip below · click = jump · save selected.",
        "lang_changed": "Language switched to English.",
        "wait_busy": "Please wait for the current job to finish.",
        "need_video": "Drop / choose a video file first.",
        "bad_number": "Settings must be valid numbers.",
        "bad_settings": "Check the numeric settings.",
        "pick_one": "Select at least one thumbnail first.",
        "pick_video": "Choose video",
        "filetype_video": "Video",
        "filetype_all": "All files",
        "save_dir_title": "Choose a folder to save selected thumbnails",
        "saved_n": "Saved {n} file(s) to:\n{path}",
        "saved_status": "Saved {n} selected → {path}",
        "open_folder_q": "Open the destination folder?",
        "collage_title": "Save collage",
        "open_collage_q": "Open the collage now?",
        "not_video": "Not a supported video file.",
        "dnd_fail": "Drag & drop failed:\n{error}",
        "open_preview_fail": "Could not open preview:\n{error}",
        "selected_count": "Selected {n} / {total}",
        "no_results": "No results yet",
        "preview_ready": (
            "Preview ready · {n} candidate(s){extra}. "
            "Select → Save selected (not saved permanently yet)."
        ),
        "filter_extra": " · filtered out {n}",
        "scanning_status": "Scanning sharpness (temporary preview)…",
        "failed": "Failed.",
        "checking_updates": "Checking for updates…",
        "updates_done": "Update check finished.",
        "update_none": "No GitHub release yet (still in development).",
        "update_none_ver": "{msg}\n\nCurrent version: v{version}",
        "update_fail": "Could not check updates:\n{error}\n\nOpen the Releases page?",
        "open_releases_q": "Open Releases in the browser?",
        "update_available": (
            "A newer version is available!\n\nCurrent: v{local}\nLatest: v{remote}\n\nOpen the download page?"
        ),
        "up_to_date": "You're on the latest version.\n\nv{local}{remote}",
        "up_to_date_remote": " (remote: v{remote})",
        "viewer_fit": "Fit",
        "viewer_fullscreen": "Fullscreen",
        "viewer_maximize": "Maximize",
        "viewer_title": "Preview — {name}",
        "license_title": "License — MIT",
        "collage_status": "Collage: {path}",
    },
}

_current = DEFAULT_LANG


def get_lang() -> str:
    return _current


def set_lang(lang: str) -> None:
    global _current
    _current = lang if lang in _STRINGS else DEFAULT_LANG


def t(key: str, **kwargs) -> str:
    table = _STRINGS.get(_current) or _STRINGS[DEFAULT_LANG]
    text = table.get(key) or _STRINGS[LANG_EN].get(key) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text
