# -*- mode: python ; coding: utf-8 -*-
import os
from pathlib import Path

ROOT = os.path.abspath(SPECPATH)

a = Analysis(
    [os.path.join(ROOT, 'run.py')],
    pathex=[ROOT],
    binaries=[],
    datas=[
        (os.path.join(ROOT, 'configs', 'config.yaml'), 'configs'),
        (os.path.join(ROOT, 'app', 'resources', 'style.qss'), os.path.join('app', 'resources')),
        (os.path.join(ROOT, 'models', 'pointnet_seg_v1.pth'), 'models'),
        (os.path.join(ROOT, 'data', 'tank_params', 'tank_default.json'), os.path.join('data', 'tank_params')),
        (os.path.join(ROOT, 'data', 'tank_params', 'tank_test.json'), os.path.join('data', 'tank_params')),
    ],
    hiddenimports=[
        'PyQt5',
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.QtWidgets',
        'numpy',
        'scipy',
        'scipy.optimize',
        'scipy.spatial',
        'scipy.stats',
        'sklearn',
        'sklearn.cluster',
        'sklearn.linear_model',
        'matplotlib',
        'matplotlib.backends.backend_qt5agg',
        'requests',
        'yaml',
        'urllib3',
        'charset_normalizer',
        'app',
        'app.main_window',
        'app.widgets',
        'app.widgets.file_list_panel',
        'app.widgets.result_panel',
        'app.widgets.viewer3d',
        'app.widgets.tank_params_dialog',
        'app.widgets.batch_processor',
        'src',
        'src.config',
        'src.fetch',
        'src.fetch.s3_fetcher',
        'src.fitting',
        'src.fitting.tank_fitter',
        'src.measurement',
        'src.measurement.tank_meter',
        'src.processing',
        'src.processing.pcd_io',
        'src.visualization',
        'src.visualization.visualizer',
        'src.deeplearning',
        'src.deeplearning.pointnet_segmentor',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter', 'IPython', 'notebook', 'pytest',
        'torch.distributions', 'torch.testing',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PointPenney',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='PointPenney',
)
