"""Konstanta dan pengaturan tetap aplikasi.

Semua nilai yang tidak berubah selama aplikasi berjalan diletakkan di sini agar
mudah ditinjau dan tidak tersebar di banyak modul.
"""

KELURAHAN_RT = {"Harapan Baru": 43, "Rapak Dalam": 29}          # jumlah RT resmi: total 72 RT
# Ejaan yang diizinkan. Nama lain TIDAK disamakan hanya karena mirip.
ALIAS_KELURAHAN = {"harapan baru": "Harapan Baru", "harpan baru": "Harapan Baru", "harapn baru": "Harapan Baru",
                   "harapan barau": "Harapan Baru", "rapak dalam": "Rapak Dalam"}
BULAN_ID = {"januari": 1, "pebruari": 2, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7,
            "agustus": 8, "september": 9, "oktober": 10, "nopember": 11, "november": 11, "desember": 12,
            "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "agu": 8, "agt": 8, "ags": 8,
            "sep": 9, "sept": 9, "okt": 10, "nov": 11, "des": 12}
BULAN_AWAL, BULAN_AKHIR = 1, 8                                   # periode analisis: Januari - Agustus
UMUR_MAKS_WAJAR = 110
BALITA_MAKS_UMUR = 4                                             # balita = umur < 5 tahun (0-4 tahun)

STATUS_VALID = "Valid"
STATUS_VERIF = "Perlu Verifikasi"
STATUS_PERIODE = "Tidak Masuk Periode"
STATUS_WILAYAH = "Di Luar Cakupan Wilayah"

# Kolom Excel yang dipakai (selain ini dibuang saat pembersihan).
PERAN = {"alamat": "Alamat Lengkap (sumber RT dan kelurahan)", "tgl_lahir": "Tanggal Lahir",
         "tgl_sakit": "Tanggal Mulai Sakit (penentu periode)", "umur_file": "Umur (tahun) - opsional",
         "nik": "NIK - opsional (hanya untuk mendeteksi data ganda)"}
WAJIB = ["alamat", "tgl_lahir", "tgl_sakit"]
POLA_KOLOM = {"alamat": [r"alamat lengkap"], "tgl_lahir": [r"tanggal lahir", r"tgl\.? lahir"],
              "tgl_sakit": [r"mulai sakit"], "umur_file": [r"umur.*tahun", r"^umur$"], "nik": [r"^nik$", r"\bnik\b"]}
KATA_JUDUL = ["nik", "nama", "tanggal lahir", "alamat", "kunjungan", "umur", "diagnosis", "mulai sakit"]

TAHUN = (2025, 2026)

NAV = ["1. Business Understanding", "2. Data Understanding", "3. Data Preparation", "4. Exploratory Data Analysis (EDA)",
       "5. Feature Engineering", "6. Data Modeling", "7. Model Evaluation"]
HIJAU, BIRU, ORANYE, UNGU, MERAH = "#22C55E", "#3B82F6", "#F59E0B", "#A855F7", "#EF4444"
NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
CSS = """<style>
html, body, [class*="css"]{font-family:Inter, "Segoe UI", system-ui, sans-serif}
.block-container{padding-top:1.4rem;padding-bottom:3rem;max-width:1380px}
h1, h2, h3{letter-spacing:-.015em}
.banner{padding:16px 20px;border-radius:12px;border-left:5px solid var(--w);
        background:linear-gradient(90deg, rgba(128,128,128,.18), rgba(128,128,128,.06));margin-bottom:16px}
.banner h2{margin:0;font-size:1.35rem;padding:0}.banner p{margin:6px 0 0;font-size:.86rem;opacity:.82}
.kartu{border:2px solid;border-radius:12px;padding:12px 10px;text-align:center;background:rgba(128,128,128,.10);
       margin-bottom:8px;min-height:92px;display:flex;flex-direction:column;justify-content:center;
       overflow-wrap:anywhere;transition:transform .15s ease, background .15s ease}
.kartu:hover{transform:translateY(-1px);background:rgba(128,128,128,.16)}
.kartu .nilai{font-size:1.55rem;font-weight:700;line-height:1.25;font-variant-numeric:tabular-nums}
.kartu .label{font-size:.78rem;opacity:.85;margin-top:2px}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{margin-bottom:.35rem}
[data-testid="stSidebar"] .stButton button{width:100%}
.stButton button, .stDownloadButton button{border-radius:10px;font-weight:600}
.stTabs [data-baseweb="tab-list"]{gap:6px}
.stTabs [data-baseweb="tab"]{border-radius:8px 8px 0 0;padding:8px 14px}
[data-testid="stDataFrame"]{border-radius:10px;overflow:hidden}
[data-testid="stPlotlyChart"]{border-radius:10px;overflow:hidden}
hr{margin:1rem 0;opacity:.35}
</style>"""
