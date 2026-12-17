"""Verified local training-data cache; no Colab or PyTorch dependency."""
import csv
import hashlib
import io
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile


MANIFEST_NAME = 'manifest_preprocessed.csv'


def _sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _training_files(manifest_bytes):
    reader = csv.DictReader(io.StringIO(manifest_bytes.decode('utf-8-sig')))
    required = {'filepath', 'final_split', 'processed_sha256'}
    if not required.issubset(reader.fieldnames or []):
        raise ValueError('Manifest is missing required cache columns')
    files = {}
    seen = set()
    splits = set()
    for row in reader:
        raw = row['filepath'] or ''
        path = PurePosixPath(raw)
        split = row['final_split']
        if (not raw or path.is_absolute() or not path.parts or '..' in path.parts
                or '\\' in raw or ':' in raw or '\x00' in raw
                or path.parts[0] != split or len(path.parts) < 2):
            raise ValueError(f'Expected a relative split image path: {raw!r}')
        if split not in {'train', 'val', 'test'}:
            raise ValueError(f'Unexpected split: {split!r}')
        if path in seen:
            raise ValueError(f'Duplicate manifest path: {raw}')
        seen.add(path)
        if split == 'test':
            continue
        digest = (row['processed_sha256'] or '').lower()
        if not re.fullmatch(r'[0-9a-f]{64}', digest):
            raise ValueError(f'Invalid SHA-256 for {raw}')
        splits.add(split)
        files[Path(*path.parts)] = digest
    if splits != {'train', 'val'}:
        raise ValueError('Manifest must contain training and validation images')
    return files


def _atomic_write(destination, write, expected_hash):
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.cache-', dir=destination.parent)
    os.close(fd)
    temp = Path(name)
    try:
        write(temp)
        if _sha256(temp) != expected_hash:
            raise ValueError(f'SHA-256 mismatch: {destination.name}')
        os.replace(temp, destination)
    finally:
        temp.unlink(missing_ok=True)


def prepare_local_dataset(source_dir, cache_root):
    """Return a verified local train/val root, keyed by exact manifest bytes.

    Keep the full manifest unchanged for provenance and split checks. Do not
    copy or read test images. Reuse valid cached files; repair missing or
    corrupted ones. A failed copy never publishes a partial image. The source
    dataset must remain frozen for the duration of an experiment.
    """
    source = Path(source_dir).resolve()
    root = Path(cache_root).resolve()
    if source == root or source in root.parents or root in source.parents:
        raise ValueError('Source and cache must be separate directories')
    manifest_path = source / MANIFEST_NAME
    manifest_bytes = manifest_path.read_bytes()
    manifest_hash = hashlib.sha256(manifest_bytes).hexdigest()
    files = _training_files(manifest_bytes)
    local = root / manifest_hash
    local.mkdir(parents=True, exist_ok=True)
    copied = 0
    print(f'Preparing local dataset ({len(files)} train/val images)...', flush=True)
    for relative, digest in files.items():
        destination = local / relative
        if destination.is_file() and _sha256(destination) == digest:
            continue
        original = source / relative
        _atomic_write(destination, lambda temp: shutil.copyfile(original, temp), digest)
        copied += 1
    if manifest_path.read_bytes() != manifest_bytes:
        raise RuntimeError('Source manifest changed during caching; retry with a frozen dataset')
    local_manifest = local / MANIFEST_NAME
    if not local_manifest.is_file() or local_manifest.read_bytes() != manifest_bytes:
        _atomic_write(local_manifest, lambda temp: temp.write_bytes(manifest_bytes), manifest_hash)
    print(f'Dataset ready: {local} ({copied} copied, {len(files) - copied} reused)', flush=True)
    return local
