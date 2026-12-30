"""Generate PyInstaller's Windows version resource from VERSION."""
from pathlib import Path

version = Path('VERSION').read_text().strip()
parts = tuple(map(int, version.split('.'))) + (0,)
Path('dist/version.txt').write_text(f"""
VSVersionInfo(
  ffi=FixedFileInfo(filevers={parts}, prodvers={parts}, fileType=1),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('ProductName', 'PenGuru Squad'),
    StringStruct('ProductVersion', '{version}'),
    StringStruct('FileVersion', '{version}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])])
""")
