"""Reusable experiment configuration, scheduling and run protection."""
import hashlib
import json
import math
from pathlib import Path

import torch


# Historical preprocessing constants for configs written before normalization_stats.
_LEGACY_FIXED_STATS = {
    'imagenet': {'mode': 'imagenet', 'mean': [0.485, 0.456, 0.406],
                 'std': [0.229, 0.224, 0.225]},
    'none': {'mode': 'none', 'mean': [0.0, 0.0, 0.0], 'std': [1.0, 1.0, 1.0]},
}
_COMPARISON_METADATA = 'baseline_comparison'


def _positive_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f'{name} must be a positive integer')
    return value


def _json_copy(value):
    return json.loads(json.dumps(value, allow_nan=False))


def _read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_run_id(run_id):
    """Accept a single directory name, not a path."""
    if (not isinstance(run_id, str) or not run_id or run_id != run_id.strip()
            or run_id in {'.', '..'} or any(c in run_id for c in '/\\:\x00')
            or Path(run_id).name != run_id):
        raise ValueError('Run ID must be a nonempty directory name')
    return run_id


def scheduler_config(enabled, t_max, eta_min=0.0):
    """Serializable schedule settings; None means fixed learning rate."""
    if not enabled:
        return None
    _positive_int(t_max, 'T_max')
    if not math.isfinite(eta_min) or eta_min < 0:
        raise ValueError('eta_min must be finite and nonnegative')
    return {'name': 'CosineAnnealingLR', 'T_max': t_max, 'eta_min': eta_min}


def build_scheduler(optimizer, *, enabled, t_max, eta_min=0.0):
    settings = scheduler_config(enabled, t_max, eta_min)
    if settings is None:
        return None
    if any(not math.isfinite(float(g['lr'])) or g['lr'] < eta_min
           for g in optimizer.param_groups):
        raise ValueError('eta_min must not exceed any initial learning rate')
    return torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=settings['T_max'], eta_min=settings['eta_min'])


def _restore_legacy_normalization(config, directory):
    """Fill only known legacy metadata, without changing the historical files."""
    if 'normalization_stats' in config:
        return
    if config.get('imagenet_normalization') is True:
        config['normalization_stats'] = _json_copy(_LEGACY_FIXED_STATS['imagenet'])
    elif config.get('normalization') == '0_to_1':
        config['normalization_stats'] = _json_copy(_LEGACY_FIXED_STATS['none'])
    elif config.get('model') == 'custom_cnn':
        recovered = _read_json(directory / 'normalization.json')
        for recovered_key, config_key in (('manifest_sha256', 'manifest_sha256'),
                                          ('original_git_commit', 'git_commit')):
            if not config.get(config_key) or recovered.get(recovered_key) != config[config_key]:
                raise ValueError('Recovered normalization provenance mismatch')
        if recovered.get('mode') != 'dataset':
            raise ValueError('Expected recovered dataset normalization')
        config['normalization_stats'] = {k: recovered[k] for k in ('mode', 'mean', 'std')}
    else:
        raise ValueError('Missing baseline normalization metadata')


def _load_completed_baseline(directory):
    config_path = directory / 'config.json'
    history_path = directory / 'history.json'
    baseline = _read_json(config_path)
    history = _read_json(history_path)
    if not isinstance(history, list) or not history:
        raise ValueError('Baseline history is empty or invalid')
    if [r['epoch'] for r in history] != list(range(1, len(history) + 1)):
        raise ValueError('Baseline history must contain consecutive epochs starting at 1')
    # Older experiments did not save a target; compare their actual epoch count.
    epochs = _positive_int(baseline.get('epochs', len(history)), 'Baseline epochs')
    if len(history) != epochs:
        raise ValueError(f'Baseline incomplete: {len(history)}/{epochs} epochs')
    baseline['epochs'] = epochs
    baseline.setdefault('scheduler', None)
    _restore_legacy_normalization(baseline, directory)
    return baseline


def _validate_config(config):
    epochs = _positive_int(config['epochs'], 'epochs')
    schedule = config.get('scheduler')
    if schedule is not None and schedule.get('name') == 'CosineAnnealingLR':
        t_max = _positive_int(schedule['T_max'], 'T_max')
        if epochs > t_max:
            raise ValueError('epochs must not exceed CosineAnnealingLR T_max')
        eta_min = schedule['eta_min']
        if not math.isfinite(eta_min) or not 0 <= eta_min <= config['learning_rate']:
            raise ValueError('Invalid cosine eta_min')


def verify_baseline(run_dir, config, *, baseline_run=None, allowed_differences=()):
    """Compare a chosen sibling experiment; return auditable comparison metadata.

    No run names, epoch counts or experimental changes are assumed. With no
    baseline, skip comparison explicitly. All recorded settings must match
    unless a top-level key is listed in allowed_differences. Legacy target
    epochs are inferred from history; this cannot prove old runs completed
    their originally intended target if that target was never recorded.
    """
    config = _json_copy(config)
    _validate_config(config)
    if isinstance(allowed_differences, str):
        raise ValueError('allowed_differences must be a collection of config keys')
    allowed = set(allowed_differences)
    if any(not isinstance(k, str) or not k for k in allowed):
        raise ValueError('allowed_differences must contain config key names')
    if baseline_run is None:
        if allowed:
            raise ValueError('allowed_differences requires a baseline run')
        print('Baseline comparison disabled.')
        return None

    run_dir = Path(run_dir)
    validate_run_id(baseline_run)
    baseline_dir = run_dir.parent / baseline_run
    if baseline_dir.resolve() == run_dir.resolve():
        raise ValueError('A run cannot be its own baseline')
    baseline = _load_completed_baseline(baseline_dir)
    # Comparison metadata describes the experiment, not its training settings.
    keys = (set(baseline) | set(config)) - {_COMPARISON_METADATA}
    if unknown := allowed - keys:
        raise ValueError(f'Unknown allowed differences: {sorted(unknown)}')
    differences = {
        k: {'baseline': baseline.get(k), 'current': config.get(k)}
        for k in sorted(keys)
        if baseline.get(k) != config.get(k)
        or ((k in baseline) != (k in config))
    }
    unexpected = {k: v for k, v in differences.items() if k not in allowed}
    if unexpected:
        raise ValueError(f'Baseline settings differ: {unexpected}')
    print(f'Baseline {baseline_run} verified. Allowed changes: {list(differences)}')
    return {
        'baseline_run': baseline_run,
        'baseline_config_sha256': _sha256(baseline_dir / 'config.json'),
        'baseline_history_sha256': _sha256(baseline_dir / 'history.json'),
        'allowed_differences': sorted(allowed),
        'differences': differences,
    }


def protect_run(run_dir, config, resume):
    """Do not overwrite a run; resume only with exactly matching settings."""
    run_dir = Path(run_dir)
    path = run_dir / 'config.json'
    config = _json_copy(config)
    _validate_config(config)
    if resume:
        if not all((run_dir / name).is_file() for name in ('best.pt', 'last.pt', 'config.json')):
            raise FileNotFoundError('Missing resume files')
        if _read_json(path) != config:
            raise ValueError('Configuration changed; restore original code/settings or use a new run ID.')
    else:
        run_dir.mkdir(parents=True, exist_ok=True)
        if any(run_dir.iterdir()):
            raise FileExistsError('Run directory not empty; choose a new run or resume.')
        # Exclusive creation also prevents two new runs from overwriting config.
        with path.open('x', encoding='utf-8') as file:
            json.dump(config, file, indent=4, allow_nan=False)
    print('Configuration verified:', path)
