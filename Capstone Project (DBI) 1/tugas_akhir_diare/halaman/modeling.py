"""Tahap 5. Data Modeling: K-Means dan K-Medoids."""
import streamlit as st

from galat import GalatData
from komponen import banner, kartu
from layanan import butuh_data, klaster_cache, populasi_cache
from pengaturan import BIRU, HIJAU, MERAH, ORANYE, UNGU
from visualisasi import grafik


def _blok_metode(tab, nama, kunci, param, h, k):
    with tab:
        if kunci == "kmeans":
            elbow_df, siku = h["elbow"], h["siku"]
            judul_elbow = "Metode Elbow (K-Means)"
        else:
            elbow_df, siku = h["elbow_medoids"], h["siku_medoids"]
            judul_elbow = "Metode Elbow (K-Medoids)"
        st.plotly_chart(grafik.elbow(elbow_df, siku, judul=judul_elbow, k_terpilih=k), use_container_width=True, key=f"elbow_{kunci}")
        st.dataframe(elbow_df.round(3), hide_index=True)
        if siku is not None:
            st.write(f"Kandidat titik siku: **k = {siku}**. Ini hanya petunjuk"
                     + (f"; k = {k} yang dipilih berbeda dari kandidat ini."
                        if siku != k else " dan sama dengan k yang dipilih."))
        st.caption(f"Elbow untuk {nama}; inertia = total jarak titik ke pusat clusternya. Untuk K-Medoids lihat juga Silhouette dan DBI per k di tahap 6.")
        st.caption(f"Parameter {nama}: k={k}, {param}. Matriks input sama dengan metode lainnya.")
        profil = h[kunci]["profil"]
        kartu([(int(r["jumlah_rt"]), f"RT {r['kategori']}", {"Rendah": HIJAU, "Sedang": ORANYE, "Tinggi": MERAH}.get(r["kategori"], BIRU))
               for _, r in profil.iterrows()])
        st.dataframe(profil[["kategori", f"label_{kunci}", "jumlah_rt", "rata_balita", "rata_non_balita", "rata_total", "median_total"]]
                     .rename(columns={f"label_{kunci}": "label_asli_algoritma"}).round(2), hide_index=True, use_container_width=True)
        st.caption("Kategori ditentukan dari rata-rata total kasus (nilai asli) tiap cluster, naik dari Rendah ke Tinggi; "
                   "nomor label algoritma tidak dipakai sebagai urutan.")
        for w in h[kunci]["peringatan"]:
            st.warning(w)
        if h[kunci]["medoid"] is not None:
            st.markdown("**Medoid** (RT yang menjadi pusat cluster):")
            st.dataframe(h[kunci]["medoid"], hide_index=True, use_container_width=True)


def halaman_modeling(tahun):
    banner("🧩", f"Tahap Data Modeling - {tahun}",
           "Mengelompokkan RT yang memiliki kasus dengan K-Means dan K-Medoids menjadi kategori Rendah, Sedang, dan Tinggi", MERAH)
    rekap = butuh_data(tahun)["rekap"]
    ss = st.session_state
    scaler = ss.get("scaler", "standard")
    k = int(st.selectbox("Jumlah cluster (k)", [2, 3, 4, 5, 6], index=ss["k_pilihan"] - 2,
                         help="Rancangan penelitian: 3 kelompok (Rendah, Sedang, Tinggi)."))
    ss["k_pilihan"] = k
    try:
        h = klaster_cache(rekap, k, scaler=scaler)
    except GalatData as e:
        st.error(f"Clustering tidak dapat dijalankan: {e}")
        st.stop()
    kartu([(len(h["tabel"]), "RT dalam Clustering", BIRU), (h["n_nol"], "RT Nol Kasus (tidak diikutkan)", "#94A3B8"),
           (k, "Jumlah Cluster (k)", ORANYE), ("Balita + Non-balita", "Atribut (StandardScaler)", UNGU)])
    t = st.tabs(["1️⃣ K-Means", "2️⃣ K-Medoids", "3️⃣ Hasil per RT", "4️⃣ Klaster Wilayah (Kemiripan)"])
    _blok_metode(t[0], "K-Means", "kmeans", "random_state=42, n_init=10, init=k-means++", h, k)
    _blok_metode(t[1], "K-Medoids", "kmedoids", "random_state=42, metode PAM, init=k-medoids++, jarak Euclidean", h, k)
    with t[2]:
        kolom = ["kelurahan", "rt_teks", "kasus_balita", "kasus_non_balita", "total_kasus", "label_kmeans", "kategori_kmeans",
                 "label_kmedoids", "kategori_kmedoids"]
        st.dataframe(h["tabel"][kolom], hide_index=True, use_container_width=True, height=420)
        st.download_button("Unduh hasil clustering (CSV)", h["tabel"][kolom].to_csv(index=False).encode("utf-8-sig"),
                           f"hasil_clustering_{tahun}.csv", "text/csv")

    with t[3]:
        st.markdown("### Klaster Wilayah (Kemiripan RT) - Harapan Baru")
        pop = populasi_cache(ss["file"][tahun]["isi"], versi=2) if tahun in ss["file"] else None
        if pop is None:
            st.info("Data populasi tidak tersedia; tidak dapat menampilkan klaster wilayah.")
        else:
            df_wilayah = pop[pop["kelurahan"] == "Harapan Baru"].copy()
            df_wilayah = df_wilayah.dropna(subset=["rt", "wilayah"])
            grup_counts = df_wilayah.groupby("wilayah")["rt"].nunique().reset_index(name="jumlah_rt")
            st.dataframe(grup_counts, use_container_width=True)
            st.plotly_chart(grafik.batang_kelompok(grup_counts, judul="Jumlah RT per Kelompok Wilayah (HB)"), use_container_width=True)
