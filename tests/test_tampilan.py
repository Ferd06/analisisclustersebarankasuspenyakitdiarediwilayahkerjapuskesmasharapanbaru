"""Tes asap tampilan. File Excel di sini adalah DATA DUMMY berstruktur seperti REGIST PISP (judul bertingkat)."""
import io
import pathlib
import sys
from datetime import datetime

import pytest
from openpyxl import Workbook
from streamlit.testing.v1 import AppTest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app  # noqa: E402


def excel_dummy(tahun):
    wb = Workbook(); ws = wb.active; ws.title = str(tahun)
    ws["A12"] = "INFO DASAR PASIEN (DUMMY)"
    for kol, (a, b) in enumerate([("No", None), ("NIK", None), ("Nama Penderita", None), ("Tanggal Lahir", None), ("Jenis Kelamin", None),
                                  ("Alamat", "Desa/Kelurahan"), (None, "Alamat Lengkap"), ("Tanggal", "Kunjungan"),
                                  ("Tanggal Mulai Sakit", None), ("Diagnosis Diare", None), ("Umur", "Tahun")], start=1):
        ws.cell(13, kol, a); ws.cell(14, kol, b)
    for kol in range(1, 12):
        ws.cell(15, kol, kol)                                  # baris penomoran kolom
    baris, no = [], 16
    for rt in range(1, 16):
        for j in range(rt % 4 + 1):
            lahir = datetime(2023, 1, 1) if (rt + j) % 3 == 0 else datetime(1985, 3, 3)
            sakit = datetime(tahun, (j % 7) + 1, 10)
            umur = sakit.year - lahir.year - ((sakit.month, sakit.day) < (lahir.month, lahir.day))
            kel = "Harapan Baru" if rt <= 12 else "Rapak Dalam"
            baris.append([no - 15, f"{no:016d}", "NAMA DUMMY", lahir, "L", kel, f"Rt {rt:02d} {kel}", sakit, sakit, "Diare", umur]); no += 1
    for i, b in enumerate(baris, start=16):
        for kol, v in enumerate(b, start=1):
            ws.cell(i, kol, v)
    buf = io.BytesIO(); wb.save(buf)
    return buf.getvalue()


def test_pembacaan_struktur_bertingkat():
    isi = excel_dummy(2025)
    mentah = app.baca_excel_mentah(isi, app.daftar_sheet(isi)[0])
    judul, awal = app.deteksi_struktur(mentah)
    assert (judul, awal) == (13, 16)
    tabel = app.bentuk_tabel(mentah, judul, awal)
    pm = app.deteksi_pemetaan(list(tabel.columns))
    assert all(pm[p] for p in app.WAJIB) and pm["umur_file"] == "Umur Tahun" and pm["alamat"] == "Alamat Lengkap"


def test_semua_tahap_tampil_tanpa_galat():
    files = {2025: {"nama": "dummy2025.xlsx", "isi": excel_dummy(2025)}, 2026: {"nama": "dummy2026.xlsx", "isi": excel_dummy(2026)}}
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=240)
    at.session_state["file"] = files
    at.run()
    assert not at.exception
    for tahun in (2025, 2026):
        for nav in app.NAV:
            at.sidebar.radio[0].set_value(tahun)
            at.sidebar.radio[1].set_value(nav)
            at.run()
            assert not at.exception, f"{tahun} {nav}: {[e.value for e in at.exception]}"
            assert not at.error, f"{tahun} {nav}: {[e.value for e in at.error]}"


def test_tanpa_file_tidak_error():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    for nav in app.NAV:
        at.sidebar.radio[1].set_value(nav)
        at.run()
        assert not at.exception
