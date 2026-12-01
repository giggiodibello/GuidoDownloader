# Third-party notices — preliminary inventory

Not a completed license audit. Versions below are reported by the developer, not independently verified. Obtain exact license texts and corresponding source for the actual shipped artifacts before release.

| Component | Reported version | Expected license / upstream |
|---|---|---|
| CPython | 3.15.2 | PSF — https://www.python.org/ |
| PyQt6 | 6.12.1 | GPL-3.0 / commercial — https://www.riverbankcomputing.com/software/pyqt/ |
| PyQt6-Fluent-Widgets | 1.11.3 | GPL-3.0 / commercial — https://github.com/zhiyiYo/PyQt-Fluent-Widgets |
| Qt | 6.12.0 | module-dependent LGPL/GPL/commercial — https://www.qt.io/ |
| python-vlc | 3.0.21203 | LGPL, verify distribution — https://github.com/oaubert/python-vlc |
| Pillow | 13.0.0 | HPND — https://github.com/python-pillow/Pillow |
| Beautiful Soup | 4.15.0 | MIT — https://www.crummy.com/software/BeautifulSoup/ |
| pyperclip | 1.11.0 | BSD — https://github.com/asweigart/pyperclip |
| PyInstaller | 6.22.3 | GPL with bootloader exception — https://pyinstaller.org/ |
| yt-dlp (external CLI) | 2026.10.26 | source Unlicense; bundled executable may be GPL-3.0-or-later — https://github.com/yt-dlp/yt-dlp |
| gallery-dl (external CLI) | 1.32.21 | GPL-2.0-only, keep independent — https://github.com/mikf/gallery-dl |
| FFmpeg/FFprobe | 9.0.2 Essentials | GPL-3.0-or-later per reported build flags; verify bundled libraries — https://www.gyan.dev/ffmpeg/builds/ |
| VLC | 3.0.24 | libVLC LGPL, plugins vary — https://www.videolan.org/ |
| aria2 | 1.37.0 | GPL-2.0-or-later — https://github.com/aria2/aria2 |

Transitive dependencies, Qt plugins, optional libtorrent and binary notices must be audited against the final build. External downloads do not automatically resolve licensing obligations. Do not import GPL-2.0-only gallery-dl into the GPL-3.0-only application; independent CLI integration requires review of the actual coupling.
