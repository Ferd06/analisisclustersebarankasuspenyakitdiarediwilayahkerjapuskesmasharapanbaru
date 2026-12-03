"""Komponen tampilan kecil yang dipakai berulang di banyak halaman."""
import re

import pandas as pd
import streamlit as st

from pengaturan import NAMA_BULAN


def banner(ikon, judul, deskripsi, warna, ukuran="1.35rem"):
    st.markdown(f'<div class="banner" style="--w:{warna}"><h2 style="font-size:{ukuran}">{ikon} {judul}</h2><p>{deskripsi}</p></div>', unsafe_allow_html=True)


def kartu(daftar):
    """daftar = [(nilai, label, warna), ...] ditampilkan sebagai kartu angka."""
    for kolom, (nilai, label, warna) in zip(st.columns(len(daftar)), daftar):
        kolom.markdown(f'<div class="kartu" style="border-color:{warna}"><div class="nilai" style="color:{warna}">{nilai}</div>'
                       f'<div class="label">{label}</div></div>', unsafe_allow_html=True)


def tanggal_id(t):
    return f"{t.day} {NAMA_BULAN[t.month - 1]} {t.year}"


def samarkan_kolom(df):
    """Kolom NIK dan nama pasien disamarkan pada tampilan."""
    d = df.copy()
    for k in d.columns:
        if re.search(r"\bnik\b|nama", str(k).lower()):
            d[k] = d[k].map(lambda v: None if pd.isna(v) else "••••")
    return d


def peran_kolom(pemetaan):
    return {k: p for p, k in pemetaan.items() if k}
