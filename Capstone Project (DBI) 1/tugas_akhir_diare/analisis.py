"""Klasterisasi K-Means/K-Medoids, evaluasi cluster, dan uji statistik pendukung."""
import warnings
import numpy as np
import pandas as pd
from scipy.stats import shapiro, wilcoxon
from sklearn.cluster import KMeans
from sklearn.metrics import (adjusted_rand_score, davies_bouldin_score, silhouette_samples,
                             silhouette_score)
from sklearn.preprocessing import RobustScaler, StandardScaler

from galat import GalatData

ATRIBUT = ["kasus_balita", "kasus_non_balita"]      # total kasus tidak ikut (hasil penjumlahan dua atribut ini)


def siapkan_matriks(rekap, scaler="standard"):
    """Matriks asli dan matriks terstandar. scaler: 'standard' (StandardScaler) atau 'robust' (RobustScaler)."""
    x = rekap[ATRIBUT].astype(float).reset_index(drop=True)
    if scaler == "robust":
        xs = RobustScaler().fit_transform(x.values)
    else:
        xs = StandardScaler().fit_transform(x.values)
    return x, xs


def cek_kelayakan(x, k):
    """Daftar alasan clustering tidak boleh dijalankan (kosong = layak)."""
    galat, n = [], len(x)
    unik = len(np.unique(x.values, axis=0))
    if k < 2 or k >= n:
        galat.append(f"k={k} tidak valid untuk {n} RT (harus 2 sampai {n - 1}).")
    if x.nunique().max() <= 1:
        galat.append("Semua atribut bernilai konstan (tidak ada kasus atau semua RT sama); clustering tidak bermakna.")
    elif unik < k:
        galat.append(f"Hanya ada {unik} pola nilai yang berbeda antar RT, sedangkan k={k}. Kurangi k.")
    return galat


def jalankan_kmeans(xs, k):
    km = KMeans(n_clusters=k, random_state=42, n_init=10).fit(xs)
    return km.labels_.astype(int), None


def jalankan_kmedoids(xs, k):
    """K-Medoids (PAM) dari scikit-learn-extra. Mengembalikan label dan indeks medoid."""
    try:
        from sklearn_extra.cluster import KMedoids
    except Exception as e:
        raise GalatData("Pustaka scikit-learn-extra tidak dapat dimuat. Pasang sesuai requirements.txt "
                        f"(NumPy 1.26.x dan setuptools). Detail: {e}") from e
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        km = KMedoids(n_clusters=k, metric="euclidean", method="pam", init="k-medoids++", max_iter=300, random_state=42).fit(xs)
    return km.labels_.astype(int), km.medoid_indices_.astype(int)


def beri_kategori(tabel, kolom_label):
    """Ubah label algoritma (0,1,2) menjadi Rendah/Sedang/Tinggi berdasarkan RATA-RATA TOTAL KASUS (nilai asli) tiap cluster.
    Nomor label tidak dianggap berurutan. Mengembalikan (pemetaan, profil, peringatan)."""
    profil = tabel.groupby(kolom_label).agg(jumlah_rt=("total_kasus", "size"), rata_balita=("kasus_balita", "mean"),
                                            rata_non_balita=("kasus_non_balita", "mean"), rata_total=("total_kasus", "mean"),
                                            median_total=("total_kasus", "median")).reset_index()
    profil = profil.sort_values(["rata_total", "median_total", "rata_balita"]).reset_index(drop=True)
    k = len(profil)
    nama = ["Rendah", "Tinggi"] if k == 2 else ["Rendah", "Sedang", "Tinggi"] if k == 3 else [f"Tingkat {i + 1}" for i in range(k)]
    profil["kategori"] = nama
    peringatan = []
    if k > 1 and np.any(np.diff(profil["rata_total"].values) <= 1e-9):
        peringatan.append("Rata-rata total kasus dua cluster atau lebih sama; urutan kategori tidak jelas dan jangan dipaksakan.")
    return dict(zip(profil[kolom_label], nama)), profil, peringatan


def silhouette_aman(xs, label):
    """Silhouette hanya dihitung bila ada minimal 2 cluster terisi dan jumlah cluster < jumlah sampel."""
    k_terisi = len(np.unique(label))
    if k_terisi < 2:
        return None, "Hanya ada satu cluster terisi; Silhouette tidak dapat dihitung."
    if k_terisi > len(label) - 1:
        return None, "Jumlah cluster harus lebih kecil dari jumlah sampel."
    return float(silhouette_score(xs, label)), ""


def data_silhouette(xs, label, kategori):
    """Nilai Silhouette tiap sampel (RT) beserta kategori clusternya untuk diagram batang."""
    skor, pesan = silhouette_aman(xs, label)
    if skor is None:
        return None
    nilai = silhouette_samples(xs, label)
    return pd.DataFrame({"silhouette": nilai, "kategori": np.asarray(kategori), "posisi": np.arange(len(nilai))})


def dbi_aman(xs, label):
    """Davies-Bouldin Index (DBI): rata-rata kemiripan tiap cluster dengan cluster terdekatnya. SEMAKIN KECIL SEMAKIN BAIK
    (0 = ideal). Syaratnya sama dengan Silhouette: minimal 2 cluster terisi dan jumlah cluster < jumlah sampel."""
    k_terisi = len(np.unique(label))
    if k_terisi < 2:
        return None, "Hanya ada satu cluster terisi; DBI tidak dapat dihitung."
    if k_terisi > len(label) - 1:
        return None, "Jumlah cluster harus lebih kecil dari jumlah sampel."
    return float(davies_bouldin_score(xs, label)), ""


def uji_shapiro(nilai):
    """Uji normalitas Shapiro-Wilk. None bila data kurang dari 3 atau semua nilai sama."""
    x = pd.Series(nilai).dropna().astype(float).values
    if len(x) < 3 or np.ptp(x) == 0:
        return None
    try:
        hasil = shapiro(x)
    except Exception:
        return None
    return {"W": float(hasil.statistic), "pvalue": float(hasil.pvalue), "n": int(len(x))}


def uji_wilcoxon(rekap):
    """Uji Wilcoxon berpasangan: kasus balita vs non-balita pada RT yang sama. Selisih nol diabaikan.
    Mengembalikan None bila tidak cukup data."""
    selisih = (rekap["kasus_balita"].astype(float) - rekap["kasus_non_balita"].astype(float))
    selisih = selisih[selisih != 0]
    if len(selisih) < 2:
        return None
    try:
        hasil = wilcoxon(selisih, alternative="two-sided", zero_method="wilcox")
    except ValueError:
        return None
    return {"statistic": float(hasil.statistic), "pvalue": float(hasil.pvalue), "n": int(len(selisih)),
            "median_selisih": float(np.median(selisih))}


def bandingkan_dua_indeks(sk, sm, dk, dm, ambang=0.01):
    """Kalimat perbandingan K-Means vs K-Medoids dari kedua indeks. Selisih < ambang dianggap hampir sama
    (patokan praktis, bukan ambang baku)."""
    def pilih(a, b, lebih_besar_baik):
        if a is None or b is None:
            return None
        if abs(a - b) < ambang:
            return "hampir sama"
        return "K-Means" if (a > b) == lebih_besar_baik else "K-Medoids"
    ps, pd_ = pilih(sk, sm, True), pilih(dk, dm, False)
    if ps is None or pd_ is None:
        return "Salah satu indeks tidak dapat dihitung, sehingga perbandingan tidak dapat disimpulkan."
    kal = [f"Menurut **Silhouette** (lebih besar lebih baik): {ps}.", f"Menurut **DBI** (lebih kecil lebih baik): {pd_}."]
    if ps == pd_:
        kal.append("Kedua indeks menunjuk hal yang sama." if ps != "hampir sama" else "Kedua metode hampir tidak berbeda pada kedua indeks.")
    else:
        kal.append("Kedua indeks tidak sepakat, sehingga tidak ada dasar menyatakan satu metode lebih baik.")
    return " ".join(kal)


def tafsir_silhouette(skor):
    if skor is None:
        return "Tidak dapat ditafsirkan."
    if skor > 0.70:
        return "Struktur cluster kuat."
    if skor > 0.50:
        return "Struktur cluster cukup baik."
    if skor > 0.25:
        return "Struktur cluster lemah (cluster berdekatan/tumpang tindih)."
    return "Hampir tidak ada struktur cluster."


def hitung_elbow(xs, kmaks=8):
    batas = min(kmaks, len(xs) - 1, len(np.unique(xs, axis=0)))
    return pd.DataFrame([{"k": k, "inertia": float(KMeans(n_clusters=k, random_state=42, n_init=10).fit(xs).inertia_)}
                         for k in range(2, batas + 1)])


def hitung_elbow_medoids(xs, kmaks=8):
    from sklearn_extra.cluster import KMedoids
    batas = min(kmaks, len(xs) - 1, len(np.unique(xs, axis=0)))
    return pd.DataFrame([{"k": k, "inertia": float(KMedoids(n_clusters=k, metric="euclidean", method="pam",
                                                            init="k-medoids++", max_iter=300, random_state=42).fit(xs).inertia_)}
                         for k in range(2, batas + 1)])


def kandidat_siku(elbow):
    """Titik terjauh dari garis lurus ujung-ke-ujung kurva. Hanya petunjuk, bukan bukti k optimal."""
    if len(elbow) < 3 or np.ptp(elbow["inertia"]) == 0:
        return None
    x = (elbow["k"] - elbow["k"].min()) / np.ptp(elbow["k"])
    y = (elbow["inertia"] - elbow["inertia"].min()) / np.ptp(elbow["inertia"])
    dx, dy = x.iloc[-1] - x.iloc[0], y.iloc[-1] - y.iloc[0]
    jarak = np.abs(dx * (y - y.iloc[0]) - dy * (x - x.iloc[0])) / np.hypot(dx, dy)
    return int(elbow["k"].iloc[int(np.argmax(jarak.values))])


def evaluasi_per_k(xs, kmaks=6):
    """Silhouette dan DBI K-Means dan K-Medoids untuk setiap k yang valid (dasar pemilihan k)."""
    batas = min(kmaks, len(xs) - 1, len(np.unique(xs, axis=0)))
    baris = []
    for k in range(2, batas + 1):
        lk, lm = jalankan_kmeans(xs, k)[0], jalankan_kmedoids(xs, k)[0]
        baris.append({"k": k, "silhouette_kmeans": silhouette_aman(xs, lk)[0], "silhouette_kmedoids": silhouette_aman(xs, lm)[0],
                      "dbi_kmeans": dbi_aman(xs, lk)[0], "dbi_kmedoids": dbi_aman(xs, lm)[0]})
    return pd.DataFrame(baris)


def stabilitas_bootstrap(xs, k, n_iter=20, seed=42):
    """Uji stabilitas cluster dengan bootstrap resampling RT (Adjusted Rand Index vs clustering asli)."""
    rng = np.random.RandomState(seed)
    n = len(xs)
    lk0 = jalankan_kmeans(xs, k)[0]
    lm0 = jalankan_kmedoids(xs, k)[0]
    hasil = {"kmeans": [], "kmedoids": []}
    for _ in range(n_iter):
        idx = rng.randint(0, n, size=n)
        xb = xs[idx]
        try:
            lbk = jalankan_kmeans(xb, k)[0]
            hasil["kmeans"].append(float(adjusted_rand_score(lk0[idx], lbk)))
        except Exception:
            pass
        try:
            lbm = jalankan_kmedoids(xb, k)[0]
            hasil["kmedoids"].append(float(adjusted_rand_score(lm0[idx], lbm)))
        except Exception:
            pass
    out = {}
    for m in ("kmeans", "kmedoids"):
        vals = np.asarray(hasil[m], dtype=float)
        out[m] = {"mean": (float(vals.mean()) if vals.size else None),
                  "std": (float(vals.std()) if vals.size else None),
                  "n": int(vals.size)}
    return out


def jalankan_clustering(rekap, k, scaler="standard"):
    """Jalankan K-Means dan K-Medoids pada matriks terstandar yang sama. RT tanpa kasus (total = 0) TIDAK diikutkan
    agar kategori Rendah tidak menjadi terlalu besar. Mengembalikan dict hasil."""
    n_nol = int((rekap["total_kasus"] == 0).sum())
    rekap = rekap[rekap["total_kasus"] > 0].reset_index(drop=True)
    if len(rekap) == 0:
        raise GalatData("Tidak ada RT yang memiliki kasus pada periode ini.")
    x, xs = siapkan_matriks(rekap, scaler=scaler)
    galat = cek_kelayakan(x, k)
    if galat:
        raise GalatData(" ".join(galat))
    tabel = rekap[["kelurahan", "rt", "rt_teks", "kasus_balita", "kasus_non_balita", "total_kasus"]].reset_index(drop=True).copy()
    hasil = {"k": k, "xs": xs, "tabel": tabel, "n_nol": n_nol}
    for kunci, fungsi in (("kmeans", jalankan_kmeans), ("kmedoids", jalankan_kmedoids)):
        label, medoid = fungsi(xs, k)
        tabel[f"label_{kunci}"] = label
        pemetaan, profil, peringatan = beri_kategori(tabel, f"label_{kunci}")
        tabel[f"kategori_{kunci}"] = tabel[f"label_{kunci}"].map(pemetaan)
        hasil[kunci] = {"profil": profil, "peringatan": peringatan,
                        "medoid": None if medoid is None else tabel.loc[medoid, ["kelurahan", "rt_teks", "kasus_balita",
                                                                                 "kasus_non_balita", "total_kasus", f"kategori_{kunci}"]].reset_index(drop=True)}
    elbow_km = hitung_elbow(xs)
    elbow_md = hitung_elbow_medoids(xs)
    hasil["elbow"], hasil["siku"] = elbow_km, kandidat_siku(elbow_km)
    hasil["elbow_medoids"], hasil["siku_medoids"] = elbow_md, kandidat_siku(elbow_md)
    return hasil
