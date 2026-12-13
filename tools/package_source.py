"""Create a source-only handover archive without environments or private runtime data."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {'.git', '.venv', '.tooling-venv', '.runtime', '.pytest_cache', '__pycache__',
             'node_modules', 'test-results', 'htmlcov', '.mypy_cache', '.ruff_cache'}
SOURCE_EXTENSIONS = {'.py', '.js', '.mjs', '.cjs', '.html', '.css', '.svg', '.md',
                     '.txt', '.json', '.ps1', '.cmd', '.mq4', '.mq5', '.mqh',
                     '.csv', '.yml', '.yaml', '.toml', '.ini', '.png', '.woff2'}


def source_files(root: Path):
    root = root.resolve()
    for directory, folders, files in os.walk(root, followlinks=False):
        parent = Path(directory)
        folders[:] = sorted(name for name in folders if name.casefold() not in SKIP_DIRS
                            and not (parent / name).is_symlink()
                            and not getattr(parent / name, 'is_junction', lambda: False)()
                            and (parent / name).resolve().is_relative_to(root))
        for name in sorted(files):
            path = parent / name
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                continue
            if name.casefold().startswith('.env') and name.casefold() != '.env.example':
                continue
            if name.startswith('joefx-research-export') or name in {'package-manifest.json'}:
                continue
            if path.suffix.lower() not in SOURCE_EXTENSIONS and name not in {'LICENSE', '.gitignore', '.env.example'}:
                continue
            yield path


def package(output: Path):
    output = output.resolve()
    if output.suffix.lower() != '.zip':
        raise ValueError('Output must have a .zip extension')
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = {'project': 'JoeFX', 'kind': 'source-only',
                'created_utc': datetime.now(timezone.utc).isoformat(), 'files': []}
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in source_files(ROOT):
            relative = path.relative_to(ROOT).as_posix()
            content = path.read_bytes()
            archive.writestr('joefx/' + relative, content)
            manifest['files'].append({'path': relative, 'bytes': len(content),
                                      'sha256': hashlib.sha256(content).hexdigest()})
        archive.writestr('joefx/package-manifest.json', json.dumps(manifest, indent=2) + '\n')
    # Reopen and verify every entry against its manifest before reporting success.
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise RuntimeError('ZIP integrity check failed')
        for item in manifest['files']:
            if hashlib.sha256(archive.read('joefx/' + item['path'])).hexdigest() != item['sha256']:
                raise RuntimeError('Source hash verification failed')
        if any(part in SKIP_DIRS for name in archive.namelist() for part in Path(name).parts):
            raise RuntimeError('A private/runtime directory entered the archive')
    return {'path': str(output), 'source_files': len(manifest['files']),
            'bytes': output.stat().st_size, 'sha256': hashlib.sha256(output.read_bytes()).hexdigest()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    print(json.dumps(package(parser.parse_args().output), indent=2))
