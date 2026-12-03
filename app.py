"""Titik masuk aplikasi Streamlit: sidebar, navigasi tahapan, dan pemanggilan halaman.

Logika berat dipisahkan ke modul lain:
- pengaturan.py  : konstanta dan teks tetap
- pembacaan.py   : membaca file Excel
- pembersihan.py : validasi, cleaning, rekap per RT
- analisis.py    : clustering, evaluasi, uji statistik
- layanan.py     : caching dan akses data sesi
- halaman/       : tampilan tiap tahap
"""
import streamlit as st

# Re-ekspor fungsi inti agar tetap dapat dipakai dari app.py (termasuk oleh tes).
from analisis import (ATRIBUT, bandingkan_dua_indeks, cek_kelayakan, data_silhouette, dbi_aman,
                      evaluasi_per_k, hitung_elbow, jalankan_clustering, jalankan_kmeans,
                      jalankan_kmedoids, kandidat_siku, siapkan_matriks, silhouette_aman,
                      stabilitas_bootstrap, tafsir_silhouette, uji_shapiro, uji_wilcoxon)
from galat import GalatData
from halaman.eda import halaman_eda
from halaman.evaluasi import halaman_evaluasi
from halaman.feature import halaman_feature
from halaman.modeling import halaman_modeling
from halaman.preparation import halaman_preparation
from halaman.understanding import halaman_acquisition, halaman_business, halaman_understanding
from layanan import (ambil_data, butuh_data, evaluasi_cache, klaster_cache, mulai, siapkan,
                     stabilitas_cache)
from pembacaan import (baca_excel_mentah, bentuk_tabel, daftar_sheet, deteksi_pemetaan,
                       deteksi_struktur)
from pembersihan import (ALASAN, KODE_UMUR, baca_alamat, batas_bulan, buat_rekap, daftar_rt, hitung_umur,
                         ke_tanggal, nama_periode, nama_wilayah_luar, rapikan, samarkan, validasi_data)
from pengaturan import (BALITA_MAKS_UMUR, BULAN_AKHIR, BULAN_AWAL, BULAN_ID, CSS, HIJAU, KELURAHAN_RT,
                        KATA_JUDUL, MERAH, NAMA_BULAN, NAV, ORANYE, PERAN, POLA_KOLOM, STATUS_PERIODE,
                        STATUS_VALID, STATUS_VERIF, STATUS_WILAYAH, TAHUN, UMUR_MAKS_WAJAR, UNGU, WAJIB)
from visualisasi import grafik


def sidebar():
    ss = st.session_state
    st.sidebar.markdown("### 📊 Clustering Diare per RT di Wilayah Kerja Puskesamas Harapan Baru")
    st.sidebar.markdown("**📁 Upload Data REGIST PISP**")
    st.sidebar.caption("Format `.xlsx`. File diproses lokal dan tidak dikirim ke mana pun.")
    for t in TAHUN:
        berkas = st.sidebar.file_uploader(f"File REGIST PISP {t} (.xlsx)", type=["xlsx"], key=f"up_{t}_{ss['reset']}")
        if berkas is not None and (t not in ss["file"] or ss["file"][t]["nama"] != berkas.name):
            ss["file"][t] = {"nama": berkas.name, "isi": berkas.getvalue()}
            ss["sheet"].pop(t, None)
            ss["pm_manual"].pop(t, None)
        if t in ss["file"]:
            mb = len(ss["file"][t]["isi"]) / (1024 * 1024)
            st.sidebar.caption(f"📄 {ss['file'][t]['nama']} · {mb:.1f} MB")
    if st.sidebar.button("🗑 Reset / Ganti File", use_container_width=True):
        for kunci in ("file", "sheet", "pm_manual"):
            ss[kunci].clear()
        ss["reset"] += 1
        st.rerun()
    st.sidebar.divider()
    tahun = st.sidebar.radio("Tahun Periode", TAHUN, horizontal=True,
                             help="Kedua tahun diproses terpisah. Berlaku untuk semua tahap.")
    st.sidebar.divider()
    st.sidebar.markdown("**Navigasi Tahapan**")
    nav = st.sidebar.radio("Navigasi Tahapan", NAV, label_visibility="collapsed")
    st.sidebar.caption("Data diproses di komputer ini saja. NIK dan nama tidak ditampilkan.")
    return nav, tahun


def main():
    st.set_page_config(page_title="Clustering Kasus Diare per RT", page_icon="📊", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    mulai()
    nav, tahun = sidebar()
    if nav == NAV[0]:
        halaman_understanding(tahun)
    elif nav == NAV[1]:
        halaman_preparation(tahun)
    elif nav == NAV[2]:
        halaman_eda(tahun)
    elif nav == NAV[3]:
        halaman_feature(tahun)
    elif nav == NAV[4]:
        halaman_modeling(tahun)
    else:
        halaman_evaluasi(tahun)


if __name__ == "__main__":
    main()
