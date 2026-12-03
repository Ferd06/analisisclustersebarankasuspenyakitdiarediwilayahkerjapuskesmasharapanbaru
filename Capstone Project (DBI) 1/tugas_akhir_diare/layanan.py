"""Layanan data bersama: caching pemrosesan, akses data, dan status sesi."""
import streamlit as st
from analisis import (dbi_aman, evaluasi_per_k, jalankan_clustering, silhouette_aman,
                      stabilitas_bootstrap)
from galat import GalatData
from pembacaan import baca_excel_mentah, baca_populasi, bentuk_tabel, daftar_sheet, deteksi_pemetaan, deteksi_struktur
from pembersihan import buat_rekap, validasi_data
from pengaturan import WAJIB


def _pilih_sheet_regist(isi, sheets, sheet, tahun):
    """Pilih sheet yang benar-benar memuat struktur REGIST PISP.

    Urutan prioritas: sheet pilihan pengguna, sheet bernama tahun, lalu sheet lain.
    File 2025 memuat sheet penduduk di depan, sehingga sheet pertama tidak selalu data kasus.
    """
    urut = []
    if sheet in sheets:
        urut.append(sheet)
    if str(tahun) in sheets and str(tahun) not in urut:
        urut.append(str(tahun))
    urut += [s for s in sheets if s not in urut]
    for s in urut:
        try:
            mentah = baca_excel_mentah(isi, s)
        except GalatData:
            continue
        judul, awal = deteksi_struktur(mentah)
        if judul is not None and awal is not None:
            return s, mentah, judul, awal
    raise GalatData("Baris judul/data tidak ditemukan. Pastikan file berformat REGIST PISP (memuat kolom NIK, Nama, "
                    "Tanggal Lahir, Alamat, Tanggal Mulai Sakit).")


@st.cache_data(show_spinner="Membaca data populasi...")
def populasi_cache(isi, versi=2):
    return baca_populasi(isi)


@st.cache_data(show_spinner="Membaca dan membersihkan data...")
def siapkan(isi, tahun, sheet, pm_manual):
    sheets = daftar_sheet(isi)
    sheet, mentah, judul, awal = _pilih_sheet_regist(isi, sheets, sheet, tahun)
    tabel = bentuk_tabel(mentah, judul, awal)
    pemetaan = deteksi_pemetaan(list(tabel.columns))
    for peran, kolom in pm_manual:
        if kolom in tabel.columns:
            pemetaan[peran] = kolom
    hasil = {"sheets": sheets, "sheet": sheet, "baris_judul": judul, "baris_data": awal, "kolom": list(tabel.columns),
             "pemetaan": pemetaan, "kurang": [p for p in WAJIB if not pemetaan[p]]}
    if hasil["kurang"]:
        return hasil
    hv = validasi_data(tabel, pemetaan, tahun)
    hasil.update(tabel=tabel, hv=hv, rekap=buat_rekap(hv["data"]))
    return hasil


@st.cache_data(show_spinner="Menjalankan K-Means dan K-Medoids...")
def klaster_cache(rekap, k, scaler="standard"):
    return jalankan_clustering(rekap, k, scaler=scaler)


@st.cache_data(show_spinner="Menghitung evaluasi Silhouette dan DBI...")
def evaluasi_cache(rekap, k, scaler="standard"):
    h = jalankan_clustering(rekap, k, scaler=scaler)
    sk = silhouette_aman(h["xs"], h["tabel"]["label_kmeans"].values)
    sm = silhouette_aman(h["xs"], h["tabel"]["label_kmedoids"].values)
    dk = dbi_aman(h["xs"], h["tabel"]["label_kmeans"].values)
    dm = dbi_aman(h["xs"], h["tabel"]["label_kmedoids"].values)
    return {"kmeans": sk, "kmedoids": sm, "dbi_kmeans": dk, "dbi_kmedoids": dm, "per_k": evaluasi_per_k(h["xs"])}


@st.cache_data(show_spinner="Menguji stabilitas cluster (bootstrap)...")
def stabilitas_cache(rekap, k, scaler="standard"):
    h = jalankan_clustering(rekap, k, scaler=scaler)
    return stabilitas_bootstrap(h["xs"], k)


def ambil_data(tahun):
    """Data tahun terpilih; None bila belum ada file. Kesalahan ditampilkan lalu halaman dihentikan."""
    ss = st.session_state
    if tahun not in ss["file"]:
        return None
    try:
        return siapkan(ss["file"][tahun]["isi"], tahun, ss["sheet"].get(tahun), tuple(sorted(ss["pm_manual"].get(tahun, {}).items())))
    except GalatData as e:
        st.error(str(e))
    except Exception as e:
        st.error(f"File tidak dapat diproses: {e}")
    st.stop()


def butuh_data(tahun):
    d = ambil_data(tahun)
    if d is None:
        st.info(f"Belum ada data {tahun}. Unggah file REGIST PISP {tahun} pada kolom **Upload Data** di sidebar.")
        st.stop()
    if d["kurang"]:
        st.warning("Kolom wajib belum dikenali. Lengkapi pemetaan kolom di tahap **1. Data Understanding**.")
        st.stop()
    ss = st.session_state
    if ss.get("capped", {}).get(tahun, False):
        r = d["rekap"].copy()
        for kol in ["kasus_balita", "kasus_non_balita", "total_kasus"]:
            q1 = r[kol].quantile(0.25); q3 = r[kol].quantile(0.75); iqr = q3 - q1
            lo = q1 - 1.5 * iqr; hi = q3 + 1.5 * iqr
            r[kol] = r[kol].clip(lower=lo, upper=hi)
        d = dict(d)
        d["rekap"] = r
    return d


def mulai():
    ss = st.session_state
    ss.setdefault("file", {})
    ss.setdefault("sheet", {})
    ss.setdefault("pm_manual", {})
    ss.setdefault("reset", 0)
    ss.setdefault("k_pilihan", 3)
    ss.setdefault("capped", {})
    ss.setdefault("scaler", "standard")
