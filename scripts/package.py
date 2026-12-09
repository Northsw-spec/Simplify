"""Produce a Bforartists-compatible install ZIP: python scripts/package.py."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
out = root / 'Simplify_Bforartists_3.5.1.zip'
with ZipFile(out, 'w', compression=ZIP_DEFLATED) as archive:
    for path in sorted((root / 'simplify').glob('*.py')):
        archive.write(path, 'simplify/' + path.name)
print(out)
