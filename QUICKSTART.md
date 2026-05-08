"""
快速启动指南 - 罐体料面测量系统

使用步骤:
  1. 安装依赖
  2. 下载最新数据
  3. 空罐标定
  4. 执行测量
"""

import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parent)
sys.path.insert(0, ROOT)

# ============================================================
#  Step 0: 检查依赖
# ============================================================
def check_dependencies():
    print("=" * 50)
    print("Step 0: 检查依赖")
    print("=" * 50)
    missing = []
    for pkg in ["numpy", "scipy", "requests", "sklearn"]:
        try:
            __import__(pkg)
            print(f"  [OK] {pkg}")
        except ImportError:
            print(f"  [缺失] {pkg}")
            missing.append(pkg)

    # 可选依赖
    for pkg in ["torch", "open3d", "matplotlib", "plotly"]:
        try:
            __import__(pkg)
            print(f"  [OK] {pkg} (可选)")
        except ImportError:
            print(f"  [未安装] {pkg} (可选, 深度学习/可视化需要)")

    if missing:
        print(f"\n请安装缺失依赖:")
        print(f"  pip install {' '.join(missing)}")
        return False
    return True


# ============================================================
#  Step 1: 从 S3 下载数据
# ============================================================
def step1_download():
    print("\n" + "=" * 50)
    print("Step 1: 从 S3 下载数据")
    print("=" * 50)
    from src.fetch.s3_fetcher import S3Fetcher

    fetcher = S3Fetcher(endpoint="101.200.30.99:9001", bucket="radar-cloud")
    files = fetcher.list_pcd_files()
    print(f"  找到 {len(files)} 个 PCD 文件")

    # 下载最新 3 个
    latest = sorted(files, key=lambda f: f["last_modified"], reverse=True)[:3]
    paths = []
    for f in latest:
        p = fetcher.download(f["key"], "data/raw")
        paths.append(p)
        print(f"  下载: {f['key']} ({f['size']} bytes)")
    return paths


# ============================================================
#  Step 2: 空罐标定
# ============================================================
def step2_calibrate(pcd_path):
    print("\n" + "=" * 50)
    print("Step 2: 空罐标定")
    print("=" * 50)
    from src.processing import read_pcd, Preprocessor
    from src.fitting.tank_fitter import TankFitter

    cloud = read_pcd(pcd_path)
    cleaned = Preprocessor({
        "statistical_neighbors": 20,
        "statistical_std_ratio": 2.0,
    }).run(cloud)

    fitter = TankFitter()
    params = fitter.fit(cleaned.points, cleaned.intensity)
    params.save("data/tank_params/tank_default.json")

    print(f"  形状: {params.shape}")
    print(f"  中心: {params.center_xy}")
    print(f"  罐壁半径: {params.wall_radius:.2f}")
    print(f"  内圈半径: {params.inner_radius:.2f}")
    print(f"  底面 Z: {params.bottom_z:.3f}")
    print(f"  罐体高度: {params.tank_height:.3f}")
    return params


# ============================================================
#  Step 3: 测量
# ============================================================
def step3_measure(pcd_path, tank_params_path="data/tank_params/tank_default.json"):
    print("\n" + "=" * 50)
    print("Step 3: 测量")
    print("=" * 50)
    from src.processing import read_pcd, Preprocessor
    from src.measurement.tank_meter import TankMeter

    cloud = read_pcd(pcd_path)
    cleaned = Preprocessor({
        "statistical_neighbors": 20,
        "statistical_std_ratio": 2.0,
    }).run(cloud)

    # 对比三种方法
    for method in ["height_peak", "ransac", "dbscan"]:
        meter = TankMeter(
            tank_params_path=tank_params_path,
            config={"method": method},
        )
        result = meter.measure(cleaned.points, cleaned.intensity)
        print(f"  [{method:12s}] status={result.status}, "
              f"料高={result.material_height:.2f}, "
              f"体积={result.volume:.2f}, "
              f"填充率={result.fill_ratio:.1f}%")

    return result


# ============================================================
#  主流程
# ============================================================
if __name__ == "__main__":
    print("罐体料面测量系统 - 快速启动\n")

    if not check_dependencies():
        sys.exit(1)

    # Step 1: 下载数据
    paths = step1_download()
    if not paths:
        print("没有数据, 请检查 S3 连接")
        sys.exit(1)

    # Step 2: 用第一个文件标定
    params = step2_calibrate(paths[0])

    # Step 3: 测量所有文件
    print("\n" + "=" * 50)
    print("测量所有下载文件:")
    print("=" * 50)
    for p in paths:
        print(f"\n--- {p} ---")
        step3_measure(p)
