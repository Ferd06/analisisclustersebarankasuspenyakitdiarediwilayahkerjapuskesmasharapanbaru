"""Tahap 1. Data Understanding: latar belakang, tujuan, dan isi file mentah."""
import pandas as pd
import streamlit as st

from komponen import banner, kartu, peran_kolom, samarkan_kolom, tanggal_id
from layanan import ambil_data
from pengaturan import BIRU, HIJAU, KELURAHAN_RT, NAV, ORANYE, PERAN, UNGU


def halaman_business(tampil_banner=True):
    if tampil_banner:
        banner("🎯", "Tahap 1. Data Understanding",
               "Latar belakang, permasalahan, dan tujuan penelitian clustering sebaran kasus diare per RT", BIRU)
    st.markdown("### 📍 Latar Belakang")
    st.write("Penelitian ini dilakukan pada **wilayah kerja Puskesmas Harapan Baru** yang mencakup dua kelurahan. "
             "Unit analisisnya adalah **RT** (rukun tetangga), bukan pasien. Data bersumber dari register **REGIST PISP** "
             "tahun 2025 dan 2026, periode **Januari sampai Agustus** pada masing-masing tahun.")
    st.dataframe(pd.DataFrame({"Kelurahan": list(KELURAHAN_RT) + ["Total"],
                               "Jumlah RT": list(KELURAHAN_RT.values()) + [sum(KELURAHAN_RT.values())]}),
                 hide_index=True, use_container_width=True)
    st.info("✍️ **Bagian yang perlu Anda lengkapi sendiri:** latar belakang epidemiologi diare (angka kejadian, kelompok umur "
            "yang rentan, kebijakan Puskesmas) beserta sumber kutipannya. Bagian itu tidak diisi aplikasi agar tidak ada "
            "klaim yang tidak bersumber.")
    st.markdown("### ❓ Rumusan Masalah (contoh, sesuaikan dengan proposal)")
    st.markdown("1. Bagaimana RT di wilayah kerja Puskesmas Harapan Baru dapat dikelompokkan berdasarkan jumlah kasus diare balita "
                "dan non-balita?\n2. Bagaimana hasil pengelompokan K-Means dibandingkan dengan K-Medoids berdasarkan "
                "Silhouette Coefficient dan Davies-Bouldin Index (DBI)?")
    st.markdown("### 🎯 Tujuan")
    st.markdown("1. Mengelompokkan RT menjadi kategori **Rendah, Sedang, dan Tinggi** berdasarkan jumlah kasus balita dan non-balita.\n"
                "2. Membandingkan hasil **K-Means** dan **K-Medoids**.\n"
                "3. Mengevaluasi kualitas cluster dengan **Silhouette Coefficient** dan **Davies-Bouldin Index (DBI)**.")
    st.markdown("### 🧭 Alur Aplikasi")
    st.dataframe(pd.DataFrame({
        "Tahap": NAV,
        "Isi": ["Latar belakang, tujuan, sumber data, isi file mentah, dan info kolom",
                "Cleaning, perbandingan, log, dan rekap kasus per RT",
                "Sebaran kasus balita dan non-balita per RT",
                "Pembentukan atribut clustering dan normalisasi (StandardScaler)",
                "Elbow, K-Means, K-Medoids, kategori Rendah/Sedang/Tinggi",
                "Silhouette, DBI, stabilitas bootstrap, dan perbandingan metode"]}),
        hide_index=True, use_container_width=True)
    st.markdown("### 📏 Aturan Data yang Dipakai")
    st.markdown("- Periode: **Januari–Agustus**, berdasarkan **Tanggal Mulai Sakit**.\n"
                "- RT dan kelurahan diambil dari **Alamat Lengkap**. Alamat yang menyebut tempat lain (bukan Harapan Baru atau Rapak Dalam) berstatus **Di Luar Cakupan Wilayah**.\n"
                "- Balita = umur **< 5 tahun**; non-balita = umur 5 tahun ke atas. Umur tidak diketahui tidak dimasukkan ke kelompok mana pun.\n"
                "- Atribut clustering: jumlah kasus balita dan non-balita per RT (StandardScaler).\n"
                "- **RT tanpa kasus tidak diikutkan dalam clustering**, tetapi tetap tampil di rekap 72 RT.\n"
                "- Tahun 2025 dan 2026 dianalisis **terpisah**.")


def halaman_acquisition(tahun, tampil_banner=True):
    if tampil_banner:
        banner("📥", f"Data Acquisition - {tahun}", "Mengumpulkan data kasus diare dari register REGIST PISP Puskesmas Harapan Baru", HIJAU)
    ss = st.session_state
    d = ambil_data(tahun)
    if d is None:
        st.info(f"Belum ada data {tahun}. Unggah file REGIST PISP {tahun} pada kolom **Upload Data** di sidebar.")
        return
    if len(d["sheets"]) > 1:
        pilih = st.selectbox("Sheet yang digunakan", d["sheets"], index=d["sheets"].index(d["sheet"]))
        if pilih != d["sheet"]:
            ss["sheet"][tahun] = pilih
            st.rerun()
    if d["kurang"]:
        st.warning("Sebagian kolom wajib tidak dikenali otomatis. Pilih kolom yang sesuai:")
        manual = dict(ss["pm_manual"].get(tahun, {}))
        for p in d["kurang"]:
            pil = st.selectbox(PERAN[p], ["(pilih kolom)"] + d["kolom"], key=f"pm_{tahun}_{p}")
            if pil != "(pilih kolom)":
                manual[p] = pil
        if st.button("Terapkan pemetaan kolom", type="primary") and all(p in manual for p in d["kurang"]):
            ss["pm_manual"][tahun] = manual
            st.rerun()
        return
    data = d["hv"]["data"]
    mentah = d["tabel"].loc[data["baris_excel"]]
    tgl = data["tgl_sakit"].dropna()
    periode = f"{tanggal_id(tgl.min())} - {tanggal_id(tgl.max())}" if len(tgl) else "-"
    kartu([(f"{len(mentah):,}", "Total Baris Data Mentah", HIJAU), (len(d["kolom"]), "Jumlah Kolom Asli", BIRU),
           ("REGIST PISP", "Sumber", ORANYE), (periode, "Rentang Tanggal Mulai Sakit", UNGU)])
    st.info(f"**Sumber data:** register REGIST PISP Puskesmas Harapan Baru, file '{ss['file'][tahun]['nama']}' (sheet '{d['sheet']}'). "
            "Tabel di bawah adalah **isi file apa adanya**: belum ada pembersihan, belum ada pemilihan periode, belum ada rekap. "
            "Seluruh pengolahan dilakukan di Tahap 2. NIK dan nama pasien disamarkan pada tampilan.")
    t1, t2 = st.tabs(["📋 Isi File Mentah", "📑 Info Kolom"])
    with t1:
        cari = st.text_input("🔍 Cari di seluruh kolom (NIK dan nama tidak dapat dicari):")
        tampil = samarkan_kolom(mentah)
        if cari.strip():
            tampil = tampil[tampil.astype(str).apply(lambda s: s.str.contains(cari.strip(), case=False, regex=False)).any(axis=1)]
        st.dataframe(tampil.astype(str), use_container_width=True, height=420)
        st.caption(f"Menampilkan {len(tampil):,} dari {len(mentah):,} baris | {len(d['kolom'])} kolom asli | baris judul Excel {d['baris_judul']}, data mulai baris {d['baris_data']}")
    with t2:
        peran = peran_kolom(d["pemetaan"])
        info = pd.DataFrame({"Nama kolom": d["kolom"],
                             "Terisi": [int(mentah[k].notna().sum()) for k in d["kolom"]],
                             "Kosong": [int(mentah[k].isna().sum()) for k in d["kolom"]],
                             "Peran dalam analisis": [PERAN[peran[k]].split(" (")[0].split(" -")[0] if k in peran else "Tidak dipakai (dibuang saat cleaning)"
                                                      for k in d["kolom"]]})
        st.dataframe(info, hide_index=True, use_container_width=True)


def halaman_understanding(tahun):
    banner("🎯", f"Tahap 1. Data Understanding - {tahun}",
           "Latar belakang, tujuan, sumber data, dan isi file mentah REGIST PISP", BIRU)
    halaman_business(tampil_banner=False)
    st.divider()
    halaman_acquisition(tahun, tampil_banner=False)
