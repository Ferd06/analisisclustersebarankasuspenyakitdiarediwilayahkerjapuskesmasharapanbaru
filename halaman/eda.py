"""Tahap 3. Exploratory Data Analysis (EDA)."""
import pandas as pd
import streamlit as st

from analisis import uji_shapiro
from komponen import banner, kartu
from layanan import butuh_data
from pembersihan import batas_bulan
from pengaturan import BIRU, HIJAU, ORANYE, UNGU
from visualisasi import grafik


def insight_eda(rekap):
    """Kalimat ringkasan yang seluruh angkanya dihitung dari data."""
    total = int(rekap["total_kasus"].sum())
    if total == 0:
        return ["Tidak ada kasus tercatat pada periode ini."]
    bk = rekap[rekap["total_kasus"] > 0]
    bal = int(rekap["kasus_balita"].sum())
    top = rekap.sort_values("total_kasus", ascending=False).iloc[0]
    kecil = int((bk["total_kasus"] <= 2).sum())
    per_kel = rekap.groupby("kelurahan")["total_kasus"].sum()
    return [f"**Distribusi umur:** dari {total} kasus, balita {bal} ({100 * bal / total:.1f}%) dan non-balita {total - bal} ({100 * (total - bal) / total:.1f}%).",
            f"**Sebaran RT:** {len(bk)} dari {len(rekap)} RT memiliki kasus; {len(rekap) - len(bk)} RT tanpa kasus tercatat.",
            f"**RT kasus terbanyak:** {top['kelurahan']} RT {top['rt_teks']} dengan {int(top['total_kasus'])} kasus.",
            f"**Besaran kasus:** pada RT yang memiliki kasus, median total {bk['total_kasus'].median():.1f} dan maksimum {int(bk['total_kasus'].max())}; "
            f"{kecil} RT ({100 * kecil / len(bk):.0f}%) hanya memiliki 1-2 kasus sehingga banyak RT bernilai sama.",
            "**Per kelurahan:** " + "; ".join(f"{k} {int(v)} kasus" for k, v in per_kel.items()) + "."]


def halaman_eda(tahun):
    banner("📊", f"Tahap 3. Exploratory Data Analysis (EDA) - {tahun}",
           "Menganalisis sebaran kasus balita dan non-balita per RT sebelum clustering", UNGU)
    rekap = butuh_data(tahun)["rekap"]
    bk = rekap[rekap["total_kasus"] > 0]
    kartu([(int(rekap["total_kasus"].sum()), "Total Kasus", HIJAU), (int(rekap["kasus_balita"].sum()), "Kasus Balita", BIRU),
           (int(rekap["kasus_non_balita"].sum()), "Kasus Non-balita", ORANYE), (len(bk), "RT Memiliki Kasus", UNGU),
           (len(rekap) - len(bk), "RT Nol Kasus", "#94A3B8")])
    st.markdown("### 🎯 Ringkasan Insight EDA")
    st.info("\n\n".join(f"{i}. {t}" for i, t in enumerate(insight_eda(rekap), start=1)))
    if len(bk) == 0:
        return
    # Histogram + KDE dengan filter kelurahan dan usia (satu baris)
    c1, c2 = st.columns(2)
    kel_hist = c1.selectbox("Filter kelurahan (Histogram + KDE)", ["Semua", "Harapan Baru", "Rapak Dalam"], key="hist_kel")
    usia_hist = c2.selectbox("Filter usia (Histogram + KDE)", ["Semua", "Balita", "Non-balita"], key="hist_usia")
    kolom_hist = "total_kasus" if usia_hist == "Semua" else ("kasus_balita" if usia_hist == "Balita" else "kasus_non_balita")
    bk_hist = bk if kel_hist == "Semua" else bk[bk["kelurahan"] == kel_hist]
    bk_hist = bk_hist[bk_hist[kolom_hist] > 0] if usia_hist != "Semua" else bk_hist
    if len(bk_hist) == 0:
        st.info("Tidak ada RT dengan kasus pada filter ini.")
    else:
        st.plotly_chart(grafik.histogram_kde(bk_hist, kolom=kolom_hist), use_container_width=True)

    # Box plot & Violin plot dengan filter kelurahan khusus
    kel_box = st.selectbox("Filter kelurahan (Box/Violin)", ["Semua", "Harapan Baru", "Rapak Dalam"], key="box_kel")
    rekap_box = rekap if kel_box == "Semua" else rekap[rekap["kelurahan"] == kel_box]
    st.plotly_chart(grafik.boxplot_umur(rekap_box), use_container_width=True)
    st.plotly_chart(grafik.violin_umur(rekap_box), use_container_width=True)
    st.plotly_chart(grafik.korelasi(rekap_box, metode="spearman"), use_container_width=True, key="korelasi_box")

    # Filter kelurahan untuk normalitas/QQ/trend (mengikuti filter box/violin)
    # kel_box sudah didefinisikan di atas
    bk_qq = bk if kel_box == "Semua" else bk[bk["kelurahan"] == kel_box]
    st.markdown("### 🔔 Normalitas Total Kasus per RT")
    sh_total = uji_shapiro(bk_qq["total_kasus"]) if len(bk_qq) else None
    # kotak statistik (di atas QQ plot)
    if sh_total is None:
        st.info("Shapiro-Wilk tidak dapat dihitung: perlu minimal 3 RT dengan nilai berbeda.")
    else:
        kartu([(f"{sh_total['W']:.3f}", "Statistik W Shapiro-Wilk", BIRU),
               (f"{sh_total['pvalue']:.4f}", "p-value", HIJAU),
               (sh_total["n"], "Jumlah RT diuji", ORANYE),
               ("Normal" if sh_total["pvalue"] >= 0.05 else "Tidak normal", "Kesimpulan 5%", UNGU)])
        if sh_total["pvalue"] < 0.05:
            st.warning("Pada taraf 5%, sebaran total kasus per RT tidak normal (tolak H0 normalitas).")
        else:
            st.info("Pada taraf 5%, tidak cukup bukti sebaran total kasus per RT tidak normal.")
    # QQ plot untuk total, balita, dan non-balita
    c1, c2, c3 = st.columns(3)
    c1.plotly_chart(grafik.qq_plot(bk_qq["total_kasus"], "QQ Plot Total Kasus per RT", "Total kasus per RT"),
                    use_container_width=True)
    c2.plotly_chart(grafik.qq_plot(bk_qq["kasus_balita"], "QQ Plot Kasus Balita per RT", "Kasus balita per RT"),
                    use_container_width=True)
    c3.plotly_chart(grafik.qq_plot(bk_qq["kasus_non_balita"], "QQ Plot Kasus Non-balita per RT", "Kasus non-balita per RT"),
                    use_container_width=True)
    st.caption("Diuji pada RT yang memiliki kasus. Data berupa hitungan bulat dan banyak nilai kembar, "
               "sehingga uji normalitas mudah menolak; QQ plot dipakai sebagai pendamping.")
    st.dataframe(pd.DataFrame({"Total kasus": bk_qq["total_kasus"].describe()}).round(2), use_container_width=True)

    # Tren kasus per bulan (multi-line) mengikuti filter kelurahan
    data = butuh_data(tahun)["hv"]["data"]
    masuk = data[data["masuk"]]
    if kel_box != "Semua":
        masuk = masuk[masuk["kelurahan"] == kel_box]
    awal, akhir = batas_bulan(tahun)
    months = list(range(awal, akhir + 1))
    balita_counts = []
    nonbalita_counts = []
    for m in months:
        sub = masuk[masuk["tgl_sakit"].dt.month == m]
        balita_counts.append(int((sub["kelompok"] == "Balita").sum()))
        nonbalita_counts.append(int((sub["kelompok"] == "Non-balita").sum()))
    trend_df = pd.DataFrame({"bulan": months, "Balita": balita_counts, "Non-balita": nonbalita_counts})
    st.markdown("### 📈 Tren Kasus per Bulan")
    st.plotly_chart(grafik.trend_multi_bulanan(trend_df, f"Tren Kasus {tahun} per Bulan"), use_container_width=True)
    st.markdown("### 🏘 Ringkasan per Kelurahan")
    g = rekap.groupby("kelurahan").agg(jumlah_rt=("rt", "size"), rt_berkasus=("total_kasus", lambda s: int((s > 0).sum())),
                                       kasus_balita=("kasus_balita", "sum"), kasus_non_balita=("kasus_non_balita", "sum"),
                                       total_kasus=("total_kasus", "sum")).reset_index()
    g["rt_nol_kasus"] = g["jumlah_rt"] - g["rt_berkasus"]
    st.dataframe(g, hide_index=True, use_container_width=True)
    st.caption("Catatan: jumlah kasus per kelompok umur tidak dapat disimpulkan sebagai tingkat risiko karena data jumlah penduduk per kelompok umur tidak tersedia.")
