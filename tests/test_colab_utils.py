import csv
import hashlib
from pathlib import Path

import pytest

from vision.colab_utils import MANIFEST_NAME, prepare_local_dataset


def _dataset(root):
    rows = []
    for split in ('train', 'val', 'test'):
        relative = f'{split}/sample.jpg'
        payload = split.encode()
        rows.append(dict(filepath=relative, final_split=split,
                         processed_sha256=hashlib.sha256(payload).hexdigest()))
        # Test image deliberately absent: caching must never need it.
        if split != 'test':
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
    _manifest(root, rows)
    return rows


def _manifest(root, rows):
    with (root / MANIFEST_NAME).open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=['filepath', 'final_split', 'processed_sha256'])
        writer.writeheader()
        writer.writerows(rows)


def test_copy_and_reuse(tmp_path, monkeypatch):
    source = tmp_path / 'drive'
    _dataset(source)
    cache = tmp_path / 'cache'
    local = prepare_local_dataset(source, cache)
    assert (local / MANIFEST_NAME).read_bytes() == (source / MANIFEST_NAME).read_bytes()
    assert (local / 'train/sample.jpg').read_bytes() == b'train'
    assert (local / 'val/sample.jpg').read_bytes() == b'val'
    assert not (local / 'test').exists()
    def no_copy(*args, **kwargs):
        pytest.fail('Valid cached image must be reused')
    monkeypatch.setattr('vision.colab_utils.shutil.copyfile', no_copy)
    assert prepare_local_dataset(source, cache) == local


def test_repair_missing_and_corrupt_files(tmp_path):
    source = tmp_path / 'drive'
    _dataset(source)
    cache = tmp_path / 'cache'
    local = prepare_local_dataset(source, cache)
    (local / 'train/sample.jpg').unlink()
    (local / 'val/sample.jpg').write_bytes(b'broken')
    (local / MANIFEST_NAME).write_bytes(b'broken manifest')
    assert prepare_local_dataset(source, cache) == local
    assert (local / 'train/sample.jpg').read_bytes() == b'train'
    assert (local / 'val/sample.jpg').read_bytes() == b'val'
    assert (local / MANIFEST_NAME).read_bytes() == (source / MANIFEST_NAME).read_bytes()


def test_new_manifest_gets_new_cache(tmp_path):
    source = tmp_path / 'drive'
    rows = _dataset(source)
    cache = tmp_path / 'cache'
    old = prepare_local_dataset(source, cache)
    (source / 'train/sample.jpg').write_bytes(b'new data')
    rows[0]['processed_sha256'] = hashlib.sha256(b'new data').hexdigest()
    _manifest(source, rows)
    new = prepare_local_dataset(source, cache)
    assert new != old
    assert (old / 'train/sample.jpg').read_bytes() == b'train'
    assert (new / 'train/sample.jpg').read_bytes() == b'new data'


def test_wrong_source_hash_fails_and_retry_works(tmp_path):
    source = tmp_path / 'drive'
    _dataset(source)
    cache = tmp_path / 'cache'
    (source / 'val/sample.jpg').write_bytes(b'bad')
    with pytest.raises(ValueError, match='SHA-256 mismatch'):
        prepare_local_dataset(source, cache)
    local = next(cache.iterdir())
    assert not (local / 'val/sample.jpg').exists()
    assert not (local / MANIFEST_NAME).exists()
    assert not list(local.rglob('.cache-*'))
    (source / 'val/sample.jpg').write_bytes(b'val')
    assert prepare_local_dataset(source, cache) == local


@pytest.mark.parametrize('invalid', ['/absolute.jpg', 'train/../escape.jpg', 'C:/image.jpg'])
def test_invalid_paths(tmp_path, invalid):
    source = tmp_path / 'drive'
    rows = _dataset(source)
    rows[0]['filepath'] = invalid
    _manifest(source, rows)
    with pytest.raises(ValueError, match='relative split image path'):
        prepare_local_dataset(source, tmp_path / 'cache')


def test_source_and_cache_must_be_separate(tmp_path):
    source = tmp_path / 'drive'
    _dataset(source)
    with pytest.raises(ValueError, match='separate directories'):
        prepare_local_dataset(source, source / 'cache')
