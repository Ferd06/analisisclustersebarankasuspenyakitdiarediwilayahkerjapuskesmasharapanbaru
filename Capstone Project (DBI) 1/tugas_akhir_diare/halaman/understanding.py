"""Tahap Data Understanding: isi file mentah REGIST PISP."""
import pandas as pd
import streamlit as st

from komponen import banner, kartu, peran_kolom, samarkan_kolom, tanggal_id
from layanan import ambil_data, populasi_cache, siapkan
from pembacaan import baca_excel_mentah
from pengaturan import BIRU, HIJAU, ORANYE, PERAN, UNGU


def halaman_acquisition(tahun, tampil_banner=True):
    if tampil_banner:
        banner("📥", f"Tahap Data Understanding - {tahun}",
               "Mengumpulkan data kasus diare dari register REGIST PISP Puskesmas Harapan Baru", HIJAU, ukuran="1.9rem")
    ss = st.session_state
    ss.setdefault("sheet_view", {})
    d = ambil_data(tahun)
    if d is None:
        st.info(f"Belum ada data {tahun}. Unggah file REGIST PISP {tahun} pada kolom **Upload Data** di sidebar.")
        return
    view_sheet = ss["sheet_view"].get(tahun, d["sheet"])
    if len(d["sheets"]) > 1:
        pilih = st.selectbox("Sheet yang ditampilkan (hanya Tahap 1)", d["sheets"],
                             index=d["sheets"].index(view_sheet) if view_sheet in d["sheets"] else 0)
        if pilih != view_sheet:
            ss["sheet_view"][tahun] = pilih
            st.rerun()
    view_sheet = ss["sheet_view"].get(tahun, d["sheet"])
    if view_sheet != d["sheet"]:
        # Coba proses sebagai REGIST; jika bukan, tampilkan mentah apa adanya
        try:
            d_view = siapkan(ss["file"][tahun]["isi"], tahun, view_sheet,
                             tuple(sorted(ss["pm_manual"].get(tahun, {}).items())))
            if d_view is not None:
                d = d_view
        except Exception:
            pass
        if d is None or d.get("sheet") != view_sheet:
            # Tampilkan raw mentah dari sheet terpilih
            try:
                mentah_raw = baca_excel_mentah(ss["file"][tahun]["isi"], view_sheet)
            except Exception as e:
                st.error(str(e))
                st.stop()
            st.info(f"Sheet '{view_sheet}' ditampilkan apa adanya (bukan data REGIST).")
            cari = st.text_input("🔍 Cari di seluruh kolom:")
            tampil = mentah_raw
            if cari.strip():
                tampil = tampil[tampil.astype(str).apply(lambda s: s.str.contains(cari.strip(), case=False, regex=False)).any(axis=1)]
            st.dataframe(tampil.astype(str), use_container_width=True, height=420)
            st.caption(f"Menampilkan {len(tampil):,} dari {len(mentah_raw):,} baris.")
            # populasi expander
            pop = populasi_cache(ss["file"][tahun]["isi"], versi=2)
            if pop is not None and len(pop):
                with st.expander("Data Populasi per RT (sheet penduduk)"):
                    st.dataframe(pop, hide_index=True, use_container_width=True)
            return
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
    cari = st.text_input("🔍 Cari di seluruh kolom (NIK dan nama tidak dapat dicari):")
    tampil = samarkan_kolom(mentah)
    if cari.strip():
        tampil = tampil[tampil.astype(str).apply(lambda s: s.str.contains(cari.strip(), case=False, regex=False)).any(axis=1)]
    st.dataframe(tampil.astype(str), use_container_width=True, height=420)
    st.caption(f"Menampilkan {len(tampil):,} dari {len(mentah):,} baris | {len(d['kolom'])} kolom asli | baris judul Excel {d['baris_judul']}, data mulai baris {d['baris_data']}")
    pop = populasi_cache(ss["file"][tahun]["isi"], versi=2) if tahun in ss["file"] else None
    if pop is not None and len(pop):
        with st.expander("Data Populasi per RT (sheet penduduk)"):
            st.dataframe(pop, hide_index=True, use_container_width=True)


def halaman_understanding(tahun):
    banner("🎯", f"Tahap Data Understanding - {tahun}",
           "Pengumpulan koleksi data awal dan proses pengenalan data untuk mengenal nature data yang akan dipakai", BIRU, ukuran="1.9rem")
    halaman_acquisition(tahun, tampil_banner=False)