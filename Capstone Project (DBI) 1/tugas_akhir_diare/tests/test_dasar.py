"""Tes ringkas. SEMUA DATA DI SINI ADALAH DATA DUMMY untuk menguji aturan, bukan data penelitian."""
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import app  # noqa: E402

PM = {"alamat": "alamat", "tgl_lahir": "lahir", "tgl_sakit": "sakit", "umur_file": None, "nik": "nik"}


def tabel_dummy():
    baris = [  # nik, lahir, sakit, alamat
        ("1" * 16, "2023-01-01", "2025-01-10", "Rt 01 Harapan Baru"),            # 16 balita, valid
        ("2" * 16, "1990-05-05", "2025-02-05", "Rt 01 Rapak Dalam"),             # 17 non-balita, valid
        ("3" * 16, "1990-05-05", "2025-03-05", "Rt 05 Luar Wilayah"),            # 18 luar wilayah
        ("4" * 16, "1990-05-05", "2025-03-06", "Rt 99 Harapan Baru"),            # 19 RT di luar cakupan
        ("5" * 16, None, "2025-04-04", "Rt 02 Harapan Baru"),                    # 20 umur tidak diketahui
        ("6" * 16, "1990-05-05", "2025-10-01", "Rt 03 Harapan Baru"),            # 21 sekarang masuk periode (2025 Jan-Des)
        ("7" * 16, "1990-05-05", "2015-07-01", "Rt 04 Harapan Baru"),            # 22 tahun salah ketik
        ("8" * 16, "2000-01-01", "2025-05-01", "Rt  06   HARAPAN  baru"),        # 23 spasi/kapital
        ("8" * 16, "2000-01-01", "2025-06-01", "Rt 06 Harapan Baru"),            # 24 NIK berulang, tanggal beda
        ("9" * 16, "2020-06-01", "2025-06-01", "Rt 08 Rapak Dalam"),             # 25 tepat 5 tahun
        ("1" * 15, "1990-05-05", "2025-06-01", "Jalan Mawar"),                   # 26 RT tidak terbaca
    ]
    return pd.DataFrame({"nik": [b[0] for b in baris], "lahir": [pd.Timestamp(b[1]) if b[1] else None for b in baris],
                         "sakit": [pd.Timestamp(b[2]) for b in baris], "alamat": [b[3] for b in baris],
                         "kolom_tidak_dipakai": "x"}, index=range(16, 16 + len(baris)))


def test_status_dan_pembersihan():
    hv = app.validasi_data(tabel_dummy(), PM, 2025)
    s = hv["data"].set_index("baris_excel")["status"]
    assert s[16] == s[17] == s[21] == s[23] == s[24] == app.STATUS_VALID
    assert s[18] == s[26] == app.STATUS_WILAYAH        # 'Luar Wilayah' dan 'Jalan Mawar' = tempat lain
    assert s[19] == s[20] == s[22] == app.STATUS_VERIF
    assert hv["data"].set_index("baris_excel").at[22, "tgl_sakit"].year == 2015     # tahun TIDAK diubah otomatis
    assert hv["ringkasan"]["dibuang"] == ["kolom_tidak_dipakai"]                    # atribut tidak dipakai dibuang
    assert len(hv["data"]) == 11                                                    # tidak ada baris hilang


def test_umur_tidak_dipaksakan_dan_balita_di_bawah_5_tahun():
    d = app.validasi_data(tabel_dummy(), PM, 2025)["data"].set_index("baris_excel")
    assert d.at[20, "kelompok"] == "Tidak diketahui"
    assert d.at[16, "kelompok"] == "Balita"           # umur 2 tahun
    assert d.at[25, "umur"] == 5 and d.at[25, "kelompok"] == "Non-balita"   # tepat 5 tahun = bukan balita


def test_log_dan_data_ganda():
    hv = app.validasi_data(tabel_dummy(), PM, 2025)
    spasi = hv["log"][hv["log"].jenis_tindakan == "Normalisasi spasi"].iloc[0]
    assert spasi.nilai_awal == "Rt  06   HARAPAN  baru" and spasi.nilai_koreksi == "Rt 06 HARAPAN baru"
    d = hv["data"].set_index("baris_excel")
    assert "NIK muncul" in d.at[23, "catatan"] and d.at[23, "status"] == app.STATUS_VALID     # tidak dihapus
    assert not hv["log"]["nilai_awal"].astype(str).str.contains("1" * 16).any()               # NIK tidak bocor


def test_rekap_72_rt_dan_total():
    hv = app.validasi_data(tabel_dummy(), PM, 2025)
    rk = app.buat_rekap(hv["data"])
    assert len(rk) == 72 and (rk.kelurahan == "Harapan Baru").sum() == 43
    assert (rk.total_kasus == rk.kasus_balita + rk.kasus_non_balita).all()
    assert rk.total_kasus.sum() == hv["data"]["masuk"].sum()
    r = rk[(rk.kelurahan == "Rapak Dalam") & (rk.rt == 29)].iloc[0]
    assert r.total_kasus == 0 and r.status_kelengkapan == "Nol kasus tercatat"
    r2 = rk[(rk.kelurahan == "Harapan Baru") & (rk.rt == 2)].iloc[0]
    assert r2.status_kelengkapan.startswith("Belum lengkap")          # nol TIDAK disamakan dengan data belum lengkap


def test_tahun_tidak_tercampur():
    hv = app.validasi_data(tabel_dummy(), PM, 2026)                    # data bertanggal 2025 dianalisis sebagai 2026
    assert hv["data"]["masuk"].sum() == 0


def rekap_acak(seed=0):
    rs = np.random.RandomState(seed)
    rk = app.daftar_rt(); rk["rt_teks"] = rk.rt.map(lambda x: f"{x:02d}")
    tingkat = rs.choice([0, 1, 2], size=72, p=[0.6, 0.25, 0.15])
    rk["kasus_balita"] = [rs.poisson(m) for m in np.array([0.2, 2, 6])[tingkat]]
    rk["kasus_non_balita"] = [rs.poisson(m) for m in np.array([0.3, 3, 9])[tingkat]]
    rk["total_kasus"] = rk.kasus_balita + rk.kasus_non_balita
    return rk


def test_rt_nol_kasus_tidak_ikut_clustering():
    rk = rekap_acak()
    n_berkasus = int((rk.total_kasus > 0).sum())
    assert n_berkasus < 72                                           # data dummy memang memuat RT nol
    h = app.jalankan_clustering(rk, 3)
    assert len(h["tabel"]) == n_berkasus and (h["tabel"]["total_kasus"] > 0).all()
    assert h["n_nol"] == 72 - n_berkasus and h["xs"].shape[0] == n_berkasus
    assert len(app.buat_rekap(app.validasi_data(tabel_dummy(), PM, 2025)["data"])) == 72   # rekap tetap 72 RT


def test_clustering_kategori_dan_silhouette():
    h = app.jalankan_clustering(rekap_acak(), 3)
    for m in ("kmeans", "kmedoids"):
        assert list(h[m]["profil"]["kategori"]) == ["Rendah", "Sedang", "Tinggi"]
        assert h[m]["profil"]["rata_total"].is_monotonic_increasing          # urutan dari profil, bukan nomor label
        s, _ = app.silhouette_aman(h["xs"], h["tabel"][f"label_{m}"].values)
        assert -1 <= s <= 1
    assert len(h["kmedoids"]["medoid"]) == 3
    assert app.silhouette_aman(h["xs"], np.zeros(len(h["xs"]), dtype=int))[0] is None  # satu cluster -> tidak dihitung


def test_clustering_ditolak_bila_data_tidak_memadai():
    rk = rekap_acak().assign(kasus_balita=0, kasus_non_balita=0, total_kasus=0)
    with pytest.raises(app.GalatData):
        app.jalankan_clustering(rk, 3)


def test_tanggal_teks_bulan_indonesia_terbaca():
    """Tanggal lahir pada file nyata berupa teks seperti '14 Februari 2024'; tidak boleh dianggap kosong."""
    assert app.ke_tanggal("14 Februari 2024") == pd.Timestamp("2024-02-14")
    assert app.ke_tanggal("3 Agu 2025") == pd.Timestamp("2025-08-03")
    assert app.ke_tanggal("17  oktober 2022") == pd.Timestamp("2022-10-17")
    assert pd.isna(app.ke_tanggal("31 Februari 2024")) and pd.isna(app.ke_tanggal("bukan tanggal"))


def test_baris_dengan_lahir_teks_menjadi_valid_dan_tanpa_rt_tetap_diverifikasi():
    t = pd.DataFrame({"nik": ["1" * 16, "2" * 16], "lahir": ["14 Februari 2024", "17 Oktober 2022"],
                      "sakit": [pd.Timestamp("2025-02-28")] * 2, "alamat": ["Rt 05 Harapan Baru", "Harapan baru"]}, index=[21, 22])
    d = app.validasi_data(t, PM, 2025)["data"].set_index("baris_excel")
    assert d.at[21, "status"] == app.STATUS_VALID and d.at[21, "kelompok"] == "Balita"
    assert d.at[22, "status"] == app.STATUS_VERIF and "RT tidak terbaca" in d.at[22, "alasan"]   # tanpa RT tidak bisa dihitung per RT


def test_alias_salah_ketik_terdaftar():
    for alamat in ("Rt 05 Harapn baru", "Rt 05 Harapan Barau", "Rt 05 HARAPAN  baru"):
        assert app.baca_alamat(alamat)["kelurahan"] == "Harapan Baru"
    assert app.baca_alamat("Rt 05 Harapan Lama")["kelurahan"] is None      # nama lain tidak disamakan


def test_wilayah_luar_diambil_dari_alamat_lengkap():
    t = pd.DataFrame({"nik": [str(i) * 16 for i in range(1, 6)], "lahir": [pd.Timestamp("1990-01-01")] * 5,
                      "sakit": [pd.Timestamp("2025-03-01"), pd.Timestamp("2025-03-01"), pd.Timestamp("2025-11-01"),
                                pd.Timestamp("2025-03-01"), pd.Timestamp("2025-03-01")],
                      "alamat": ["Rt 05 Sengkotek", "Antasari", "Darul Anan", "Rt 29", "Rt 03 Harapan Baru"]}, index=range(30, 35))
    hv = app.validasi_data(t, PM, 2025)
    d = hv["data"].set_index("baris_excel")
    assert d.at[30, "status"] == d.at[31, "status"] == app.STATUS_WILAYAH
    assert d.at[30, "wilayah_luar"] == "Sengkotek" and d.at[31, "wilayah_luar"] == "Antasari"
    assert d.at[32, "status"] == app.STATUS_WILAYAH and d.at[32, "wilayah_luar"] == "Darul Anan"   # luar wilayah didahulukan atas periode
    assert d.at[33, "status"] == app.STATUS_VERIF and d.at[33, "wilayah_luar"] is None            # hanya 'Rt 29': wilayah belum diketahui
    assert d.at[34, "status"] == app.STATUS_VALID
    assert set(hv["ringkasan"]["wilayah_luar"]["wilayah_luar_dari_alamat"]) == {"Sengkotek", "Antasari", "Darul Anan"}
    assert app.nama_wilayah_luar("Rt 05 Rw 02 Sengkotek") == "Sengkotek" and app.nama_wilayah_luar("Rt 29") is None


def test_dbi_dihitung_hanya_bila_memenuhi_syarat():
    h = app.jalankan_clustering(rekap_acak(), 3)
    for m in ("kmeans", "kmedoids"):
        d, _ = app.dbi_aman(h["xs"], h["tabel"][f"label_{m}"].values)
        assert d is not None and d > 0                                         # DBI selalu positif; makin kecil makin baik
    assert app.dbi_aman(h["xs"], np.zeros(len(h["xs"]), dtype=int))[0] is None  # satu cluster -> tidak dihitung
    assert app.dbi_aman(h["xs"][:3], np.array([0, 1, 2]))[0] is None            # k = n -> tidak dihitung


def test_perbandingan_dua_indeks_arah_penilaian():
    sama = app.bandingkan_dua_indeks(0.50, 0.40, 0.80, 1.00)      # Silhouette besar & DBI kecil = K-Means lebih baik pada keduanya
    assert "Silhouette** (lebih besar lebih baik): K-Means" in sama and "DBI** (lebih kecil lebih baik): K-Means" in sama and "sama" in sama
    beda = app.bandingkan_dua_indeks(0.40, 0.50, 0.80, 1.00)      # Silhouette memilih K-Medoids, DBI memilih K-Means
    assert "tidak sepakat" in beda
    seri = app.bandingkan_dua_indeks(0.500, 0.504, 0.800, 0.804)
    assert "hampir" in seri
    assert "tidak dapat" in app.bandingkan_dua_indeks(None, 0.4, 0.8, 1.0)


def test_evaluasi_per_k_memuat_silhouette_dan_dbi():
    h = app.jalankan_clustering(rekap_acak(), 3)
    t = app.evaluasi_per_k(h["xs"])
    assert list(t.columns) == ["k", "silhouette_kmeans", "silhouette_kmedoids", "dbi_kmeans", "dbi_kmedoids"]
    assert t["k"].min() == 2 and t[["dbi_kmeans", "dbi_kmedoids"]].notna().all().all()


def test_data_silhouette_per_rt_untuk_diagram():
    h = app.jalankan_clustering(rekap_acak(), 3)
    d = app.data_silhouette(h["xs"], h["tabel"]["label_kmeans"].values, h["tabel"]["kategori_kmeans"].values)
    assert len(d) == len(h["tabel"]) and d["silhouette"].between(-1, 1).all()
    assert list(d.columns) == ["silhouette", "kategori", "posisi"]
    assert app.grafik.silhouette_diagram(d, "uji", 0.5) is not None


def test_grafik_untuk_uji_wilcoxon():
    rk = rekap_acak()
    assert app.grafik.paired_umur(rk) is not None
    assert app.grafik.hist_selisih(rk) is not None


def test_shapiro_menolak_data_terlalu_sedikit_atau_konstan():
    assert app.uji_shapiro([1, 2]) is None
    assert app.uji_shapiro([3, 3, 3, 3]) is None
    hasil = app.uji_shapiro([1, 2, 3, 4, 5, 6])
    assert hasil["n"] == 6 and 0 <= hasil["W"] <= 1 and 0 <= hasil["pvalue"] <= 1
