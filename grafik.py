"""Semua kode grafik (Plotly). Dipanggil dari app.py: grafik.sebar(...), grafik.elbow(...), dst."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats

WARNA = {"Rendah": "#2E9E5B", "Sedang": "#F2C230", "Tinggi": "#D64545"}
URUTAN = ["Rendah", "Sedang", "Tinggi"]


def _gaya(fig):
    """Gaya seragam untuk semua grafik: latar transparan, grid halus, font konsisten."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#E5E7EB"),
        margin=dict(l=60, r=30, t=70, b=60),
        hoverlabel=dict(bgcolor="#1F2937", bordercolor="#374151", font_size=12),
    )
    fig.update_xaxes(gridcolor="rgba(148,163,184,0.15)", zerolinecolor="rgba(148,163,184,0.30)")
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.15)", zerolinecolor="rgba(148,163,184,0.30)")
    return fig


def _urut(seri):
    ada = list(pd.unique(seri.dropna()))
    return [k for k in URUTAN if k in ada] + sorted(k for k in ada if k not in URUTAN)


def batang_rt(rekap, judul):
    """Kasus balita dan non-balita pada setiap RT (semua RT, termasuk yang nol)."""
    d = rekap.copy()
    d["RT"] = d["kelurahan"].str.replace("Harapan Baru", "HB").str.replace("Rapak Dalam", "RD") + " RT " + d["rt_teks"]
    m = d.melt(id_vars="RT", value_vars=["kasus_balita", "kasus_non_balita"], var_name="Kelompok", value_name="Kasus")
    m["Kelompok"] = m["Kelompok"].map({"kasus_balita": "Balita", "kasus_non_balita": "Non-balita"})
    fig = px.bar(m, x="RT", y="Kasus", color="Kelompok", title=judul,
                 color_discrete_map={"Balita": "#4C78A8", "Non-balita": "#F58518"})
    fig.update_layout(xaxis_tickangle=-70, height=420)
    return _gaya(fig)


def elbow(tabel, kandidat, judul="Metode Elbow", k_terpilih=None):
    fig = go.Figure(go.Scatter(x=tabel["k"], y=tabel["inertia"], mode="lines+markers", name="Inertia (WCSS)"))
    if kandidat is not None:
        y = float(tabel.loc[tabel["k"] == kandidat, "inertia"].iloc[0])
        fig.add_trace(go.Scatter(x=[kandidat], y=[y], mode="markers", name=f"Kandidat siku (k={kandidat})",
                                 marker=dict(size=14, color="#D64545", symbol="diamond")))
    if k_terpilih is not None and k_terpilih in set(tabel["k"]):
        y = float(tabel.loc[tabel["k"] == k_terpilih, "inertia"].iloc[0])
        fig.add_trace(go.Scatter(x=[k_terpilih], y=[y], mode="markers", name=f"k terpilih (k={k_terpilih})",
                                 marker=dict(size=14, color="#F59E0B", symbol="circle")))
    fig.update_layout(title=judul, xaxis_title="Jumlah cluster (k)", yaxis_title="Inertia / WCSS",
                      height=360, xaxis=dict(dtick=1))
    return _gaya(fig)


def sebar(tabel, kolom_kategori, judul):
    """Scatter plot: sumbu X = kasus balita, sumbu Y = kasus non-balita, warna = kategori cluster."""
    d = tabel.copy()
    d["RT"] = d["kelurahan"] + " RT " + d["rt_teks"]
    kat = _urut(d[kolom_kategori])
    fig = px.scatter(d, x="kasus_balita", y="kasus_non_balita", color=kolom_kategori, category_orders={kolom_kategori: kat},
                     color_discrete_map=WARNA, hover_name="RT",
                     hover_data={"kasus_balita": True, "kasus_non_balita": True, "total_kasus": True, kolom_kategori: True},
                     labels={"kasus_balita": "Jumlah kasus balita", "kasus_non_balita": "Jumlah kasus non-balita",
                             "total_kasus": "Total kasus", kolom_kategori: "Kategori"}, title=judul)
    fig.update_traces(marker=dict(size=6, line=dict(width=0.4, color="white"), opacity=0.85))
    fig.update_layout(height=430, legend_title="Kategori")
    return _gaya(fig)


def bandingkan_silhouette(skor_kmeans, skor_kmedoids):
    nilai = [skor_kmeans, skor_kmedoids]
    fig = go.Figure(go.Bar(x=["K-Means", "K-Medoids"], y=[v if v is not None else 0 for v in nilai],
                           text=[f"{v:.3f}" if v is not None else "tidak tersedia" for v in nilai],
                           textposition="outside", marker_color=["#4C78A8", "#54A24B"]))
    fig.update_layout(title="Perbandingan Silhouette Coefficient", yaxis_title="Silhouette", height=340,
                      yaxis=dict(range=[min(-0.1, min(v or 0 for v in nilai) - 0.1), 1]))
    return _gaya(fig)


def silhouette_diagram(data, judul, rata_rata=None):
    """Diagram Silhouette tiap RT, diurutkan per kategori cluster."""
    d = data.copy()
    urut = _urut(d["kategori"])
    d["_urut"] = d["kategori"].map({k: i for i, k in enumerate(urut)}).fillna(len(urut))
    d = d.sort_values(["_urut", "silhouette"], ascending=[True, False]).reset_index(drop=True)
    d["posisi"] = np.arange(len(d))
    fig = go.Figure()
    for kat in urut:
        sub = d[d["kategori"] == kat]
        fig.add_trace(go.Bar(x=sub["posisi"], y=sub["silhouette"], name=kat,
                             marker_color=WARNA.get(kat, "#888888")))
    if rata_rata is not None:
        fig.add_hline(y=rata_rata, line_dash="dash", line_color="#D64545",
                      annotation_text=f"Rata-rata {rata_rata:.3f}", annotation_position="top right")
    fig.add_hline(y=0, line_color="#888888", line_width=1)
    fig.update_layout(title=judul, xaxis_title="RT (diurutkan per kategori)", yaxis_title="Nilai Silhouette",
                      height=400, bargap=0, legend_title="Kategori")
    return _gaya(fig)


def bandingkan_dbi(dbi_kmeans, dbi_kmedoids):
    nilai = [dbi_kmeans, dbi_kmedoids]
    fig = go.Figure(go.Bar(x=["K-Means", "K-Medoids"], y=[v if v is not None else 0 for v in nilai],
                           text=[f"{v:.3f}" if v is not None else "tidak tersedia" for v in nilai],
                           textposition="outside", marker_color=["#4C78A8", "#54A24B"]))
    fig.update_layout(title="Perbandingan Davies-Bouldin Index (lebih kecil lebih baik)", yaxis_title="DBI", height=340,
                      yaxis=dict(range=[0, max([v or 0 for v in nilai] + [0.1]) * 1.25]))
    return _gaya(fig)


def dbi_per_k(tabel):
    m = tabel.melt(id_vars="k", value_vars=["dbi_kmeans", "dbi_kmedoids"], var_name="Metode", value_name="DBI")
    m["Metode"] = m["Metode"].map({"dbi_kmeans": "K-Means", "dbi_kmedoids": "K-Medoids"})
    fig = px.line(m, x="k", y="DBI", color="Metode", markers=True, title="DBI untuk beberapa nilai k (lebih kecil lebih baik)")
    fig.update_layout(height=340, xaxis=dict(dtick=1), xaxis_title="Jumlah cluster (k)")
    return _gaya(fig)


def silhouette_per_k(tabel):
    m = tabel.melt(id_vars="k", value_vars=["silhouette_kmeans", "silhouette_kmedoids"], var_name="Metode", value_name="Silhouette")
    m["Metode"] = m["Metode"].map({"silhouette_kmeans": "K-Means", "silhouette_kmedoids": "K-Medoids"})
    fig = px.line(m, x="k", y="Silhouette", color="Metode", markers=True, title="Silhouette untuk beberapa nilai k")
    fig.update_layout(height=340, xaxis=dict(dtick=1), xaxis_title="Jumlah cluster (k)")
    return _gaya(fig)


# ---------- Grafik tambahan untuk tahap Data Preparation dan EDA ----------
def donut(balita, non_balita):
    fig = go.Figure(go.Pie(labels=["Balita", "Non-balita"], values=[balita, non_balita], hole=0.55,
                           marker=dict(colors=["#4C78A8", "#F58518"]), textinfo="label+value+percent"))
    fig.update_layout(title="Proporsi kasus balita dan non-balita", height=340, showlegend=False)
    return _gaya(fig)


def batang_top(rekap, topn=10):
    d = rekap.sort_values("total_kasus", ascending=False).head(topn).iloc[::-1].copy()
    d["RT"] = d["kelurahan"].str.replace("Harapan Baru", "HB").str.replace("Rapak Dalam", "RD") + " RT " + d["rt_teks"]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=d["RT"], x=d["kasus_balita"], name="Balita", orientation="h", marker_color="#4C78A8"))
    fig.add_trace(go.Bar(y=d["RT"], x=d["kasus_non_balita"], name="Non-balita", orientation="h", marker_color="#F58518"))
    fig.update_layout(barmode="stack", title=f"{len(d)} RT dengan kasus terbanyak", xaxis_title="Jumlah kasus", height=340)
    return _gaya(fig)


def trend_multi_bulanan(trend_df, judul="Tren Kasus per Bulan"):
    """Multi-line chart: kasus balita dan non-balita per bulan."""
    d = trend_df.sort_values("bulan").copy()
    nama = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
    d["nama_bulan"] = d["bulan"].map(lambda m: nama[m - 1])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d["nama_bulan"], y=d["Balita"], mode="lines+markers", name="Balita",
                             line=dict(color="#4C78A8", width=3), marker=dict(size=8)))
    fig.add_trace(go.Scatter(x=d["nama_bulan"], y=d["Non-balita"], mode="lines+markers", name="Non-balita",
                             line=dict(color="#F58518", width=3), marker=dict(size=8)))
    fig.update_layout(title=judul, xaxis_title="Bulan", yaxis_title="Jumlah kasus", height=360)
    return _gaya(fig)


def histogram(rekap_berkasus):
    x = pd.Series(rekap_berkasus["total_kasus"]).dropna().astype(float)
    lo, hi = int(np.floor(x.min())), int(np.ceil(x.max()))
    fig = px.histogram(rekap_berkasus, x="total_kasus",
                       title="Sebaran total kasus per RT (hanya RT yang memiliki kasus)",
                       labels={"total_kasus": "Total kasus per RT"})
    fig.update_traces(marker_color="#54A24B", xbins=dict(start=lo - 0.5, end=hi + 0.5, size=1))
    fig.update_layout(yaxis_title="Jumlah RT", height=340, bargap=0.05,
                      xaxis=dict(dtick=1, tick0=0))
    return _gaya(fig)


def histogram_kde(rekap_berkasus, kolom="total_kasus", judul=None):
    """Histogram + KDE untuk kolom kasus per RT (total/balita/non-balita)."""
    if judul is None:
        judul = f"Histogram + KDE {kolom.replace('_', ' ').title()} per RT"
    x = pd.Series(rekap_berkasus[kolom]).dropna().astype(float).values
    lo, hi = int(np.floor(x.min())), int(np.ceil(x.max()))
    nbins = max(hi - lo + 1, 1)
    fig = go.Figure()
    fig.add_trace(go.Histogram(x=x, name="Histogram", marker_color="#54A24B", opacity=0.65,
                               xbins=dict(start=lo - 0.5, end=hi + 0.5, size=1), histnorm=""))
    if len(x) >= 2 and np.ptp(x) > 0:
        from scipy.stats import gaussian_kde
        kde = gaussian_kde(x)
        xs = np.linspace(x.min(), x.max(), 200)
        ys = kde(xs)
        bin_width = (x.max() - x.min()) / nbins if nbins > 0 else 1
        ys_scaled = ys * len(x) * bin_width
        fig.add_trace(go.Scatter(x=xs, y=ys_scaled, mode="lines", name="KDE",
                                 line=dict(color="#F59E0B", width=2.5)))
    fig.update_layout(title=judul, xaxis_title="Total kasus per RT", yaxis_title="Jumlah RT",
                      height=360, bargap=0.05, xaxis=dict(dtick=1, tick0=0))
    return _gaya(fig)


def korelasi(rekap, kolom=None, metode="pearson", judul=None):
    """Heatmap korelasi (Pearson/Spearman) antar kolom numerik rekap."""
    if kolom is None:
        kolom = [c for c in ["kasus_balita", "kasus_non_balita", "total_kasus"] if c in rekap.columns]
    d = rekap[kolom].apply(pd.to_numeric, errors="coerce")
    m = d.corr(method=metode)
    if judul is None:
        judul = f"Matriks Korelasi ({metode.capitalize()})"
    fig = go.Figure(go.Heatmap(z=m.values, x=m.columns, y=m.index, zmin=-1, zmax=1,
                                colorscale="RdBu", reversescale=True, text=m.round(2).values,
                                texttemplate="%{text}", showscale=True))
    fig.update_layout(title=judul, height=360, xaxis_title="", yaxis_title="")
    return _gaya(fig)


def bandingkan_volume(sebelum, sesudah):
    fig = go.Figure(go.Bar(x=["Sebelum cleaning", "Sesudah cleaning"], y=[sebelum, sesudah], text=[sebelum, sesudah],
                           textposition="outside", cliponaxis=False, marker_color=["#EF4444", "#22C55E"]))
    fig.update_layout(title="Volume data", yaxis_title="Jumlah baris", height=340,
                      yaxis=dict(range=[0, max(sebelum, sesudah, 1) * 1.15]))
    return _gaya(fig)


def qq_plot(nilai, judul, label_sumbu):
    """QQ plot terhadap distribusi normal: titik mendekati garis berarti makin normal."""
    x = pd.Series(nilai).dropna().astype(float).values
    (teoretis, terurut), (slope, intercept, _) = stats.probplot(x, dist="norm")
    garis = slope * np.asarray(teoretis) + intercept
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=teoretis, y=terurut, mode="markers", name="Data", marker=dict(size=8, opacity=0.75)))
    fig.add_trace(go.Scatter(x=teoretis, y=garis, mode="lines", name="Garis normal",
                             line=dict(color="#D64545", dash="dash")))
    fig.update_layout(title=judul, xaxis_title="Kuantil teoretis (normal)", yaxis_title=label_sumbu, height=400)
    return _gaya(fig)


def bar_ir_top(df, topn=10, judul="Top-10 RT dengan Incidence Rate Tertinggi"):
    d = df.sort_values("ir", ascending=False).head(topn).iloc[::-1].copy()
    d["RT"] = d["kelurahan"].str.replace("Harapan Baru", "HB").str.replace("Rapak Dalam", "RD") + " RT " + d["rt_teks"]
    fig = go.Figure(go.Bar(y=d["RT"], x=d["ir"], orientation="h", marker_color="#A855F7",
                            text=d["ir"].round(2), textposition="outside"))
    fig.update_layout(title=judul, xaxis_title="Incidence Rate (per 1000 penduduk)", height=360)
    return _gaya(fig)


def scatter_populasi_kasus(df, judul="Scatter: Populasi vs Kasus per RT"):
    d = df.copy()
    d["RT"] = d["kelurahan"].str.replace("Harapan Baru", "HB").str.replace("Rapak Dalam", "RD") + " RT " + d["rt_teks"]
    fig = px.scatter(d, x="populasi", y="total_kasus", color="kelurahan", hover_name="RT",
                     labels={"populasi": "Jumlah penduduk per RT", "total_kasus": "Total kasus per RT",
                             "kelurahan": "Kelurahan"}, title=judul)
    fig.update_traces(marker=dict(size=8, opacity=0.8))
    fig.update_layout(height=360)
    return _gaya(fig)


def scatter_z(norm, judul="Z-score kasus per RT"):
    d = norm.copy()
    if "RT" not in d.columns:
        d["RT"] = d["kelurahan"].str.replace("Harapan Baru", "HB").str.replace("Rapak Dalam", "RD") + " RT " + d["rt_teks"]
    fig = px.scatter(d, x="z_kasus_balita", y="z_kasus_non_balita", hover_name="RT",
                     labels={"z_kasus_balita": "Z-score kasus balita", "z_kasus_non_balita": "Z-score kasus non-balita"},
                     title=judul)
    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.add_vline(x=0, line_dash="dash", line_color="gray")
    fig.update_traces(marker=dict(size=10, opacity=0.75))
    fig.update_layout(height=420)
    return _gaya(fig)


def paired_umur(rekap, judul="Kasus Balita vs Non-balita per RT"):
    """Garis penghubung nilai balita dan non-balita pada RT yang sama (visual uji berpasangan)."""
    d = rekap[["kelurahan", "rt_teks", "kasus_balita", "kasus_non_balita"]].copy()
    d["RT"] = d["kelurahan"].str.replace("Harapan Baru", "HB").str.replace("Rapak Dalam", "RD") + " RT " + d["rt_teks"]
    fig = go.Figure()
    for _, r in d.iterrows():
        fig.add_trace(go.Scatter(x=["Balita", "Non-balita"], y=[r["kasus_balita"], r["kasus_non_balita"]],
                                 mode="lines+markers", line=dict(color="rgba(148,163,184,0.35)", width=1),
                                 marker=dict(size=4, color="#94A3B8"), showlegend=False,
                                 hovertemplate=f"{r['RT']}<br>%{{x}}: %{{y}} kasus<extra></extra>"))
    median = [d["kasus_balita"].median(), d["kasus_non_balita"].median()]
    fig.add_trace(go.Scatter(x=["Balita", "Non-balita"], y=median, mode="lines+markers", name="Median",
                             line=dict(color="#F59E0B", width=4), marker=dict(size=10)))
    fig.update_layout(title=judul, yaxis_title="Jumlah kasus per RT", height=400, showlegend=True)
    return _gaya(fig)


def hist_selisih(rekap, judul="Sebaran Selisih Balita - Non-balita"):
    d = pd.DataFrame({"selisih": rekap["kasus_balita"].astype(float) - rekap["kasus_non_balita"].astype(float)})
    rentang = int(d["selisih"].max() - d["selisih"].min()) + 1
    fig = px.histogram(d, x="selisih", nbins=max(rentang, 1), title=judul,
                       labels={"selisih": "Selisih kasus (balita - non-balita)"})
    fig.update_traces(marker_color="#54A24B")
    fig.add_vline(x=0, line_dash="dash", line_color="#EF4444")
    fig.add_vline(x=float(d["selisih"].median()), line_dash="dot", line_color="#F59E0B",
                  annotation_text=f"Median {d['selisih'].median():+.1f}", annotation_position="top right")
    fig.update_layout(yaxis_title="Jumlah RT", height=400, bargap=0.1)
    return _gaya(fig)


def bandingkan_kelurahan(tabel):
    """tabel: kolom kelurahan, sebelum, sesudah."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=tabel["kelurahan"], y=tabel["sebelum"], name="Sebelum cleaning", marker_color="#EF4444",
                         text=tabel["sebelum"], textposition="outside", cliponaxis=False))
    fig.add_trace(go.Bar(x=tabel["kelurahan"], y=tabel["sesudah"], name="Sesudah cleaning", marker_color="#22C55E",
                         text=tabel["sesudah"], textposition="outside", cliponaxis=False))
    fig.update_layout(barmode="group", title="Jumlah baris per kelurahan", yaxis_title="Jumlah baris", height=340,
                      yaxis=dict(range=[0, max(int(tabel["sebelum"].max()), int(tabel["sesudah"].max()), 1) * 1.15]))
    return _gaya(fig)


def boxplot_umur(rekap, judul="Box Plot Kasus Balita vs Non-balita per RT"):
    """Box plot standar membandingkan kasus balita dan non-balita per RT."""
    d = rekap[["kasus_balita", "kasus_non_balita"]].copy()
    m = d.melt(var_name="Kelompok", value_name="Kasus")
    m["Kelompok"] = m["Kelompok"].map({"kasus_balita": "Balita", "kasus_non_balita": "Non-balita"})
    fig = px.box(m, x="Kelompok", y="Kasus", color="Kelompok", title=judul, points="all",
                 color_discrete_map={"Balita": "#4C78A8", "Non-balita": "#F58518"})
    fig.update_traces(marker=dict(size=5, opacity=0.7))
    fig.update_layout(height=400, showlegend=False, xaxis_title="Kelompok umur", yaxis_title="Jumlah kasus per RT")
    return _gaya(fig)


def violin_umur(rekap, judul="Violin Plot Kasus Balita vs Non-balita per RT"):
    """Violin plot standar membandingkan kasus balita dan non-balita per RT."""
    d = rekap[["kasus_balita", "kasus_non_balita"]].copy()
    m = d.melt(var_name="Kelompok", value_name="Kasus")
    m["Kelompok"] = m["Kelompok"].map({"kasus_balita": "Balita", "kasus_non_balita": "Non-balita"})
    fig = px.violin(m, x="Kelompok", y="Kasus", color="Kelompok", box=True, points="all", title=judul,
                    color_discrete_map={"Balita": "#4C78A8", "Non-balita": "#F58518"})
    fig.update_traces(meanline_visible=True)
    fig.update_layout(height=400, showlegend=False, xaxis_title="Kelompok umur", yaxis_title="Jumlah kasus per RT")
    return _gaya(fig)
