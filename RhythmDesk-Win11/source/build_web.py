"""Build the online site, its /offline/ app, and standalone/PWA downloads from the same editor."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
from build_ui import render

VERSION = '1.70'
HERE = Path(__file__).resolve().parent


def zip_tree(directory, output, prefix=None):
    with ZipFile(output, 'w') as archive:
        for file in sorted(directory.rglob('*')):
            if not file.is_file() or '__pycache__' in file.parts or file.suffix == '.pyc':
                continue
            relative = file.relative_to(directory).as_posix()
            path = (prefix + '/' + relative) if prefix else relative
            entry = ZipInfo(path, (2026, 12, 4, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, file.read_bytes())


def build_web(assets, dist, downloads):
    dist.mkdir(parents=True, exist_ok=True)
    downloads.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        shell = work/'shell'
        shell.mkdir()
        (shell/'index.html').write_bytes(render().encode())
        shutil.copytree(assets/'sounds', shell/'sounds')
        shutil.copyfile(assets/'apple-touch-icon.png', shell/'apple-touch-icon.png')
        zip_tree(shell, work/'shell.zip', 'RhythmDesk-iPhone-Web')
        subprocess.run([sys.executable, HERE/'iphone-offline/build.py', work/'shell.zip', work], check=True)
        for ext, name in (('html','RhythmDesk-iPhone-Offline'), ('zip','RhythmDesk-iPhone-Offline-PWA')):
            shutil.copyfile(work/f'{name}.{ext}', downloads/f'{name}-{VERSION}.{ext}')
        with ZipFile(work/'RhythmDesk-iPhone-Offline-PWA.zip') as archive:
            archive.extractall(work/'unpacked')
        shutil.copytree(work/'unpacked/RhythmDesk-iPhone-Offline-PWA', dist/'offline', dirs_exist_ok=True)
        shutil.copytree(shell, dist, dirs_exist_ok=True)
        (dist/'index.html').write_bytes(render(online=True).encode())
    zip_tree(dist, downloads/f'RhythmDesk-iPhone-Web-{VERSION}.zip', 'RhythmDesk-iPhone-Web')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--dist', type=Path, required=True)
    parser.add_argument('--downloads', type=Path, required=True)
    args=parser.parse_args()
    build_web(args.assets.resolve(), args.dist.resolve(), args.downloads.resolve())
