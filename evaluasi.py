"""Tahap 6. Model Evaluation dan perbandingan K-Means vs K-Medoids."""
import pandas as pd
import streamlit as st

from analisis import (bandingkan_dua_indeks, data_silhouette, tafsir_silhouette, uji_shapiro)
from galat import GalatData
from komponen import banner, kartu
from layanan import butuh_data, evaluasi_cache, klaster_cache, stabilitas_cache
from pengaturan import BIRU, HIJAU, ORANYE, UNGU
from visualisasi import grafik


def halaman_evaluasi(tahun):
    banner("✅", f"Tahap 6. Model Evaluation - {tahun}",
           "Mengevaluasi dan membandingkan K-Means dan K-Medoids dengan Silhouette Coefficient, DBI, dan stabilitas bootstrap", HIJAU)
    rekap = butuh_data(tahun)["rekap"]
    k = st.session_state["k_pilihan"]
    try:
        h, e = klaster_cache(rekap, k), evaluasi_cache(rekap, k)
    except GalatData as ex:
        st.error(f"Evaluasi tidak dapat dihitung: {ex}")
        st.stop()
    (sk, pk), (sm, pm) = e["kmeans"], e["kmedoids"]
    (dk, qk), (dm, qm) = e["dbi_kmeans"], e["dbi_kmedoids"]
    f = lambda v: f"{v:.3f}" if v is not None else "-"
    selisih = lambda a, b: f"{a - b:+.3f}" if a is not None and b is not None else "-"
    st.markdown("#### Silhouette Coefficient (lebih besar lebih baik)")
    kartu([(f(sk), "Silhouette K-Means", BIRU), (f(sm), "Silhouette K-Medoids", HIJAU),
           (selisih(sk, sm), "Selisih (K-Means - K-Medoids)", ORANYE), (f"{k} (n={len(h['tabel'])} RT)", "Jumlah cluster dan RT", UNGU)])
    st.write(f"**Silhouette K-Means:** {tafsir_silhouette(sk)} {pk}")
    st.write(f"**Silhouette K-Medoids:** {tafsir_silhouette(sm)} {pm}")
    st.plotly_chart(grafik.bandingkan_silhouette(sk, sm), use_container_width=True)
    st.markdown("#### Davies-Bouldin Index (lebih kecil lebih baik)")
    kartu([(f(dk), "DBI K-Means", BIRU), (f(dm), "DBI K-Medoids", HIJAU),
           (selisih(dk, dm), "Selisih (K-Means - K-Medoids)", ORANYE), ("0 = ideal", "Arah penilaian DBI", UNGU)])
    st.write(f"{qk} {qm}".strip() or "DBI dihitung pada matriks terstandar yang sama untuk kedua metode.")
    st.success(bandingkan_dua_indeks(sk, sm, dk, dm))
    for nama, kunci in (("K-Means", "kmeans"), ("K-Medoids", "kmedoids")):
        kecil = h[kunci]["profil"][h[kunci]["profil"]["jumlah_rt"] <= 2]
        if len(kecil):
            st.warning(f"{nama}: cluster {', '.join(kecil['kategori'])} hanya berisi {', '.join(str(int(x)) for x in kecil['jumlah_rt'])} RT, "
                       "sehingga nilai kedua indeks untuk cluster tersebut kurang dapat diandalkan.")
    st.plotly_chart(grafik.bandingkan_dbi(dk, dm), use_container_width=True)
    st.info("Silhouette mengukur kekompakan dan keterpisahan tiap RT (-1 sampai 1). DBI membandingkan sebaran di dalam cluster dengan jarak antar "
            "cluster, dan tidak punya ambang baku: dipakai untuk membandingkan, bukan untuk menyatakan bagus atau buruk. Nilai yang lebih baik pada "
            "satu indeks tidak otomatis berarti metode terbaik dalam semua aspek. Karena jumlah kasus per RT kecil dan berupa bilangan bulat, "
            "banyak titik berimpit sehingga kedua indeks perlu ditafsirkan hati-hati.")
    st.markdown("### Tabel Perbandingan Metrik")
    st.dataframe(pd.DataFrame({
        "Metode": ["K-Means", "K-Medoids"],
        "Silhouette (lebih besar lebih baik)": [sk, sm],
        "DBI (lebih kecil lebih baik)": [dk, dm],
    }).round(3), hide_index=True, use_container_width=True)
    st.markdown("### Diagram Silhouette per RT (K-Means vs K-Medoids)")
    ds_k = data_silhouette(h["xs"], h["tabel"]["label_kmeans"].values, h["tabel"]["kategori_kmeans"].values)
    ds_m = data_silhouette(h["xs"], h["tabel"]["label_kmedoids"].values, h["tabel"]["kategori_kmedoids"].values)
    if ds_k is None:
        st.info("Diagram Silhouette K-Means tidak dapat dibuat (cluster tidak memenuhi syarat).")
    else:
        st.plotly_chart(grafik.silhouette_diagram(ds_k, "Silhouette per RT - K-Means", sk), use_container_width=True)
    if ds_m is None:
        st.info("Diagram Silhouette K-Medoids tidak dapat dibuat (cluster tidak memenuhi syarat).")
    else:
        st.plotly_chart(grafik.silhouette_diagram(ds_m, "Silhouette per RT - K-Medoids", sm), use_container_width=True)
    st.caption("Setiap batang adalah satu RT; batang di bawah nol berarti RT tersebut lebih dekat ke cluster lain. "
               "Garis putus-putus adalah Silhouette rata-rata metode tersebut.")
    st.markdown("### Scatter Plot Hasil Clustering")
    st.plotly_chart(grafik.sebar(h["tabel"], "kategori_kmeans", f"K-Means {tahun}"), use_container_width=True)
    st.plotly_chart(grafik.sebar(h["tabel"], "kategori_kmedoids", f"K-Medoids {tahun}"), use_container_width=True)
    st.caption("Satu titik = satu RT yang memiliki kasus; titik dengan nilai sama saling menutupi. Sumbu memakai jumlah kasus asli.")
    st.markdown("### Uji Stabilitas Cluster (Bootstrap)")
    try:
        stab = stabilitas_cache(rekap, k)
        km, kd = stab["kmeans"], stab["kmedoids"]
        f = lambda v: "-" if v is None else f"{v:.3f}"
        kartu([(f(km["mean"]), "Stabilitas K-Means (ARI)", BIRU),
               (f(kd["mean"]), "Stabilitas K-Medoids (ARI)", HIJAU),
               (f(km["std"]), "Simpangan baku K-Means", ORANYE),
               (f(kd["std"]), "Simpangan baku K-Medoids", UNGU)])
        st.caption(f"ARI rata-rata dari {km['n']} iterasi bootstrap RT (1 = sangat stabil). "
                   "Nilai tinggi menunjukkan pengelompokan konsisten terhadap resampling data.")
    except GalatData as ex:
        st.warning(f"Uji stabilitas tidak dapat dihitung: {ex}")
    st.markdown("### Normalitas Selisih Balita - Non-balita (Shapiro-Wilk)")
    selisih_umur = (rekap["kasus_balita"].astype(float) - rekap["kasus_non_balita"].astype(float))
    sh_selisih = uji_shapiro(selisih_umur)
    if sh_selisih is None:
        st.info("Shapiro-Wilk tidak dapat dihitung: perlu minimal 3 RT dengan selisih berbeda.")
    else:
        kartu([(f"{sh_selisih['W']:.3f}", "Statistik W Shapiro-Wilk", BIRU),
               (f"{sh_selisih['pvalue']:.4f}", "p-value", HIJAU),
               (sh_selisih["n"], "Jumlah RT diuji", ORANYE),
               ("Normal" if sh_selisih["pvalue"] >= 0.05 else "Tidak normal", "Kesimpulan 5%", UNGU)])
        if sh_selisih["pvalue"] < 0.05:
            st.warning("Pada taraf 5%, selisih kasus balita - non-balita tidak normal (tolak H0 normalitas). "
                       "Uji Wilcoxon tetap sah karena tidak mensyaratkan normalitas.")
        else:
            st.info("Pada taraf 5%, tidak cukup bukti selisih kasus balita - non-balita tidak normal.")
        st.plotly_chart(grafik.qq_plot(selisih_umur, "QQ Plot Selisih Balita - Non-balita", "Selisih kasus per RT"),
                        use_container_width=True)
        st.caption("QQ plot memakai seluruh RT (termasuk selisih nol) untuk melihat bentuk distribusi; "
                   "uji Wilcoxon di atas mengabaikan selisih nol. Data hitungan bulat membuat titik cenderung berkelompok.")
    st.markdown("### Silhouette dan DBI untuk Beberapa Nilai k")
    if len(e["per_k"]):
        st.plotly_chart(grafik.silhouette_per_k(e["per_k"]), use_container_width=True)
        st.plotly_chart(grafik.dbi_per_k(e["per_k"]), use_container_width=True)
        st.dataframe(e["per_k"].round(3), hide_index=True, use_container_width=True)
        st.caption("Dipakai sebagai pertimbangan memilih k (Silhouette: lebih besar lebih baik; DBI: lebih kecil lebih baik). Nilai dapat membaik "
                   "pada k besar karena cluster hanya berisi RT bernilai sama; pertimbangkan juga kemudahan interpretasi tiga kategori "
                   "(Rendah, Sedang, Tinggi).")
