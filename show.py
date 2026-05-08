"""
可视化展示 - 点云 + 测量结果
"""

import sys
from pathlib import Path
ROOT = str(Path(__file__).resolve().parent)
sys.path.insert(0, ROOT)

import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import numpy as np
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
from mpl_toolkits.mplot3d import Axes3D

from src.processing import read_pcd, Preprocessor
from src.fitting.tank_fitter import TankFitter
from src.measurement.tank_meter import TankMeter
from src.config import get_preprocessing_config

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

_C_BG = "#1e1e2e"
_C_SURFACE = "#181825"
_C_OVERLAY = "#313244"
_C_BORDER = "#45475a"
_C_TEXT = "#cdd6f4"
_C_SUBTEXT = "#a6adc8"
_C_DIM = "#6c7086"
_C_BLUE = "#89b4fa"
_C_GREEN = "#a6e3a1"
_C_RED = "#f38ba8"
_C_YELLOW = "#f9e2af"
_C_PURPLE = "#cba6f7"
_C_PEACH = "#fab387"
_C_SKY = "#74c7ec"


def _style_2d(ax, title=""):
    ax.set_facecolor(_C_SURFACE)
    for spine in ax.spines.values():
        spine.set_color(_C_BORDER)
    ax.tick_params(colors=_C_DIM, labelsize=7, length=3)
    ax.grid(True, color=_C_OVERLAY, linewidth=0.4, alpha=0.6)
    if title:
        ax.set_title(title, color=_C_TEXT, fontsize=10, fontweight="bold", pad=6)


def show(pcd_path: str):
    # 加载 & 预处理
    cloud = read_pcd(pcd_path)
    cleaned = Preprocessor(get_preprocessing_config()).run(cloud)
    pts = cleaned.points

    # 拟合
    fitter = TankFitter()
    params = fitter.fit(pts, cleaned.intensity)
    tank = params.to_dict()

    # 测量
    meter = TankMeter(tank_params=tank, config={"method": "height_peak"})
    result = meter.measure(pts, cleaned.intensity)

    # 分区
    cx, cy = tank["center_xy"]
    dists = np.sqrt((pts[:, 0] - cx)**2 + (pts[:, 1] - cy)**2)
    inner_r = tank["inner_radius"]
    wall_r = tank["wall_radius"]
    threshold = inner_r + (wall_r - inner_r) * 0.7

    wall_mask = dists > threshold
    inner_pts = pts[~wall_mask]

    # 料面点
    surface_pts = None
    if result.status == "measured":
        inner2, inner2_intensity = meter._remove_wall(pts, cleaned.intensity)
        surface_pts, _, _ = meter._extract_surface(inner2, inner2_intensity)

    # ============== 绘图 ==============
    fig = plt.figure(figsize=(18, 11), facecolor=_C_BG)
    fig.suptitle(f"罐体测量 — {Path(pcd_path).name}",
                 fontsize=15, fontweight="bold", color=_C_TEXT)

    gs = GridSpec(2, 4, figure=fig,
                  height_ratios=[3, 2],
                  width_ratios=[3, 1, 1, 1.3],
                  hspace=0.38, wspace=0.32,
                  left=0.05, right=0.97, top=0.93, bottom=0.05)

    # --- 1. 3D 散点 (放大) ---
    ax1 = fig.add_subplot(gs[0, :2], projection="3d", facecolor=_C_SURFACE)
    ax1.scatter(pts[~wall_mask, 0], pts[~wall_mask, 1], pts[~wall_mask, 2],
                c=_C_SKY, s=3, alpha=0.4, label="内圈回波", depthshade=True)
    ax1.scatter(pts[wall_mask, 0], pts[wall_mask, 1], pts[wall_mask, 2],
                c=_C_RED, s=5, alpha=0.6, label="罐壁反射", depthshade=True)
    if surface_pts is not None:
        ax1.scatter(surface_pts[:, 0], surface_pts[:, 1], surface_pts[:, 2],
                    c=_C_GREEN, s=8, alpha=0.9, label="料面", depthshade=True)
    theta = np.linspace(0, 2 * np.pi, 80)
    bz = tank["bottom_z"]
    ax1.plot(cx + wall_r * np.cos(theta), cy + wall_r * np.sin(theta),
             np.full(80, bz), color=_C_RED, linestyle="--", alpha=0.4, label="底面")
    ax1.set_xlabel("X", color=_C_SUBTEXT, fontsize=9)
    ax1.set_ylabel("Y", color=_C_SUBTEXT, fontsize=9)
    ax1.set_zlabel("Z", color=_C_SUBTEXT, fontsize=9)
    ax1.set_title("3D 点云视图", color=_C_TEXT, fontsize=12, fontweight="bold", pad=8)
    ax1.tick_params(colors=_C_DIM, labelsize=7)
    ax1.legend(fontsize=7, loc="upper left", facecolor=_C_OVERLAY,
               edgecolor=_C_BORDER, labelcolor=_C_TEXT)
    ax1.xaxis.pane.fill = False
    ax1.yaxis.pane.fill = False
    ax1.zaxis.pane.fill = False
    ax1.xaxis.pane.set_edgecolor(_C_BORDER)
    ax1.yaxis.pane.set_edgecolor(_C_BORDER)
    ax1.zaxis.pane.set_edgecolor(_C_BORDER)
    ax1.view_init(elev=25, azim=-60)

    # --- 2. XY 俯视 ---
    ax2 = fig.add_subplot(gs[0, 2])
    _style_2d(ax2, "XY 俯视截面")
    ax2.scatter(pts[:, 0], pts[:, 1], c=_C_DIM, s=1, alpha=0.2)
    if surface_pts is not None:
        ax2.scatter(surface_pts[:, 0], surface_pts[:, 1], c=_C_GREEN, s=3, alpha=0.8)
    circle = mpatches.Circle((cx, cy), wall_r, fill=False, color=_C_RED, linestyle="--", linewidth=1)
    ax2.add_patch(circle)
    circle2 = mpatches.Circle((cx, cy), inner_r, fill=False, color=_C_PEACH, linestyle=":", linewidth=1)
    ax2.add_patch(circle2)
    ax2.set_aspect("equal")

    # --- 3. XZ 侧视 ---
    ax3 = fig.add_subplot(gs[0, 3])
    _style_2d(ax3, "XZ 侧视")
    ax3.scatter(pts[:, 0], pts[:, 2], c=_C_DIM, s=1, alpha=0.2)
    if surface_pts is not None:
        ax3.scatter(surface_pts[:, 0], surface_pts[:, 2], c=_C_GREEN, s=3, alpha=0.8)
    ax3.axhline(tank["bottom_z"], color=_C_RED, linestyle="--", alpha=0.6, linewidth=1)
    if result.status == "measured":
        ax3.axhline(result.surface_z, color=_C_GREEN, linestyle="-", alpha=0.8, linewidth=1)
        ax3.axhspan(tank["bottom_z"], result.surface_z, alpha=0.08, color=_C_GREEN)

    # --- 4. Z 高度直方图 ---
    ax4 = fig.add_subplot(gs[1, 0])
    _style_2d(ax4, "Z 高度分布 (内圈)")
    ax4.hist(inner_pts[:, 2], bins=80, color=_C_BLUE, alpha=0.75,
             edgecolor=_C_OVERLAY, linewidth=0.3)
    ax4.axvline(tank["bottom_z"], color=_C_RED, linestyle="--", linewidth=1.5,
                label=f"底面 {tank['bottom_z']:.2f}")
    if result.status == "measured":
        ax4.axvline(result.surface_z, color=_C_GREEN, linestyle="-", linewidth=1.5,
                    label=f"料面 {result.surface_z:.2f}")
    ax4.legend(fontsize=7, facecolor=_C_OVERLAY, edgecolor=_C_BORDER, labelcolor=_C_TEXT)

    # --- 5. 径向分布 ---
    ax5 = fig.add_subplot(gs[1, 1])
    _style_2d(ax5, "径向分布")
    ax5.hist(dists, bins=80, color=_C_PURPLE, alpha=0.75,
             edgecolor=_C_OVERLAY, linewidth=0.3)
    ax5.axvline(inner_r, color=_C_PEACH, linestyle="--", linewidth=1,
                label=f"内圈 r={inner_r:.1f}")
    ax5.axvline(wall_r, color=_C_RED, linestyle="--", linewidth=1,
                label=f"罐壁 r={wall_r:.1f}")
    ax5.legend(fontsize=7, facecolor=_C_OVERLAY, edgecolor=_C_BORDER, labelcolor=_C_TEXT)

    # --- 6. 强度分布 ---
    ax6 = fig.add_subplot(gs[1, 2])
    _style_2d(ax6, "强度 vs 高度")
    if cleaned.intensity is not None:
        ax6.scatter(cleaned.intensity, pts[:, 2], c=_C_YELLOW, s=1, alpha=0.3)

    # --- 7. 测量结果 ---
    ax7 = fig.add_subplot(gs[1, 3])
    ax7.set_facecolor(_C_BG)
    ax7.axis("off")
    lines = [
        f"状态:     {result.status}",
        f"",
        f"罐体形状: {tank['shape']}",
        f"罐壁半径: {wall_r:.2f}",
        f"内圈半径: {inner_r:.2f}",
        f"罐体高度: {tank['tank_height']:.2f}",
        f"底面 Z:   {tank['bottom_z']:.3f}",
        f"",
        f"料面 Z:   {result.surface_z:.3f}",
        f"料高:     {result.material_height:.3f}",
        f"体积:     {result.volume:.2f}",
        f"填充率:   {result.fill_ratio:.1f}%",
        f"",
        f"总点数:   {cleaned.num_points}",
        f"料面点数: {result.surface_points}",
        f"耗时:     {result.time_ms:.1f} ms",
    ]
    ax7.text(0.05, 0.95, "\n".join(lines), transform=ax7.transAxes,
             fontsize=8, verticalalignment="top", fontfamily="Microsoft YaHei",
             color=_C_TEXT, linespacing=1.35,
             bbox=dict(boxstyle="round,pad=0.6", facecolor=_C_OVERLAY,
                       edgecolor=_C_BORDER, alpha=0.95))
    ax7.set_title("测量结果", color=_C_TEXT, fontsize=10, fontweight="bold", pad=6)

    # 保存
    save_path = f"data/processed/{Path(pcd_path).stem}_dashboard.png"
    Path("data/processed").mkdir(exist_ok=True)
    plt.savefig(save_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    print(f"看板已保存: {save_path}")

    plt.show()


if __name__ == "__main__":
    # 默认显示最新下载的文件
    pcd_path = sys.argv[1] if len(sys.argv) > 1 else None

    if pcd_path is None:
        from src.fetch.s3_fetcher import S3Fetcher
        fetcher = S3Fetcher(endpoint="101.200.30.99:9001", bucket="radar-cloud")
        pcd_path = fetcher.download_latest("data/raw")

    show(pcd_path)
