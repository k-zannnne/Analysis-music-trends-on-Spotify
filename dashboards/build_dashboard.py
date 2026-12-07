"""
Spotify Music Trends - Dashboard
================================

Tạo dashboard tĩnh (PNG + PDF) từ dữ liệu đã làm sạch
`data/processed/spotify_tracks_cleaned.csv`.

Kết quả:
    dashboards/spotify_dashboard_overview.png   Trang 1 - Tổng quan & độ phổ biến
    dashboards/spotify_dashboard_audio.png      Trang 2 - Đặc trưng âm thanh
    dashboards/spotify_dashboard.pdf            Cả 2 trang trong 1 file PDF
    dashboards/screenshots/*.png                Từng biểu đồ riêng lẻ (dùng cho báo cáo/slide)

Cách chạy (từ thư mục gốc của repo):
    python dashboards/build_dashboard.py
    python dashboards/build_dashboard.py --genres pop k-pop edm      # lọc theo thể loại
    python dashboards/build_dashboard.py --show                      # mở cửa sổ xem trực tiếp

Chỉ dùng các thư viện đã có trong requirements.txt (pandas, numpy, matplotlib).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import matplotlib.colors
import matplotlib.patches
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd

# --------------------------------------------------------------------------- #
# Đường dẫn
# --------------------------------------------------------------------------- #
ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "spotify_tracks_cleaned.csv"
OUT_DIR = ROOT / "dashboards"
SHOT_DIR = OUT_DIR / "screenshots"

# --------------------------------------------------------------------------- #
# Bảng màu & kiểu chữ
# --------------------------------------------------------------------------- #
SURFACE = "#ffffff"
PAGE_BG = "#f6f6f4"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
AXIS = "#bdbdbd"

BLUE = "#257de0"      # màu chính (1 chuỗi dữ liệu)
ORANGE = "#f47230"    # chuỗi thứ 2 khi so sánh 2 nhóm
RED = "#ec4647"       # cực âm của thang phân kỳ
NEUTRAL = "#c9c9c9"   # điểm giữa / phần còn lại

# Thang tuần tự 1 màu (xanh, nhạt -> đậm) cho heatmap và nhóm có thứ tự
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
ORDINAL_3 = ["#84b9f3", "#338ced", "#1757ac"]  # Low / Medium / High

AUDIO_FEATURES = [
    "danceability", "energy", "valence", "acousticness",
    "instrumentalness", "speechiness", "liveness",
]
FEATURE_LABELS = {
    "danceability": "Danceability",
    "energy": "Energy",
    "valence": "Valence",
    "acousticness": "Acousticness",
    "instrumentalness": "Instrumentalness",
    "speechiness": "Speechiness",
    "liveness": "Liveness",
    "loudness": "Loudness",
    "tempo": "Tempo",
    "duration_min": "Thời lượng (phút)",
}
DURATION_ORDER = ["Short", "Medium", "Long", "Very long"]
DURATION_LABELS = {
    "Short": "Ngắn\n(< 2.5')",
    "Medium": "Trung bình\n(2.5–4')",
    "Long": "Dài\n(4–6')",
    "Very long": "Rất dài\n(> 6')",
}
POP_GROUP_ORDER = ["Low", "Medium", "High"]
POP_GROUP_LABELS = {"Low": "Thấp (0–30)", "Medium": "Trung bình (31–60)", "High": "Cao (61–100)"}


def setup_style() -> None:
    """Cấu hình matplotlib: nền trắng, lưới mờ, chữ hỗ trợ tiếng Việt."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        # Segoe UI có sẵn trên Windows; DejaVu Sans đi kèm matplotlib -> luôn có dấu tiếng Việt
        "font.sans-serif": ["Segoe UI", "Inter", "DejaVu Sans", "Arial"],
        "font.size": 10,
        "text.color": TEXT,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": TEXT_2,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": False,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": TEXT_2,
        "ytick.color": TEXT_2,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "figure.facecolor": PAGE_BG,
        "savefig.facecolor": PAGE_BG,
    })


# --------------------------------------------------------------------------- #
# Dữ liệu
# --------------------------------------------------------------------------- #
def load_data(path: Path = DATA_PATH, genres: list[str] | None = None) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise SystemExit(
            f"Không tìm thấy file dữ liệu: {path}\n"
            "-> Thư mục 'dashboards/' phải nằm ngay trong thư mục gốc của repo "
            "(cùng cấp với 'data/' và 'notebooks/'), hoặc truyền đường dẫn bằng --data."
        )
    df = pd.read_csv(path, encoding="utf-8-sig")
    df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")], errors="ignore")
    df["explicit"] = df["explicit"].astype(str).str.lower().eq("true")

    if genres:
        wanted = {g.strip().lower() for g in genres}
        df = df[df["track_genre"].str.lower().isin(wanted)]
        if df.empty:
            raise SystemExit(f"Không có bài hát nào thuộc thể loại: {', '.join(sorted(wanted))}")
    return df


def compute_kpis(df: pd.DataFrame) -> list[tuple[str, str, str]]:
    """(nhãn, giá trị, chú thích) cho hàng thẻ KPI."""
    n = len(df)
    high_share = (df["popularity_group"] == "High").mean() * 100
    return [
        ("Tổng số bài hát", f"{n:,}".replace(",", "."), "sau khi loại trùng track_id"),
        ("Nghệ sĩ", f"{df['artists'].nunique():,}".replace(",", "."), "tổ hợp nghệ sĩ khác nhau"),
        ("Thể loại", f"{df['track_genre'].nunique()}", "track_genre"),
        ("Popularity TB", f"{df['popularity'].mean():.1f}", f"trung vị {df['popularity'].median():.0f} / 100"),
        ("Thời lượng TB", f"{df['duration_min'].mean():.2f}'", "phút mỗi bài"),
        ("Bài phổ biến cao", f"{high_share:.1f}%", "popularity > 60"),
    ]


# --------------------------------------------------------------------------- #
# Các thành phần vẽ
# --------------------------------------------------------------------------- #
def _value_grid(ax, axis: str = "x") -> None:
    ax.grid(axis=axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _subtitle(ax, text: str) -> None:
    """Dòng chú thích nhỏ nằm giữa tiêu đề và vùng vẽ (gọi sau ax.set_title)."""
    ax.set_title(ax.get_title(loc="left"), loc="left", pad=24)
    ax.text(0, 1.02, text, transform=ax.transAxes, fontsize=8.5, color=TEXT_2, va="bottom")


def draw_kpi(ax, label: str, value: str, note: str) -> None:
    ax.set_facecolor(SURFACE)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.add_patch(matplotlib.patches.Rectangle((0, 0), 0.025, 1, transform=ax.transAxes,
                                              color=BLUE, clip_on=False))
    ax.text(0.09, 0.74, label, transform=ax.transAxes, fontsize=9.5, color=TEXT_2, va="center")
    ax.text(0.09, 0.42, value, transform=ax.transAxes, fontsize=21, fontweight="bold",
            color=TEXT, va="center")
    ax.text(0.09, 0.14, note, transform=ax.transAxes, fontsize=8, color=TEXT_2, va="center")


def plot_popularity_hist(ax, df: pd.DataFrame) -> None:
    bins = np.arange(0, 105, 5)
    counts, edges = np.histogram(df["popularity"], bins=bins)
    ax.bar(edges[:-1], counts, width=4.3, align="edge", color=BLUE)
    mean = df["popularity"].mean()
    ax.axvline(mean, color=TEXT, linewidth=1, linestyle=(0, (3, 3)))
    ax.text(mean + 1.5, counts.max() * 0.95, f"TB = {mean:.1f}", fontsize=9, color=TEXT)
    zero_share = (df["popularity"] == 0).mean() * 100
    ax.set_title("Phân bố độ phổ biến (popularity)")
    _subtitle(ax, f"{zero_share:.1f}% bài hát có popularity = 0")
    ax.set_xlabel("Popularity")
    ax.set_ylabel("Số bài hát")
    ax.set_xlim(0, 100)
    _value_grid(ax, "y")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1000:.0f}k" if v else "0"))


def plot_popularity_groups(ax, df: pd.DataFrame) -> None:
    share = df["popularity_group"].value_counts(normalize=True).reindex(POP_GROUP_ORDER).fillna(0) * 100
    left = 0.0
    for grp, color in zip(POP_GROUP_ORDER, ORDINAL_3):
        w = share[grp]
        ax.barh(0, w, left=left, height=0.55, color=color, edgecolor=SURFACE, linewidth=2)
        if w >= 6:
            ax.text(left + w / 2, 0, f"{w:.1f}%", ha="center", va="center",
                    color="white" if grp != "Low" else TEXT, fontsize=10, fontweight="bold")
        left += w
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.6, 0.6)
    ax.set_yticks([])
    ax.set_xticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Tỷ trọng theo nhóm độ phổ biến")
    handles = [matplotlib.patches.Patch(color=c, label=POP_GROUP_LABELS[g]) for g, c in zip(POP_GROUP_ORDER, ORDINAL_3)]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=3, handlelength=1.2)


def plot_top_genres(ax, df: pd.DataFrame, top: int = 10) -> None:
    g = df.groupby("track_genre")["popularity"].agg(["mean", "size"])
    g = g[g["size"] >= 50].sort_values("mean", ascending=False).head(top)[::-1]
    ax.barh(g.index, g["mean"], height=0.6, color=BLUE)
    for y, v in enumerate(g["mean"]):
        ax.text(v + 0.8, y, f"{v:.1f}", va="center", fontsize=8.5, color=TEXT)
    ax.set_title(f"Top {len(g)} thể loại có popularity TB cao nhất")
    _subtitle(ax, "chỉ tính thể loại có ≥ 50 bài")
    ax.set_xlabel("Popularity trung bình")
    ax.set_xlim(0, g["mean"].max() * 1.15)
    _value_grid(ax, "x")


def plot_top_artists(ax, df: pd.DataFrame, top: int = 10, min_tracks: int = 10) -> None:
    a = df.groupby("artists")["popularity"].agg(["mean", "size"])
    a = a[a["size"] >= min_tracks].sort_values("mean", ascending=False).head(top)[::-1]
    labels = [s if len(s) <= 26 else s[:24] + "…" for s in a.index.str.replace(";", ", ")]
    ax.barh(labels, a["mean"], height=0.6, color=BLUE)
    for y, (v, n) in enumerate(zip(a["mean"], a["size"])):
        ax.text(v + 0.8, y, f"{v:.1f}  ({n} bài)", va="center", fontsize=8.5, color=TEXT)
    ax.set_title(f"Top {len(a)} nghệ sĩ theo popularity TB")
    _subtitle(ax, f"chỉ tính nghệ sĩ có ≥ {min_tracks} bài")
    ax.set_xlabel("Popularity trung bình")
    ax.set_xlim(0, a["mean"].max() * 1.3 if len(a) else 1)
    _value_grid(ax, "x")


def plot_duration(ax, df: pd.DataFrame) -> None:
    d = df.groupby("duration_category", observed=True)["popularity"].agg(["mean", "size"]).reindex(DURATION_ORDER)
    x = np.arange(len(d))
    ax.bar(x, d["mean"], width=0.55, color=BLUE)
    for xi, (v, n) in enumerate(zip(d["mean"], d["size"])):
        if pd.notna(v):
            ax.text(xi, v + 0.6, f"{v:.1f}", ha="center", fontsize=9, color=TEXT, fontweight="bold")
            ax.text(xi, 1.2, f"n={int(n):,}".replace(",", "."), ha="center", fontsize=7.5, color="white")
    ax.set_xticks(x, [DURATION_LABELS[c] for c in DURATION_ORDER])
    ax.set_title("Popularity TB theo nhóm thời lượng")
    ax.set_ylabel("Popularity trung bình")
    ax.set_ylim(0, np.nanmax(d["mean"]) * 1.18)
    _value_grid(ax, "y")


def plot_explicit(ax, df: pd.DataFrame) -> None:
    e = df.groupby("explicit")["popularity"].agg(["mean", "median", "size"]).reindex([False, True])
    labels = ["Non-explicit", "Explicit"]
    x = np.arange(2)
    ax.bar(x, e["mean"], width=0.5, color=[BLUE, ORANGE])
    for xi, (mean, med, n) in enumerate(zip(e["mean"], e["median"], e["size"])):
        if pd.notna(mean):
            ax.text(xi, mean + 0.6, f"{mean:.1f}", ha="center", fontsize=9.5, fontweight="bold", color=TEXT)
            ax.text(xi, -0.08, f"trung vị {med:.0f} · {n / len(df) * 100:.1f}% số bài",
                    ha="center", va="top", fontsize=8, color=TEXT_2, transform=ax.get_xaxis_transform())
    ax.set_xticks(x, labels)
    ax.tick_params(axis="x", pad=2)
    ax.set_title("Explicit vs Non-explicit")
    ax.set_ylabel("Popularity trung bình")
    ax.set_ylim(0, np.nanmax(e["mean"]) * 1.2)
    _value_grid(ax, "y")


def plot_feature_correlation(ax, df: pd.DataFrame) -> None:
    feats = AUDIO_FEATURES + ["loudness", "tempo", "duration_min"]
    corr = df[feats].corrwith(df["popularity"]).sort_values()
    colors = [RED if v < 0 else BLUE for v in corr]
    labels = [FEATURE_LABELS[f] for f in corr.index]
    ax.barh(labels, corr.values, height=0.6, color=colors)
    lim = max(abs(corr.min()), abs(corr.max())) * 1.35
    for y, v in enumerate(corr.values):
        ax.text(v + (0.004 if v >= 0 else -0.004), y, f"{v:+.3f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=8.5, color=TEXT)
    ax.axvline(0, color=AXIS, linewidth=1)
    ax.set_xlim(-lim, lim)
    ax.set_title("Tương quan giữa từng đặc trưng và popularity")
    _subtitle(ax, "hệ số Pearson r — xanh: tương quan dương, đỏ: tương quan âm")
    ax.set_xlabel("r")
    _value_grid(ax, "x")


def plot_audio_profile(ax, df: pd.DataFrame) -> None:
    """So sánh trung bình đặc trưng âm thanh giữa nhóm popularity Cao và Thấp (dot plot)."""
    prof = df.groupby("popularity_group", observed=True)[AUDIO_FEATURES].mean()
    if not {"High", "Low"}.issubset(prof.index):
        ax.text(0.5, 0.5, "Không đủ dữ liệu cho cả 2 nhóm", ha="center", transform=ax.transAxes)
        ax.set_axis_off()
        return
    feats = AUDIO_FEATURES[::-1]
    y = np.arange(len(feats))
    low, high = prof.loc["Low", feats].values, prof.loc["High", feats].values
    ax.hlines(y, np.minimum(low, high), np.maximum(low, high), color=NEUTRAL, linewidth=2, zorder=1)
    ax.scatter(low, y, s=70, color=ORANGE, edgecolor=SURFACE, linewidth=2, zorder=3,
               label=POP_GROUP_LABELS["Low"])
    ax.scatter(high, y, s=70, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=3,
               label=POP_GROUP_LABELS["High"])
    ax.set_yticks(y, [FEATURE_LABELS[f] for f in feats])
    ax.set_xlim(0, 1)
    ax.set_xlabel("Giá trị trung bình (0–1)")
    ax.set_title("Chân dung âm thanh: nhóm phổ biến Cao vs Thấp")
    ax.legend(loc="lower right")
    _value_grid(ax, "x")


def plot_genre_heatmap(ax, df: pd.DataFrame, top: int = 12) -> None:
    top_genres = (df.groupby("track_genre")["popularity"].mean()
                  .sort_values(ascending=False).head(top).index)
    feats = ["danceability", "energy", "valence", "acousticness", "speechiness", "instrumentalness"]
    h = df[df["track_genre"].isin(top_genres)].groupby("track_genre")[feats].mean().reindex(top_genres)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blue_seq", BLUE_RAMP)
    im = ax.imshow(h.values, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(feats)), [FEATURE_LABELS[f] for f in feats], rotation=0, fontsize=8.5)
    ax.set_yticks(range(len(h)), h.index)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    # khe trắng giữa các ô
    ax.set_xticks(np.arange(-0.5, len(feats)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(h)), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2)
    ax.tick_params(which="minor", length=0)
    for i in range(h.shape[0]):
        for j in range(h.shape[1]):
            v = h.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7.5,
                    color="white" if v > 0.5 else TEXT)
    ax.set_title(f"Đặc trưng âm thanh của {len(h)} thể loại phổ biến nhất")
    _subtitle(ax, "giá trị trung bình, sắp theo popularity TB giảm dần")
    cb = plt.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=TEXT_2)


def plot_binned_trend(ax, df: pd.DataFrame, features=("danceability", "energy", "valence")) -> None:
    """Popularity TB theo từng khoảng giá trị (bin 0.1) của các đặc trưng — small multiples gộp 1 trục."""
    bins = np.linspace(0, 1, 11)
    centers = (bins[:-1] + bins[1:]) / 2
    colors = [BLUE, ORANGE, "#00b894"]
    for feat, color in zip(features, colors):
        cut = pd.cut(df[feat], bins=bins, include_lowest=True)
        g = df.groupby(cut, observed=False)["popularity"].agg(["mean", "size"])
        mean = g["mean"].where(g["size"] >= 100)  # bỏ bin quá ít mẫu
        ax.plot(centers, mean.values, color=color, linewidth=2, marker="o", markersize=5,
                markeredgecolor=SURFACE, markeredgewidth=1.5, label=FEATURE_LABELS[feat])
    ax.set_xlim(0, 1)
    ax.set_xlabel("Giá trị đặc trưng (chia khoảng 0.1)")
    ax.set_ylabel("Popularity trung bình")
    ax.set_title("Popularity thay đổi theo mức danceability / energy / valence")
    _subtitle(ax, "chỉ vẽ khoảng có ≥ 100 bài")
    ax.legend(loc="lower center", ncol=3)
    _value_grid(ax, "y")


# --------------------------------------------------------------------------- #
# Dựng các trang dashboard
# --------------------------------------------------------------------------- #
def _header(fig, title: str, subtitle: str) -> None:
    fig.text(0.03, 0.975, title, fontsize=20, fontweight="bold", color=TEXT, va="top")
    fig.text(0.03, 0.942, subtitle, fontsize=10.5, color=TEXT_2, va="top")
    fig.text(0.97, 0.975, "Analysis of Music Trends on Spotify", fontsize=9.5, color=TEXT_2,
             va="top", ha="right")


def build_overview_page(df: pd.DataFrame, scope: str):
    fig = plt.figure(figsize=(18, 11.5))
    _header(fig, "Spotify Dashboard — Tổng quan & Độ phổ biến", scope)
    gs = fig.add_gridspec(3, 6, left=0.04, right=0.97, top=0.9, bottom=0.06,
                          height_ratios=[0.36, 1, 1], hspace=0.5, wspace=0.55)
    for i, (label, value, note) in enumerate(compute_kpis(df)):
        draw_kpi(fig.add_subplot(gs[0, i]), label, value, note)

    plot_popularity_hist(fig.add_subplot(gs[1, 0:2]), df)
    plot_top_genres(fig.add_subplot(gs[1, 2:4]), df)
    plot_top_artists(fig.add_subplot(gs[1, 4:6]), df)
    plot_duration(fig.add_subplot(gs[2, 0:2]), df)
    plot_explicit(fig.add_subplot(gs[2, 2:4]), df)
    plot_popularity_groups(fig.add_subplot(gs[2, 4:6]), df)
    return fig


def build_audio_page(df: pd.DataFrame, scope: str):
    fig = plt.figure(figsize=(18, 11.5))
    _header(fig, "Spotify Dashboard — Đặc trưng âm thanh (Audio Features)", scope)
    gs = fig.add_gridspec(2, 2, left=0.07, right=0.97, top=0.85, bottom=0.06,
                          hspace=0.42, wspace=0.28)
    plot_feature_correlation(fig.add_subplot(gs[0, 0]), df)
    plot_audio_profile(fig.add_subplot(gs[0, 1]), df)
    plot_binned_trend(fig.add_subplot(gs[1, 0]), df)
    plot_genre_heatmap(fig.add_subplot(gs[1, 1]), df)
    return fig


SINGLE_CHARTS = {
    "01_popularity_distribution": plot_popularity_hist,
    "02_top_genres": plot_top_genres,
    "03_top_artists": plot_top_artists,
    "04_popularity_by_duration": plot_duration,
    "05_explicit_vs_non_explicit": plot_explicit,
    "06_popularity_groups": plot_popularity_groups,
    "07_feature_correlation": plot_feature_correlation,
    "08_audio_profile_high_vs_low": plot_audio_profile,
    "09_popularity_by_feature_level": plot_binned_trend,
    "10_genre_audio_heatmap": plot_genre_heatmap,
}


def export_single_charts(df: pd.DataFrame, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, fn in SINGLE_CHARTS.items():
        size = (9, 2.6) if name == "06_popularity_groups" else (9, 5.5)
        fig, ax = plt.subplots(figsize=size)
        fig.set_facecolor(SURFACE)
        fn(ax, df)
        fig.tight_layout()
        fig.savefig(out_dir / f"{name}.png", dpi=150, facecolor=SURFACE)
        plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo dashboard phân tích Spotify")
    parser.add_argument("--data", type=Path, default=DATA_PATH, help="đường dẫn file CSV đã làm sạch")
    parser.add_argument("--out", type=Path, default=OUT_DIR, help="thư mục lưu dashboard")
    parser.add_argument("--genres", nargs="+", help="chỉ phân tích các thể loại này (vd: pop k-pop edm)")
    parser.add_argument("--dpi", type=int, default=150)
    parser.add_argument("--no-screenshots", action="store_true", help="không xuất từng biểu đồ riêng")
    parser.add_argument("--show", action="store_true", help="hiển thị dashboard trên màn hình")
    args = parser.parse_args()

    setup_style()
    df = load_data(args.data, args.genres)
    scope = (f"Lọc thể loại: {', '.join(args.genres)} · {len(df):,} bài hát".replace(",", ".")
             if args.genres else
             f"Toàn bộ dữ liệu: {len(df):,} bài hát · {df['track_genre'].nunique()} thể loại".replace(",", "."))

    args.out.mkdir(parents=True, exist_ok=True)
    pages = {
        "spotify_dashboard_overview.png": build_overview_page(df, scope),
        "spotify_dashboard_audio.png": build_audio_page(df, scope),
    }
    with PdfPages(args.out / "spotify_dashboard.pdf") as pdf:
        for fname, fig in pages.items():
            fig.savefig(args.out / fname, dpi=args.dpi)
            pdf.savefig(fig)
            print(f"Đã lưu {args.out / fname}")
    print(f"Đã lưu {args.out / 'spotify_dashboard.pdf'}")

    if not args.no_screenshots:
        export_single_charts(df, args.out / "screenshots")
        print(f"Đã lưu {len(SINGLE_CHARTS)} biểu đồ vào {args.out / 'screenshots'}")

    if args.show:
        plt.show()
    else:
        plt.close("all")


if __name__ == "__main__":
    main()
