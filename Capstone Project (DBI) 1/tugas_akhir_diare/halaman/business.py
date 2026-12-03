"""Tahap Business Understanding: latar belakang, rumusan masalah, tujuan, dan solusi."""
import pandas as pd
import streamlit as st

from komponen import banner, kartu
from pengaturan import BIRU, KELURAHAN_RT


def halaman_business(tahun, tampil_banner=True):
    if tampil_banner:
        banner("🎯", "Tahap Business Understanding",
               "Latar belakang, permasalahan, dan tujuan penelitian clustering sebaran kasus diare per RT", BIRU, ukuran="1.9rem")
    t = st.tabs(["📍 Latar Belakang", "❓ Rumusan Masalah", "🎯 Tujuan", "💡 Solusi"])
    with t[0]:
        st.write("Pengelolaan data kasus diare berbasis wilayah RT di wilayah kerja Puskesmas Harapan Baru, yang mencakup "
                 "Kelurahan Harapan Baru dan Kelurahan Rapak Dalam, menghadapi tantangan signifikan terkait identifikasi "
                 "tingkat kerawanan antarwilayah. Data kasus yang tercatat masih disajikan secara rekapitulasi sederhana per "
                 "kelurahan, belum dikelompokkan berdasarkan tingkat kerawanan per RT, serta penentuan prioritas wilayah "
                 "penyuluhan yang masih bersifat subjektif menyebabkan alokasi sumber daya Promkes belum sepenuhnya tepat "
                 "sasaran. Kondisi ini semakin kompleks mengingat kedua kelurahan tersebut terbagi ke dalam puluhan Rukun "
                 "Tetangga (RT), yaitu 43 RT di Kelurahan Harapan Baru dan sejumlah RT di Kelurahan Rapak Dalam, dengan "
                 "karakteristik jumlah kasus dan kelompok usia penderita (balita maupun non-balita) yang berbeda-beda "
                 "antarwilayah, sehingga dibutuhkan pendekatan yang lebih sistematis dan berbasis data.")
        st.write("Penelitian ini menawarkan solusi berupa Analisis Klaster Sebaran Kasus Diare per Wilayah RT dengan "
                 "pendekatan Metode K-Means Clustering. K-Means digunakan untuk mengelompokkan wilayah RT ke dalam kategori "
                 "kerawanan tinggi, sedang, dan rendah berdasarkan jumlah kasus dan kelompok usia penderita, sehingga pola "
                 "sebaran diare antarwilayah dapat diidentifikasi secara sistematis. Sebagai bentuk validasi tambahan, hasil "
                 "K-Means Clustering dibandingkan dengan K-Medoids Clustering untuk mengevaluasi konsistensi dan ketahanan "
                 "hasil klasterisasi terhadap kemungkinan data ekstrem (outlier) pada tingkat RT. Elbow Method dan Silhouette "
                 "Coefficient diterapkan untuk menentukan jumlah klaster yang optimal serta mengukur validitas hasil "
                 "pengelompokan dari kedua metode tersebut. Hasil klasterisasi terbaik selanjutnya divisualisasikan dalam "
                 "bentuk peta kerawanan wilayah (choropleth map) menggunakan QGIS, sehingga dapat menjadi acuan bagi petugas "
                 "Promkes dalam menentukan prioritas wilayah penyuluhan kesehatan secara lebih tepat sasaran.")
        st.dataframe(pd.DataFrame({"Kelurahan": list(KELURAHAN_RT) + ["Total"],
                                   "Jumlah RT": list(KELURAHAN_RT.values()) + [sum(KELURAHAN_RT.values())]}),
                     hide_index=True, use_container_width=True)
    with t[1]:
        st.markdown("1. Bagaimana karakteristik sebaran kasus diare di wilayah RT Kelurahan Harapan Baru dan Rapak Dalam "
                    "berdasarkan data historis, ditinjau dari jumlah kasus dan kelompok usia penderita?\n"
                    "2. Bagaimana menentukan jumlah klaster optimal dan mengukur validitas hasil klasterisasi dari kedua metode tersebut?\n"
                    "3. Bagaimana hasil klasterisasi K-Means dibandingkan K-Medoids untuk menentukan metode yang menghasilkan "
                    "pengelompokan yang lebih valid?\n"
                    "4. Bagaimana hasil klasterisasi terbaik dapat divisualisasikan dalam bentuk peta kerawanan wilayah "
                    "(choropleth map) untuk mendukung rekomendasi prioritas penyuluhan Promkes?")
    with t[2]:
        st.markdown("1. Mengelompokkan RT menjadi kategori **Rendah, Sedang, dan Tinggi** berdasarkan jumlah kasus balita dan non-balita.\n"
                    "2. Membandingkan hasil **K-Means** dan **K-Medoids**.\n"
                    "3. Mengevaluasi kualitas cluster dengan **Silhouette Coefficient** dan **Davies-Bouldin Index (DBI)**.")
    with t[3]:
        st.info("Bagian solusi akan diisi nanti.")