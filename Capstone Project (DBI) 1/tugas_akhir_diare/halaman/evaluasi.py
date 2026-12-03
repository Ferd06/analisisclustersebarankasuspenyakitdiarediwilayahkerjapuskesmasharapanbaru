"""Tahap 6. Model Evaluation dan perbandingan K-Means vs K-Medoids."""
import pandas as pd
import streamlit as st

from analisis import (bandingkan_dua_indeks, data_silhouette, jalankan_clustering, silhouette_aman, tafsir_silhouette, uji_shapiro)
from galat import GalatData
from komponen import banner, kartu
from layanan import butuh_data, evaluasi_cache, klaster_cache, stabilitas_cache
from pengaturan import BIRU, HIJAU, ORANYE, UNGU
from visualisasi import grafik


def halaman_evaluasi(tahun):
    banner("✅", f"Tahap Model Evaluation - {tahun}",
           "Mengevaluasi dan membandingkan K-Means dan K-Medoids dengan Silhouette Coefficient, DBI, dan stabilitas bootstrap", HIJAU)
    rekap = butuh_data(tahun)["rekap"]
    ss = st.session_state
    k = ss["k_pilihan"]
    scaler = ss.get("scaler", "standard")
    try:
        h, e = klaster_cache(rekap, k, scaler=scaler), evaluasi_cache(rekap, k, scaler=scaler)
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

    a, b = st.columns(2)
    a.plotly_chart(grafik.pie_cluster(h["kmeans"]["profil"], judul="Distribusi RT - K-Means"), use_container_width=True)
    b.plotly_chart(grafik.pie_cluster(h["kmedoids"]["profil"], judul="Distribusi RT - K-Medoids"), use_container_width=True)

    st.markdown("### Silhouette Diagram (k terpilih)")
    ds_k = data_silhouette(h["xs"], h["tabel"]["label_kmeans"].values, h["tabel"]["kategori_kmeans"].values)
    ds_m = data_silhouette(h["xs"], h["tabel"]["label_kmedoids"].values, h["tabel"]["kategori_kmedoids"].values)
    if ds_k is None:
        st.info("Diagram Silhouette K-Means tidak dapat dibuat.")
    else:
        st.plotly_chart(grafik.silhouette_diagram(ds_k, f"Silhouette per RT - K-Means (k={k})", sk),
                        use_container_width=True, key="sil_sel_kmeans")
    if ds_m is None:
        st.info("Diagram Silhouette K-Medoids tidak dapat dibuat.")
    else:
        st.plotly_chart(grafik.silhouette_diagram(ds_m, f"Silhouette per RT - K-Medoids (k={k})", sm),
                        use_container_width=True, key="sil_sel_kmedoids")

    st.markdown("### Peta Kerawanan RT (K-Means)")
    import os
    geo_path = r"c:\Users\Asus Gk\Downloads\rt_georeferensi.geojson"
    if not os.path.exists(geo_path):
        st.info("File GeoJSON tidak ditemukan; peta tidak dapat ditampilkan.")
    else:
        import folium
        import json
        from streamlit.components.v1 import html as st_html

        with open(geo_path, encoding="utf-8") as f:
            geo = json.load(f)
        mapping = {}
        for _, r in h["tabel"].iterrows():
            mapping[(str(r["kelurahan"]), str(r["rt_teks"]))] = r["kategori_kmeans"]

        def style_function(feature):
            props = feature.get("properties") or {}
            rt = props.get("rt")
            rt_key = str(rt).zfill(2) if rt is not None and str(rt).isdigit() else (str(rt) if rt is not None else None)
            kategori = mapping.get((str(props.get("kelurahan") or ""), rt_key))
            color = {"Rendah": "#2E9E5B", "Sedang": "#F2C230", "Tinggi": "#D64545"}.get(kategori, "#94A3B8")
            return {"fillColor": color, "color": "white", "weight": 0.5, "fillOpacity": 0.55}

        lats = []
        lons = []
        for ft in geo.get("features", []):
            props = ft.get("properties") or {}
            rt = props.get("rt")
            rt_key = str(rt).zfill(2) if rt is not None and str(rt).isdigit() else (str(rt) if rt is not None else None)
            if (str(props.get("kelurahan") or ""), rt_key) not in mapping:
                continue
            coords = ft.get("geometry", {}).get("coordinates") or []
            pts = []

            def flat(c):
                if isinstance(c, (list, tuple)):
                    if c and isinstance(c[0], (int, float)):
                        pts.append(c)
                    else:
                        for x in c:
                            flat(x)

            flat(coords)
            if pts:
                lats.append(sum(p[1] for p in pts) / len(pts))
                lons.append(sum(p[0] for p in pts) / len(pts))

        center_lat = sum(lats) / len(lats) if lats else -0.54
        center_lon = sum(lons) / len(lons) if lons else 117.10
        m = folium.Map(location=[center_lat, center_lon], zoom_start=13, tiles="OpenStreetMap", attr="Map data: OpenStreetMap")
        m.add_child(folium.GeoJson(data=geo, style_function=style_function))
        m.add_child(folium.LayerControl())
        st_html(m._repr_html_(), height=600)
        st.caption("Peta interaktif Leaflet (Folium) untuk kerawanan RT berdasarkan K-Means.")

    st.markdown("### Uji Stabilitas Cluster (Bootstrap)")
    try:
        stab = stabilitas_cache(rekap, k, scaler=scaler)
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
