"""Validasi, pembersihan, dan rekapitulasi kasus per RT.

Prinsip: tidak ada baris yang dihapus/diubah diam-diam; semua dicatat di log.
"""
import re
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

from galat import GalatData
from pengaturan import (ALIAS_KELURAHAN, BALITA_MAKS_UMUR, BULAN_AKHIR, BULAN_AWAL, BULAN_ID, KELURAHAN_RT,
                        STATUS_PERIODE, STATUS_VALID, STATUS_VERIF, STATUS_WILAYAH, UMUR_MAKS_WAJAR)

ALASAN = {
    "alamat_kosong": "Alamat Lengkap kosong",
    "rt_ambigu": "Alamat memuat lebih dari satu nomor RT berbeda",
    "rt_tidak_terbaca": "Nomor RT tidak terbaca dari Alamat Lengkap",
    "kelurahan_ambigu": "Alamat memuat lebih dari satu kelurahan",
    "kelurahan_tidak_terbaca": "Kelurahan tidak terbaca dari Alamat Lengkap",
    "rt_di_luar_cakupan": "Nomor RT di luar daftar RT resmi kelurahan tersebut",
    "luar_wilayah": "Alamat berada di luar cakupan (bukan Harapan Baru atau Rapak Dalam)",
    "tanggal_kosong": "Tanggal Mulai Sakit kosong/tidak dapat dibaca",
    "tahun_beda": "Tahun Tanggal Mulai Sakit berbeda dari tahun analisis (tidak diubah otomatis)",
    "luar_bulan": "Bulan Tanggal Mulai Sakit di luar periode analisis",
    "lahir_kosong": "Tanggal Lahir kosong/tidak dapat dibaca",
    "lahir_setelah_sakit": "Tanggal Lahir setelah Tanggal Mulai Sakit",
    "umur_tidak_wajar": "Umur tidak wajar",
    "umur_tidak_sesuai": "Umur pada file berbeda dari hitungan tanggal lahir",
}
KODE_UMUR = {"lahir_kosong", "lahir_setelah_sakit", "umur_tidak_wajar", "umur_tidak_sesuai"}


def rapikan(nilai):
    if nilai is None or (not isinstance(nilai, str) and pd.isna(nilai)):
        return None
    return re.sub(r"\s+", " ", str(nilai)).strip() or None


def ke_tanggal(nilai):
    """Ubah nilai menjadi Timestamp; NaT bila tidak terbaca."""
    if nilai is None or (not isinstance(nilai, str) and pd.isna(nilai)):
        return pd.NaT
    if isinstance(nilai, (pd.Timestamp, datetime, date)):
        return pd.Timestamp(nilai).normalize()
    if isinstance(nilai, (int, float, np.integer, np.floating)):
        return (pd.Timestamp("1899-12-30") + timedelta(days=float(nilai))).normalize() if 20000 <= nilai <= 60000 else pd.NaT
    teks = str(nilai).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            return pd.Timestamp(datetime.strptime(teks, fmt)).normalize()
        except ValueError:
            continue
    # teks dengan nama bulan Indonesia, mis. "14 Februari 2024" atau "3 Agu 2025"
    m = re.fullmatch(r"(\d{1,2})[\s\-/.]+([A-Za-z]+)\.?[\s\-/.,]+(\d{4})", teks)
    if m and m.group(2).lower() in BULAN_ID:
        try:
            return pd.Timestamp(int(m.group(3)), BULAN_ID[m.group(2).lower()], int(m.group(1)))
        except ValueError:
            return pd.NaT
    return pd.NaT


def hitung_umur(lahir, acuan):
    """Umur bulat (tahun) pada tanggal acuan; sama dengan rumus DATEDIF di file Puskesmas."""
    if pd.isna(lahir) or pd.isna(acuan) or lahir > acuan:
        return np.nan
    return float(acuan.year - lahir.year - ((acuan.month, acuan.day) < (lahir.month, lahir.day)))


def nama_wilayah_luar(teks):
    """Nama tempat pada Alamat Lengkap setelah nomor RT/RW dibuang (mis. 'Rt 05 Sengkotek' -> 'Sengkotek').
    None bila tidak ada nama tempat (mis. hanya 'Rt 29'), sehingga wilayahnya belum dapat ditentukan."""
    t = re.sub(r"\bR\.?\s?[TW]\.?\s*[:.\-/]?\s*\d{1,3}\b", " ", teks, flags=re.I)
    t = re.sub(r"[^\w\s]|_", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t.title() if re.search(r"[A-Za-z]", t) else None


def baca_alamat(alamat):
    """Ambil nomor RT, kelurahan baku, dan (bila di luar cakupan) nama wilayah luar dari Alamat Lengkap."""
    hasil = {"rt": None, "kelurahan": None, "masalah": [], "ejaan": None, "wilayah_luar": None}
    teks = rapikan(alamat)
    if teks is None:
        hasil["masalah"].append("alamat_kosong")
        return hasil
    rt = {int(x) for x in re.findall(r"\bR\.?\s?T\.?\s*[:.\-/]?\s*0*(\d{1,3})\b", teks, flags=re.I)}
    if len(rt) == 1:
        hasil["rt"] = rt.pop()
    else:
        hasil["masalah"].append("rt_ambigu" if rt else "rt_tidak_terbaca")
    ditemukan = {a: b for a, b in ALIAS_KELURAHAN.items() if re.search(r"\b" + r"\s+".join(map(re.escape, a.split())) + r"\b", teks.lower())}
    baku = set(ditemukan.values())
    if len(baku) == 1:
        hasil["kelurahan"] = next(iter(baku))
        alias = next(iter(ditemukan))
        if alias != hasil["kelurahan"].lower():
            hasil["ejaan"] = f'Ejaan "{alias}" dinormalisasi menjadi "{hasil["kelurahan"]}"'
    elif len(baku) > 1:
        hasil["masalah"].append("kelurahan_ambigu")
    else:
        luar = nama_wilayah_luar(teks)
        if luar:      # ada nama tempat, tetapi bukan Harapan Baru / Rapak Dalam -> di luar cakupan
            hasil["wilayah_luar"] = luar
            hasil["masalah"] = [m for m in hasil["masalah"] if not m.startswith("rt_")] + ["luar_wilayah"]
        else:         # tidak ada nama tempat sama sekali (mis. hanya 'Rt 29'): wilayah belum dapat ditentukan
            hasil["masalah"].append("kelurahan_tidak_terbaca")
    return hasil


def samarkan(nik):
    t = rapikan(nik)
    return None if t is None else "*" * max(len(t) - 4, 0) + t[-4:]


def batas_bulan(tahun):
    """Periode analisis per tahun: 2025 memakai Januari-Desember, tahun lain Januari-Agustus."""
    if tahun == 2025:
        return 1, 12
    return BULAN_AWAL, BULAN_AKHIR


NAMA_BULAN_PANJANG = {1: "Januari", 2: "Februari", 3: "Maret", 4: "April", 5: "Mei", 6: "Juni",
                      7: "Juli", 8: "Agustus", 9: "September", 10: "Oktober", 11: "November", 12: "Desember"}


def nama_periode(tahun):
    a, b = batas_bulan(tahun)
    return f"{NAMA_BULAN_PANJANG[a]}-{NAMA_BULAN_PANJANG[b]}"


def validasi_data(tabel, pemetaan, tahun):
    """Validasi satu tahun. Hanya kolom terpilih yang dipakai; kolom lain dibuang dan dilaporkan.
    Mengembalikan dict: data (per baris), log, ringkasan."""
    terpakai = {p: k for p, k in pemetaan.items() if k}
    dibuang = [k for k in tabel.columns if k not in terpakai.values()]
    d = tabel[list(terpakai.values())].copy()
    d.columns = list(terpakai.keys())
    d = d.map(lambda v: None if isinstance(v, str) and not v.strip() else v)
    kosong = d.isna().all(axis=1)                     # baris template: hanya nomor urut / rumus kosong
    baris_kosong = {"jumlah": int(kosong.sum()),
                    "rentang": (int(d.index[kosong].min()), int(d.index[kosong].max())) if kosong.any() else None}
    d = d.loc[~kosong]
    if len(d) == 0:
        raise GalatData("Tidak ada baris data yang terisi pada kolom yang dipakai.")

    hasil, log = [], []

    def catat(brs, kolom, awal, koreksi, tindakan, alasan, status):
        log.append({"baris_excel": brs, "kolom": kolom, "nilai_awal": awal, "nilai_koreksi": koreksi,
                    "jenis_tindakan": tindakan, "alasan": alasan, "status_validasi": status})

    for brs, r in d.iterrows():
        masalah, catatan, entri = [], [], []
        alamat_asli, alamat = r.get("alamat"), rapikan(r.get("alamat"))
        if alamat and alamat != str(alamat_asli):
            entri.append(("alamat", str(alamat_asli), alamat, "Normalisasi spasi", "Spasi berlebih dirapikan"))
        a = baca_alamat(alamat)
        masalah += a["masalah"]
        if a["ejaan"]:
            entri.append(("alamat", alamat, a["kelurahan"], "Normalisasi ejaan wilayah", a["ejaan"]))
        kel, rt = a["kelurahan"], a["rt"]
        if kel and rt is not None and not 1 <= rt <= KELURAHAN_RT[kel]:
            masalah.append("rt_di_luar_cakupan")

        sakit = ke_tanggal(r.get("tgl_sakit"))                       # periode
        if pd.isna(sakit):
            masalah.append("tanggal_kosong")
        elif sakit.year != tahun:
            masalah.append("tahun_beda")
        elif not batas_bulan(tahun)[0] <= sakit.month <= batas_bulan(tahun)[1]:
            masalah.append("luar_bulan")

        lahir, umur = ke_tanggal(r.get("tgl_lahir")), np.nan         # umur
        if pd.isna(lahir):
            masalah.append("lahir_kosong")
        elif pd.notna(sakit):
            umur = hitung_umur(lahir, sakit)
            if pd.isna(umur):
                masalah.append("lahir_setelah_sakit")
            elif umur > UMUR_MAKS_WAJAR:
                masalah.append("umur_tidak_wajar")
                umur = np.nan
            elif "umur_file" in d.columns and pd.notna(pd.to_numeric(r.get("umur_file"), errors="coerce")) \
                    and int(pd.to_numeric(r.get("umur_file"))) != int(umur):
                masalah.append("umur_tidak_sesuai")
                umur = np.nan

        if "luar_wilayah" in masalah:                                # status akhir (wilayah luar didahulukan)
            status = STATUS_WILAYAH
        elif "tanggal_kosong" in masalah or "tahun_beda" in masalah:
            status = STATUS_VERIF
        elif "luar_bulan" in masalah:
            status = STATUS_PERIODE
        else:
            status = STATUS_VERIF if masalah else STATUS_VALID
        kelompok = "Tidak diketahui" if pd.isna(umur) else ("Balita" if umur <= BALITA_MAKS_UMUR else "Non-balita")
        hasil.append({"baris_excel": int(brs), "kelurahan": kel, "rt": rt, "alamat": alamat, "tgl_sakit": sakit,
                      "bulan": sakit.month if pd.notna(sakit) else np.nan, "umur": umur, "kelompok": kelompok,
                      "status": status, "wilayah_luar": a["wilayah_luar"], "kode": ";".join(masalah),
                      "alasan": "; ".join(ALASAN[m] + (f": {a['wilayah_luar']}" if m == "luar_wilayah" else "") for m in masalah),
                      "catatan": "", "_nik": rapikan(r.get("nik")), "_lahir": lahir})
        for kolom, awal, koreksi, tindakan, alasan in entri:
            catat(int(brs), kolom, awal, koreksi, tindakan, alasan, status)
        for m in masalah:
            kolom = "alamat" if m in ("alamat_kosong", "rt_ambigu", "rt_tidak_terbaca", "kelurahan_ambigu", "kelurahan_tidak_terbaca",
                                      "rt_di_luar_cakupan", "luar_wilayah") else "tgl_sakit" if m in ("tanggal_kosong", "tahun_beda", "luar_bulan") else "tgl_lahir"
            awal = alamat if kolom == "alamat" else str(r.get(kolom)) if r.get(kolom) is not None else None
            catat(int(brs), kolom, awal, None, "Ditandai (nilai tidak diubah)",
                  ALASAN[m] + (f": {a['wilayah_luar']}" if m == "luar_wilayah" else ""), status)

    data = pd.DataFrame(hasil)
    # Data ganda: NIK berulang pada tanggal berbeda = kejadian berbeda (TIDAK dihapus). NIK + tanggal lahir + tanggal sakit sama = dugaan duplikasi.
    ada_nik = data["_nik"].notna()
    ulang = ada_nik & data["_nik"].duplicated(keep=False)
    dup = ada_nik & data.duplicated(["_nik", "_lahir", "tgl_sakit"], keep=False)
    for i in data.index[ulang | dup]:
        teks = ("Dugaan duplikasi pencatatan (NIK, tanggal lahir, dan tanggal sakit sama); tidak dihapus, mohon ditinjau"
                if dup[i] else "NIK muncul lebih dari sekali pada tanggal berbeda (dianggap kejadian berbeda; tidak dihapus)")
        data.at[i, "catatan"] = teks
        catat(int(data.at[i, "baris_excel"]), "nik", samarkan(data.at[i, "_nik"]), None, "Informasi (tidak mengubah status)", teks,
              data.at[i, "status"])
    data["masuk"] = data["status"].eq(STATUS_VALID)
    data = data.drop(columns=["_nik", "_lahir"])
    log = pd.DataFrame(log, columns=["baris_excel", "kolom", "nilai_awal", "nilai_koreksi", "jenis_tindakan", "alasan", "status_validasi"])
    kode = data["kode"].str.split(";").explode()
    kode = kode[kode.notna() & (kode != "")]
    umur_tdk = data["kode"].map(lambda s: bool(set(s.split(";")) & KODE_UMUR))
    ringkasan = {"tahun": tahun, "baris": len(data), "dibuang": dibuang, "baris_kosong": baris_kosong,
                 "status": {s: int((data["status"] == s).sum()) for s in (STATUS_VALID, STATUS_VERIF, STATUS_PERIODE, STATUS_WILAYAH)},
                 "masalah": {ALASAN[k]: int(v) for k, v in kode.value_counts().items()},
                 "umur_valid": int((data["kelompok"] != "Tidak diketahui").sum()), "umur_tidak_valid": int(umur_tdk.sum()),
                 "umur_belum_diketahui": int(((data["kelompok"] == "Tidak diketahui") & ~umur_tdk).sum()),
                 "catatan": int((data["catatan"] != "").sum()),
                 "wilayah_luar": data["wilayah_luar"].value_counts().rename_axis("wilayah_luar_dari_alamat").reset_index(name="jumlah_baris")}
    return {"data": data, "log": log.sort_values(["baris_excel", "kolom"]).reset_index(drop=True), "ringkasan": ringkasan}


def daftar_rt():
    return pd.DataFrame([(k, rt) for k, n in KELURAHAN_RT.items() for rt in range(1, n + 1)], columns=["kelurahan", "rt"])


def buat_rekap(data):
    """Satu baris per RT resmi (72 RT). RT tanpa kasus tetap muncul bernilai nol, kecuali masih ada baris yang
    perlu diverifikasi untuk RT itu (statusnya 'Belum lengkap', bukan dianggap nol)."""
    valid = data[data["masuk"]]
    if len(valid):
        g = valid.groupby(["kelurahan", "rt", "kelompok"]).size().unstack(fill_value=0).reset_index()
    else:
        g = pd.DataFrame(columns=["kelurahan", "rt"])
    for k in ("Balita", "Non-balita"):
        if k not in g.columns:
            g[k] = 0
    g = g.rename(columns={"Balita": "kasus_balita", "Non-balita": "kasus_non_balita"})[["kelurahan", "rt", "kasus_balita", "kasus_non_balita"]]
    pend = data[(data["status"] == STATUS_VERIF) & data["kelurahan"].notna() & data["rt"].notna()]
    pend = pend.groupby(["kelurahan", "rt"]).size().reset_index(name="baris_perlu_verifikasi")
    rekap = daftar_rt().merge(g, how="left", on=["kelurahan", "rt"]).merge(pend, how="left", on=["kelurahan", "rt"])
    for k in ("kasus_balita", "kasus_non_balita", "baris_perlu_verifikasi"):
        rekap[k] = rekap[k].fillna(0).astype(int)
    rekap["total_kasus"] = rekap["kasus_balita"] + rekap["kasus_non_balita"]
    rekap["rt_teks"] = rekap["rt"].map(lambda x: f"{x:02d}")
    rekap["status_kelengkapan"] = np.where(rekap["baris_perlu_verifikasi"] > 0, "Belum lengkap (ada baris perlu verifikasi)",
                                           np.where(rekap["total_kasus"] == 0, "Nol kasus tercatat", "Lengkap"))
    return rekap[["kelurahan", "rt", "rt_teks", "kasus_balita", "kasus_non_balita", "total_kasus", "baris_perlu_verifikasi", "status_kelengkapan"]]
