# Part 3 release candidate: external CLI architecture.
from PyInstaller.utils.hooks import collect_data_files

a = Analysis(['app.py'], pathex=[], binaries=[], datas=collect_data_files('qfluentwidgets') + [('gd_icon.ico','.'),('changelog.txt','.'),('components.json','.')], hiddenimports=[], excludes=['PyQt5','PySide6','PySide2','yt_dlp','gallery_dl'], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz,a.scripts,a.binaries,a.datas,[],name='GuidoDownloader',console=False,upx=False,icon='gd_icon.ico',version='version_info.txt')
