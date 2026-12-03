"""Tahap 2. Data Preparation: cleaning, log, dan rekap per RT."""
import pandas as pd
import streamlit as st

from komponen import banner, kartu, peran_kolom, samarkan_kolom
from layanan import butuh_data
from pembersihan import batas_bulan, nama_periode
from pengaturan import (HIJAU, KELURAHAN_RT, MERAH, ORANYE, STATUS_VALID, STATUS_VERIF,
                        STATUS_WILAYAH, UNGU)
from visualisasi import grafik


def halaman_preparation(tahun):
    banner("🛠", f"Tahap Data Preparation - {tahun}",
           f"Membersihkan data, memilih periode {nama_periode(tahun)}, dan merekap kasus per RT", ORANYE, ukuran="1.9rem")
    d = butuh_data(tahun)
    hv, rekap, tabel = d["hv"], d["rekap"], d["tabel"]
    data, r = hv["data"], hv["ringkasan"]
    kartu([(f"{r['baris']:,}", "Data Mentah", "#94A3B8"), (r["status"][STATUS_VALID], "Data Bersih (Valid)", HIJAU),
           (r["status"][STATUS_VERIF], "Perlu Verifikasi", MERAH), (r["status"][STATUS_WILAYAH], "Di Luar Wilayah", UNGU)])
    t = st.tabs(["1️⃣ Data Sebelum Cleaning", "2️⃣ Proses Cleaning", "3️⃣ Data Sesudah Cleaning", "4️⃣ Perbandingan Visual",
                  "5️⃣ Log Perubahan", "6️⃣ Rekap per RT"])
    with t[0]:
        st.markdown("#### Data Sebelum Cleaning")
        pakai = [k for k in peran_kolom(d["pemetaan"])]
        st.caption(f"Hanya {len(pakai)} dari {len(d['kolom'])} kolom yang dipakai analisis; kolom lain dibuang. "
                   "Nilai di bawah belum diubah sama sekali.")
        st.dataframe(samarkan_kolom(tabel.loc[data["baris_excel"], pakai]).astype(str), use_container_width=True, height=420)
    with t[1]:
        st.markdown("#### Proses Cleaning")
        st.markdown("1. **Baca & deteksi struktur** file REGIST PISP (baris judul & data).\n"
                    "2. **Pemetaan kolom** ke peran (alamat, tgl lahir, tgl sakit, umur, NIK).\n"
                    "3. **Validasi per baris**: alamat, RT/kelurahan, tanggal, tahun, bulan periode, umur.\n"
                    "4. **Status**: Valid, Perlu Verifikasi, Tidak Masuk Periode, Di Luar Wilayah.\n"
                    "5. **Normalisasi alamat** (spasi, ejaan kelurahan) dicatat di log.\n"
                    "6. **Rekap per RT** (72 RT) dari baris berstatus Valid.")
    with t[2]:
        st.markdown("#### Data Sesudah Cleaning")
        st.caption("Setiap baris diberi status. Hanya baris **Valid** yang dipakai untuk rekap dan clustering. "
                   "Baris lain tidak dihapus dari tabel ini dan alasannya dicantumkan.")
        f1, f2 = st.columns(2)
        status = f1.multiselect("Filter status", [STATUS_VALID, STATUS_VERIF, STATUS_WILAYAH], default=[STATUS_VALID])
        masalah = f2.multiselect("Filter jenis masalah", sorted(r["masalah"]))
        v = data[data["status"].isin(status)] if status else data
        if masalah:
            v = v[v["alasan"].map(lambda s: any(m in s for m in masalah))]
        if len(r["wilayah_luar"]):
            st.markdown("**Wilayah di luar cakupan yang terbaca dari Alamat Lengkap** (periksa apakah ada salah ketik nama Harapan Baru / Rapak Dalam):")
            st.dataframe(r["wilayah_luar"], hide_index=True, use_container_width=True)
        st.dataframe(v[["baris_excel", "kelurahan", "rt", "wilayah_luar", "tgl_sakit", "umur", "kelompok", "status", "alasan", "catatan"]],
                     hide_index=True, use_container_width=True, height=420)
        st.caption(f"{len(v):,} baris ditampilkan.")
    with t[3]:
        st.markdown("#### Perbandingan Visual - Sebelum vs Sesudah Cleaning")
        a, b = st.columns(2)
        a.plotly_chart(grafik.bandingkan_volume(len(data), int(data["masuk"].sum())), use_container_width=True)
        per = pd.DataFrame({"kelurahan": list(KELURAHAN_RT)})
        per["sebelum"] = [int((data["kelurahan"] == k).sum()) for k in per["kelurahan"]]
        per["sesudah"] = [int(((data["kelurahan"] == k) & data["masuk"]).sum()) for k in per["kelurahan"]]
        b.plotly_chart(grafik.bandingkan_kelurahan(per), use_container_width=True)
        tak = int(data["kelurahan"].isna().sum())
        st.caption("Perhitungan per kelurahan hanya untuk baris yang kelurahannya terbaca dari alamat"
                   + (f" ({tak} baris tidak terbaca kelurahannya)." if tak else "."))
        st.dataframe(pd.DataFrame({"Kondisi": ["Sebelum cleaning (data mentah)", "Sesudah cleaning (Valid)"],
                                   "Total baris": [len(data), int(data["masuk"].sum())],
                                    "Keterangan": ["Semua baris yang terisi", f"{nama_periode(tahun)}, wilayah dan umur valid"]}),
                     hide_index=True, use_container_width=True)
        st.write("Baris dikecualikan: " + (", ".join(f"{s} = {n}" for s, n in data.loc[~data["masuk"], "status"].value_counts().items()) or "tidak ada"))
    with t[4]:
        st.markdown("#### Log Perubahan Data")
        st.caption("Nilai awal tidak pernah ditimpa. NIK hanya tampil 4 digit terakhir.")
        st.dataframe(hv["log"], hide_index=True, use_container_width=True, height=420)
        st.download_button("Unduh log (CSV)", hv["log"].to_csv(index=False).encode("utf-8-sig"), f"log_pembersihan_{tahun}.csv", "text/csv")
    with t[5]:
        st.markdown("#### Rekapitulasi Kasus per RT")
        kartu([(f"{len(rekap)} dari 72", "RT dipetakan", "#3B82F6"), (int((rekap["total_kasus"] == 0).sum()), "RT nol kasus tercatat", "#94A3B8"),
               (int(rekap["status_kelengkapan"].str.startswith("Belum").sum()), "RT belum lengkap", MERAH),
               (int(data["masuk"].sum()), "Total kasus", HIJAU)])
        kel = st.selectbox("Kelurahan", ["Semua"] + list(KELURAHAN_RT))
        tampil = rekap if kel == "Semua" else rekap[rekap["kelurahan"] == kel]
        st.dataframe(tampil.drop(columns=["rt"]), hide_index=True, use_container_width=True, height=380)
        st.download_button("Unduh rekap (CSV)", rekap.to_csv(index=False).encode("utf-8-sig"), f"rekap_rt_{tahun}.csv", "text/csv")
        st.plotly_chart(grafik.batang_rt(tampil, f"Kasus per RT {tahun}"), use_container_width=True)