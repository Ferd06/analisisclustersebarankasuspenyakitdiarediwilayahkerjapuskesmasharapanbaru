"""Membaca file Excel REGIST PISP dan mendeteksi struktur tabelnya."""
import io
import re
from datetime import date, datetime
import pandas as pd

from openpyxl import load_workbook
from galat import GalatData
from pengaturan import KATA_JUDUL, POLA_KOLOM


def daftar_sheet(isi: bytes):
    try:
        wb = load_workbook(io.BytesIO(isi), read_only=True, data_only=True)
    except Exception as e:
        raise GalatData(f"File tidak dapat dibuka sebagai Excel (.xlsx): {e}") from e
    nama = list(wb.sheetnames)
    wb.close()
    return nama


def baca_excel_mentah(isi: bytes, sheet: str):
    """Baca sheet apa adanya. Indeks = nomor baris Excel. Berhenti setelah 300 baris kosong beruntun
    (file REGIST memiliki ratusan ribu baris kosong terformat)."""
    wb = load_workbook(io.BytesIO(isi), read_only=True, data_only=True)
    baris, nomor, kosong = [], [], 0
    for i, row in enumerate(wb[sheet].iter_rows(values_only=True), start=1):
        kosong = 0 if any(v not in (None, "") for v in row) else kosong + 1
        baris.append(row)
        nomor.append(i)
        if kosong >= 300 or i >= 300000:
            break
    wb.close()
    lebar = max((max((j for j, v in enumerate(r) if v not in (None, "")), default=-1) for r in baris), default=-1) + 1
    if lebar <= 0:
        raise GalatData("Sheet kosong: tidak ada data yang dapat dibaca.")
    df = pd.DataFrame([list(r[:lebar]) + [None] * (lebar - len(r[:lebar])) for r in baris], index=nomor, dtype=object)
    terisi = df.notna().any(axis=1)
    return df.loc[: terisi[terisi].index.max()]


def _baris_berisi_data(baris):
    return any(isinstance(v, (datetime, date, pd.Timestamp)) or (isinstance(v, str) and re.fullmatch(r"\d{10,}", v.strip()))
               for v in baris)


def deteksi_struktur(df):
    """Cari baris judul dan baris data pertama (nomor baris Excel). Judul bertingkat didukung."""
    judul = None
    for idx in list(df.index[:80]):
        teks = " ".join(str(v).lower() for v in df.loc[idx].dropna())
        if sum(k in teks for k in KATA_JUDUL) >= 4:
            judul = idx
            break
    if judul is None:
        return None, None
    posisi = list(df.index).index(judul)
    for idx in list(df.index[posisi + 1: posisi + 12]):
        if _baris_berisi_data(df.loc[idx].tolist()):
            return judul, idx
    return judul, None


def bentuk_tabel(df, baris_judul, baris_data):
    """Tabel data dengan nama kolom gabungan (mis. 'Umur' + 'Tahun' = 'Umur Tahun')."""
    nama = []
    for c in df.columns:
        bagian = [str(df.at[r, c]).strip() for r in df.index if baris_judul <= r < baris_data
                  and pd.notna(df.at[r, c]) and str(df.at[r, c]).strip() and not re.fullmatch(r"\d+(\.0+)?", str(df.at[r, c]).strip())]
        nama.append(" ".join(bagian) if bagian else f"(kolom {c + 1} tanpa judul)")
    unik, hitung = [], {}
    for n in nama:
        hitung[n] = hitung.get(n, 0) + 1
        unik.append(n if hitung[n] == 1 else f"{n} ({hitung[n]})")
    tabel = df.loc[baris_data:].copy()
    tabel.columns = unik
    return tabel


def deteksi_pemetaan(kolom):
    """Tebak kolom untuk tiap peran berdasarkan nama kolom."""
    dipakai, hasil = set(), {}
    for peran, pola_list in POLA_KOLOM.items():
        hasil[peran] = None
        for pola in pola_list:
            cocok = [k for k in kolom if k not in dipakai and re.search(pola, k.lower())]
            if cocok:
                hasil[peran] = cocok[0]
                dipakai.add(cocok[0])
                break
    return hasil


def baca_populasi(isi: bytes):
    """Baca sheet populasi (nama mengandung 'Penduduk') dan kembalikan DataFrame
    dengan kolom kelurahan, rt, populasi. None bila tidak ditemukan."""
    try:
        wb = load_workbook(io.BytesIO(isi), read_only=True, data_only=True)
    except Exception:
        return None
    hasil = []
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        rows = list(ws.iter_rows(values_only=True))
        # deteksi sheet populasi: header memuat 'RT' dan ('Laki-Laki'/'Perempuan'/'Jumlah Penduduk')
        is_pop = False
        for i, row in enumerate(rows[:25]):
            cells = [str(v).strip().lower() if v is not None else "" for v in row]
            has_rt = any(c == "rt" or c.startswith("rt") for c in cells)
            has_pop = any(("laki" in c or "perempuan" in c or "jumlah penduduk" in c) for c in cells)
            if has_rt and has_pop:
                is_pop = True
                break
        if not is_pop:
            continue
        # tentukan kelurahan dari nama sheet atau kolom Kelurahan
        sl = sheet.lower()
        if "hb" in sl or "harapan" in sl:
            kel = "Harapan Baru"
        elif "rd" in sl or "rapak" in sl:
            kel = "Rapak Dalam"
        else:
            kel = None
        if kel is None:
            # coba dari data baris pertama kolom yang berisi 'kelurahan'
            for row in rows:
                for v in row:
                    if isinstance(v, str):
                        vl = v.lower()
                        if "harapan" in vl:
                            kel = "Harapan Baru"
                        elif "rapak" in vl:
                            kel = "Rapak Dalam"
                if kel:
                    break
        if kel is None:
            continue
        ws = wb[sheet]
        rows = list(ws.iter_rows(values_only=True))
        # Header gabungan (baris 1) memuat 'RT' dan 'Jumlah Penduduk Kelurahan ...'
        top_idx = None
        for i, row in enumerate(rows[:25]):
            cells = [str(v).strip().lower() if v is not None else "" for v in row]
            has_rt = any(c == "rt" or c.startswith("rt") for c in cells)
            has_judul = any("penduduk" in c and "kelurahan" in c for c in cells)
            if has_rt and has_judul:
                top_idx = i
                break
        if top_idx is None:
            # fallback: baris dengan 'rt' dan 'jumlah/penduduk'
            for i, row in enumerate(rows[:25]):
                cells = [str(v).strip().lower() if v is not None else "" for v in row]
                has_rt = any("rt" in c for c in cells)
                has_pop = any("jumlah" in c or "penduduk" in c for c in cells)
                if has_rt and has_pop:
                    top_idx = i
                    break
        if top_idx is None:
            continue
        # Baris sub-header (berikutnya) memuat 'Laki-Laki', 'Perempuan', 'Jumlah Penduduk'
        sub_idx = top_idx + 1
        # cari baris sub-header yang memuat 'jumlah penduduk' (total)
        for i in range(top_idx + 1, min(top_idx + 4, len(rows))):
            cells = [str(v).strip().lower() if v is not None else "" for v in rows[i]]
            if any("jumlah penduduk" in c for c in cells):
                sub_idx = i
                break
        top_header = [str(v).strip() if v is not None else f"col{j}" for j, v in enumerate(rows[top_idx])]
        sub_header = [str(v).strip() if v is not None else f"col{j}" for j, v in enumerate(rows[sub_idx])]
        # rt_col dari top_header
        rt_col = None
        for j, h in enumerate(top_header):
            if "rt" in h.lower():
                rt_col = j
                break
        if rt_col is None:
            for j, h in enumerate(sub_header):
                if "rt" in h.lower():
                    rt_col = j
                    break
        # pop_col: kolom dengan 'jumlah penduduk' di sub_header (total)
        pop_col = None
        for j, h in enumerate(sub_header):
            hl = h.lower()
            if "jumlah penduduk" in hl:
                pop_col = j
                break
        if pop_col is None:
            for j, h in enumerate(sub_header):
                hl = h.lower()
                if "jumlah" in hl or "total" in hl or "penduduk" in hl:
                    pop_col = j
                    break
        if rt_col is None or pop_col is None:
            continue
        for row in rows[sub_idx + 1:]:
            if not row or all(v in (None, "") for v in row):
                continue
            rt_val = row[rt_col] if rt_col < len(row) else None
            pop_val = row[pop_col] if pop_col < len(row) else None
            rt_num = None
            if isinstance(rt_val, (int, float)) and not isinstance(rt_val, bool):
                rt_num = int(rt_val)
            elif isinstance(rt_val, str):
                m = re.search(r"\d+", rt_val)
                if m:
                    rt_num = int(m.group())
            if rt_num is None:
                continue
            try:
                pop = float(pop_val)
            except (TypeError, ValueError):
                continue
            grup = None
            for j, h in enumerate(top_header):
                if "pengelompongan wilayah" in str(h).lower():
                    grup = top_header[j]
                    break
            hasil.append({"kelurahan": kel, "rt": rt_num, "populasi": pop, "wilayah": grup})
    wb.close()
    if not hasil:
        return None
    return pd.DataFrame(hasil)
