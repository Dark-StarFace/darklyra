"""Simple ID/EN translations for Darklyra."""

from __future__ import annotations

LANG_ID = "id"
LANG_EN = "en"
DEFAULT_LANG = LANG_ID

_STRINGS: dict[str, dict[str, str]] = {
    LANG_ID: {
        "app_title": "Darklyra",
        "video_new": "Video baru",
        "browse": "Pilih file",
        "browse_change": "Ganti video",
        "drop_placeholder": "Seret dan lepas video ke sini…",
        "candidates": "Jumlah hasil",
        "candidates_hint": (
            "Berapa frame terbaik yang ditampilkan setelah pemindaian. "
            "Nilai lebih besar berarti lebih banyak pilihan, tetapi proses bisa sedikit lebih lama."
        ),
        "sample_every": "Kerapatan scan",
        "sample_hint": (
            "Ambil satu sampel setiap N frame video. "
            "Angka kecil (misalnya 1) lebih teliti dan lebih lambat; "
            "angka besar (misalnya 8) lebih cepat tetapi bisa melewatkan momen."
        ),
        "min_gap": "Jarak antar hasil",
        "min_gap_hint": (
            "Jeda minimum antar frame terpilih (dalam detik), "
            "agar hasil tidak saling mirip dari detik yang berdekatan."
        ),
        "save_format": "Format simpan",
        "save_format_hint": "Dipakai hanya saat Anda menekan Simpan.",
        "crop_aspect": "Rasio crop",
        "crop_hint": "Potong gambar ke rasio ini saat disimpan.",
        "resize_export": "Ukuran ekspor",
        "resize_hint": "Skala gambar saat disimpan ke folder.",
        "timestamp_overlay": "Stempel waktu",
        "timestamp_hint": "Cantumkan kode waktu pada gambar yang disimpan.",
        "prefer_faces": "Utamakan wajah",
        "prefer_faces_hint": "Naikkan skor frame yang terdeteksi ada wajah.",
        "exclude_dark": "Buang yang gelap",
        "exclude_dark_hint": "Abaikan frame yang terlalu underexposed.",
        "exclude_blur": "Buang yang blur",
        "exclude_blur_hint": "Abaikan frame yang paling tidak tajam.",
        "find_sharp": "Cari frame terbaik",
        "scanning": "Memproses…",
        "save_selected": "Simpan pilihan…",
        "save_all": "Simpan semua…",
        "collage": "Lembar kontak",
        "select_all": "Pilih semua",
        "clear_sel": "Kosongkan",
        "preset_label": "Kualitas",
        "preset_fast": "Cepat",
        "preset_balanced": "Seimbang",
        "preset_thorough": "Teliti",
        "cancel_process": "Batalkan",
        "cancelled": "Proses dibatalkan.",
        "cancel_upload": "Batalkan unggah",
        "scrub": "Geser…",
        "sort_by": "Urutkan",
        "sort_score": "Skor",
        "sort_time": "Waktu",
        "sort_faces": "Wajah",
        "hide_label": "Sembunyikan",
        "hide_dark": "Gelap",
        "hide_blur": "Blur",
        "preview": "Hasil foto",
        "no_preview": "Belum ada pratinjau.",
        "no_candidates": "Tidak ada hasil.",
        "preview_fail_card": "(pratinjau gagal)",
        "card_meta": "{score:.0f} · {time}",
        "scrub_title": "Geser frame",
        "scrub_add": "Tambah frame ini",
        "scrub_added": "Frame ditambahkan @ {time}",
        "scrub_need_video": "Pilih video terlebih dahulu.",
        "video_preview": "Pratinjau video",
        "video_preview_hint": "",
        "video_preview_empty": "Pratinjau video muncul setelah proses selesai.",
        "video_open_fail": "Video tidak dapat dibuka.",
        "capture_frame": "Ambil frame ini",
        "capture_need_temp": "Folder sementara belum siap. Jalankan pemindaian atau pilih video dulu.",
        "settings_btn": "Pengaturan",
        "settings_panel_title": "Pengaturan dan ekspor",
        "settings_done": "Selesai",
        "filmstrip": "Hasil (urut waktu)",
        "filmstrip_empty": "",
        "viewer_exit_fs": "Keluar",
        "landing_title": "Seret dan lepas video",
        "landing_sub": "atau pilih file dari komputer Anda",
        "landing_ready": "Video siap diproses",
        "landing_meta": "{dur}",
        "processing_title": "Memproses video…",
        "processing_hint": "Proses berjalan di latar belakang.",
        "processing_pct": "{pct}%",
        "ctx_preview": "Pratinjau lebih jelas",
        "ctx_delete": "Hapus dari hasil",
        "ctx_select": "Pilih",
        "ctx_deselect": "Batalkan pilihan",
        "tip_bar": "",
        "ready": "",
        "ready_new": "",
        "status_ready_named": "{name}",
        "menu_app": "Aplikasi",
        "menu_help": "Bantuan",
        "menu_language": "Bahasa",
        "menu_lang_id": "Indonesia",
        "menu_lang_en": "English",
        "menu_exit": "Keluar",
        "menu_settings_folder": "Buka folder pengaturan…",
        "menu_about": "Tentang",
        "menu_howto": "Cara pakai",
        "menu_updates": "Periksa pembaruan…",
        "menu_github": "Buka GitHub",
        "menu_releases": "Rilis dan catatan perubahan",
        "menu_license": "Lisensi (MIT)",
        "about_title": "Tentang {title}",
        "about_body": (
            "{title}  v{version}\n\n"
            "Memilih frame terbaik berdasarkan ketajaman, pencahayaan,\n"
            "kontras, dan warna — dilengkapi crop, pengambilan manual,\n"
            "lembar kontak, serta ekspor WebP.\n\n"
            "Sumber terbuka · Lisensi MIT\n"
            "{url}\n\n"
            "© Dark-StarFace"
        ),
        "howto_title": "Cara memakai Darklyra",
        "howto_step1_title": "Unggah video",
        "howto_step1_body": "Seret video ke layar awal, atau tekan Pilih file.",
        "howto_step2_title": "Atur bila perlu",
        "howto_step2_body": "Buka Pengaturan untuk jumlah hasil, filter, crop, dan format simpan.",
        "howto_step3_title": "Cari frame terbaik",
        "howto_step3_body": "Pilih kualitas, lalu mulai. Anda dapat menunggu hingga selesai.",
        "howto_step4_title": "Tinjau hasil",
        "howto_step4_body": "Setelah selesai, muncul pratinjau video dan deretan hasil.",
        "howto_step5_title": "Pilih dan simpan",
        "howto_step5_body": (
            "Klik untuk memilih, dobel-klik atau klik kanan untuk pratinjau besar, "
            "lalu simpan pilihan atau seluruh hasil."
        ),
        "howto_tip_title": "Catatan proses",
        "howto_tip_body": (
            "Video yang lebih panjang atau kualitas Teliti membutuhkan waktu lebih lama. "
            "Untuk uji coba cepat, mulai dengan Cepat atau Seimbang."
        ),
        "howto_ok": "Mengerti",
        "tip_1": "",
        "tip_2": "",
        "tip_3": "",
        "lang_changed": "Bahasa diganti ke Indonesia.",
        "wait_busy": "Mohon tunggu hingga proses saat ini selesai.",
        "need_video": "Silakan unggah atau pilih file video terlebih dahulu.",
        "bad_number": "Nilai pengaturan harus berupa angka yang valid.",
        "bad_settings": "Mohon periksa kembali angka pada pengaturan.",
        "pick_one": "Pilih setidaknya satu gambar terlebih dahulu.",
        "pick_video": "Pilih video",
        "filetype_video": "Video",
        "filetype_all": "Semua file",
        "save_dir_title": "Pilih folder untuk menyimpan gambar",
        "saved_n": "Berhasil menyimpan {n} file ke:\n{path}",
        "saved_status": "Tersimpan {n} file → {path}",
        "open_folder_q": "Buka folder tujuan?",
        "collage_title": "Simpan lembar kontak",
        "open_collage_q": "Buka lembar kontak sekarang?",
        "not_video": "File ini bukan video yang didukung.",
        "dnd_fail": "Gagal menyeret dan melepas file:\n{error}",
        "open_preview_fail": "Gagal membuka pratinjau:\n{error}",
        "selected_count": "Terpilih {n} / {total}",
        "no_results": "",
        "preview_ready": "{n} frame siap{extra}",
        "filter_extra": " · {n} dibuang oleh filter",
        "scanning_status": "Memproses…",
        "failed": "Terjadi kesalahan.",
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
        "browse": "Choose file",
        "browse_change": "Change video",
        "drop_placeholder": "Drag and drop a video here…",
        "candidates": "Result count",
        "candidates_hint": (
            "How many best frames to show after scanning. "
            "A higher number gives more choices, but may take a little longer."
        ),
        "sample_every": "Scan density",
        "sample_hint": (
            "Take one sample every N video frames. "
            "A smaller number (for example 1) is more thorough and slower; "
            "a larger number (for example 8) is faster but may miss moments."
        ),
        "min_gap": "Gap between results",
        "min_gap_hint": (
            "Minimum time between selected frames (in seconds), "
            "so results are not near-duplicates from adjacent moments."
        ),
        "save_format": "Save format",
        "save_format_hint": "Used only when you press Save.",
        "crop_aspect": "Crop ratio",
        "crop_hint": "Crop the image to this ratio when saving.",
        "resize_export": "Export size",
        "resize_hint": "Scale the image when saving to a folder.",
        "timestamp_overlay": "Timestamp",
        "timestamp_hint": "Add a timecode stamp on saved images.",
        "prefer_faces": "Prefer faces",
        "prefer_faces_hint": "Boost the score of frames that contain faces.",
        "exclude_dark": "Exclude dark frames",
        "exclude_dark_hint": "Skip frames that are too underexposed.",
        "exclude_blur": "Exclude blurry frames",
        "exclude_blur_hint": "Skip the least sharp frames.",
        "find_sharp": "Find best frames",
        "scanning": "Processing…",
        "save_selected": "Save selected…",
        "save_all": "Save all…",
        "collage": "Contact sheet",
        "select_all": "Select all",
        "clear_sel": "Clear",
        "preset_label": "Quality",
        "preset_fast": "Fast",
        "preset_balanced": "Balanced",
        "preset_thorough": "Thorough",
        "cancel_process": "Cancel",
        "cancelled": "Processing cancelled.",
        "cancel_upload": "Cancel upload",
        "scrub": "Scrub…",
        "sort_by": "Sort",
        "sort_score": "Score",
        "sort_time": "Time",
        "sort_faces": "Faces",
        "hide_label": "Hide",
        "hide_dark": "Dark",
        "hide_blur": "Blur",
        "preview": "Photo results",
        "no_preview": "No preview yet.",
        "no_candidates": "No results.",
        "preview_fail_card": "(preview failed)",
        "card_meta": "{score:.0f} · {time}",
        "scrub_title": "Scrub frame",
        "scrub_add": "Add this frame",
        "scrub_added": "Frame added @ {time}",
        "scrub_need_video": "Choose a video first.",
        "video_preview": "Video preview",
        "video_preview_hint": "",
        "video_preview_empty": "Video preview appears after processing.",
        "video_open_fail": "Could not open the video.",
        "capture_frame": "Capture this frame",
        "capture_need_temp": "Temporary storage is not ready yet. Run a scan or choose a video first.",
        "settings_btn": "Settings",
        "settings_panel_title": "Settings and export",
        "settings_done": "Done",
        "filmstrip": "Results (by time)",
        "filmstrip_empty": "",
        "viewer_exit_fs": "Exit",
        "landing_title": "Drag and drop a video",
        "landing_sub": "or choose a file from your computer",
        "landing_ready": "Video ready to process",
        "landing_meta": "{dur}",
        "processing_title": "Processing video…",
        "processing_hint": "Processing continues in the background.",
        "processing_pct": "{pct}%",
        "ctx_preview": "Larger preview",
        "ctx_delete": "Remove from results",
        "ctx_select": "Select",
        "ctx_deselect": "Deselect",
        "tip_bar": "",
        "ready": "",
        "ready_new": "",
        "status_ready_named": "{name}",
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
            "Pick the best frames using sharpness, exposure,\n"
            "contrast, and color — with crop presets, manual capture,\n"
            "contact sheets, and WebP export.\n\n"
            "Open source · MIT License\n"
            "{url}\n\n"
            "© Dark-StarFace"
        ),
        "howto_title": "How to use Darklyra",
        "howto_step1_title": "Upload a video",
        "howto_step1_body": "Drag a video onto the start screen, or press Choose file.",
        "howto_step2_title": "Adjust if needed",
        "howto_step2_body": "Open Settings for result count, filters, crop, and save format.",
        "howto_step3_title": "Find best frames",
        "howto_step3_body": "Pick a quality preset, then start. Wait until processing finishes.",
        "howto_step4_title": "Review results",
        "howto_step4_body": "When done, the video preview and result strip appear.",
        "howto_step5_title": "Select and save",
        "howto_step5_body": (
            "Click to select, double-click or right-click for a larger preview, "
            "then save selected frames or everything."
        ),
        "howto_tip_title": "Processing note",
        "howto_tip_body": (
            "Longer videos or Thorough quality take more time. "
            "For a quick test, start with Fast or Balanced."
        ),
        "howto_ok": "Got it",
        "tip_1": "",
        "tip_2": "",
        "tip_3": "",
        "lang_changed": "Language switched to English.",
        "wait_busy": "Please wait until the current job finishes.",
        "need_video": "Please upload or choose a video file first.",
        "bad_number": "Settings must be valid numbers.",
        "bad_settings": "Please check the numeric settings.",
        "pick_one": "Select at least one image first.",
        "pick_video": "Choose video",
        "filetype_video": "Video",
        "filetype_all": "All files",
        "save_dir_title": "Choose a folder to save images",
        "saved_n": "Saved {n} file(s) to:\n{path}",
        "saved_status": "Saved {n} file(s) → {path}",
        "open_folder_q": "Open the destination folder?",
        "collage_title": "Save contact sheet",
        "open_collage_q": "Open the contact sheet now?",
        "not_video": "This is not a supported video file.",
        "dnd_fail": "Drag and drop failed:\n{error}",
        "open_preview_fail": "Could not open preview:\n{error}",
        "selected_count": "Selected {n} / {total}",
        "no_results": "",
        "preview_ready": "{n} frames ready{extra}",
        "filter_extra": " · {n} removed by filters",
        "scanning_status": "Processing…",
        "failed": "Something went wrong.",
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
