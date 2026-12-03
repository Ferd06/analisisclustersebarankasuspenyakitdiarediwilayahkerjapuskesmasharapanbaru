"""Tahap 4. Feature Engineering: pembentukan atribut dan normalisasi."""
import pandas as pd
import streamlit as st

from analisis import ATRIBUT
from komponen import banner, kartu
from layanan import butuh_data, populasi_cache
from pengaturan import BIRU, HIJAU, MERAH, ORANYE, UNGU
from visualisasi import grafik


def halaman_feature(tahun):
    banner("🧬", f"Tahap Feature Engineering - {tahun}",
           "Membentuk atribut clustering dan menormalkan skala agar kedua atribut setara", UNGU)
    rekap = butuh_data(tahun)["rekap"]
    bk = rekap[rekap["total_kasus"] > 0].reset_index(drop=True)
    kartu([(len(bk), "RT dengan kasus (fitur dipakai)", BIRU),
           (len(rekap) - len(bk), "RT nol kasus (tidak diikutkan)", "#94A3B8"),
           (len(ATRIBUT), "Atribut clustering", HIJAU),
           ("StandardScaler", "Metode normalisasi", ORANYE)])
    tabs = st.tabs(["🧱 Pembentukan Fitur", "⚖️ Normalisasi & Scaler", "📊 Incidence Rate (IR)"])
    with tabs[0]:
        st.dataframe(pd.DataFrame({
            "Fitur": ["kasus_balita", "kasus_non_balita", "total_kasus"],
            "Sumber": ["Rekap RT dari umur < 5 tahun", "Rekap RT dari umur ≥ 5 tahun", "Penjumlahan dua atribut"],
            "Dipakai clustering": ["Ya", "Ya", "Tidak (hanya ringkasan)"],
        }), hide_index=True, use_container_width=True)
        st.caption("Atribut clustering adalah jumlah kasus balita dan non-balita per RT. total_kasus hanya untuk ringkasan "
                   "dan penentuan kategori, bukan atribut tambahan.")
    with tabs[1]:
        ss = st.session_state
        ss.setdefault("scaler", "standard")
        pilihan = st.selectbox("Scaler yang dipakai untuk clustering", ["standard", "robust"],
                               index=0 if ss["scaler"] == "standard" else 1, key="scaler_sel")
        if pilihan != ss["scaler"]:
            ss["scaler"] = pilihan
            st.rerun()
        st.plotly_chart(grafik.boxplot_scaler(rekap, scaler=ss["scaler"], judul=ss["scaler"].capitalize()),
                        use_container_width=True)
        st.caption("Box plot per atribut: nilai asli vs hasil normalisasi scaler terpilih.")
    with tabs[2]:
        ss = st.session_state
        pop = populasi_cache(ss["file"][tahun]["isi"], versi=2) if tahun in ss["file"] else None
        if pop is None or len(pop) == 0:
            st.info("Data populasi per RT tidak tersedia; IR tidak dapat dihitung.")
            return
        rekap_ir = rekap.merge(pop, on=["kelurahan", "rt"], how="left")
        rekap_ir = rekap_ir[rekap_ir["populasi"].notna() & (rekap_ir["populasi"] > 0)].copy()
        if len(rekap_ir) == 0:
            st.info("Populasi per RT tidak cocok dengan rekap; IR tidak dapat dihitung.")
            return
        kel_ir = st.selectbox("Filter kelurahan (IR)", ["Semua", "Harapan Baru", "Rapak Dalam"], key="ir_kel")
        if kel_ir != "Semua":
            rekap_ir = rekap_ir[rekap_ir["kelurahan"] == kel_ir].copy()
        if len(rekap_ir) == 0:
            st.info("Tidak ada data IR untuk kelurahan ini.")
            return
        rekap_ir["ir"] = rekap_ir["total_kasus"] / rekap_ir["populasi"] * 1000.0
        rekap_ir["rt_teks"] = rekap_ir["rt"].map(lambda x: f"{int(x):02d}")
        rata_ir = float(rekap_ir["ir"].mean())
        median_ir = float(rekap_ir["ir"].median())
        top_ir_row = rekap_ir.sort_values("ir", ascending=False).iloc[0]
        kartu([(f"{rata_ir:.2f}", "Rata-rata IR (per 1000)", BIRU),
               (f"{median_ir:.2f}", "Median IR (per 1000)", HIJAU),
               (f"{top_ir_row['kelurahan']} RT {int(top_ir_row['rt']):02d}", "RT dengan IR Tertinggi", MERAH)])
        st.plotly_chart(grafik.bar_ir_top(rekap_ir, 10), use_container_width=True)
        st.plotly_chart(grafik.scatter_populasi_kasus(rekap_ir), use_container_width=True)
        with st.expander("Lihat Tabel Lengkap Perhitungan Incidence Rate"):
            st.dataframe(rekap_ir[["kelurahan", "rt_teks", "total_kasus", "populasi", "ir"]].round(4),
                         hide_index=True, use_container_width=True)