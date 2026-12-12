"""Local CPU smoke tests; synthetic data only, no Google Drive."""
import json
import math
import torch
from torch import nn
from torch.utils.data import DataLoader
import pytest
from vision.train import fit, source_aware_validation_metrics
from vision.experiment import build_scheduler, verify_baseline, protect_run


def test_field_aware_metric():
    metrics = source_aware_validation_metrics(
        [0, 1, 2, 0, 1, 2], [0, 1, 2, 0, 0, 0],
        ['PlantVillage'] * 3 + ['Pakistan'] * 3)
    assert metrics['source_macro_f1']['PlantVillage'] == 1.0
    assert metrics['source_macro_f1']['Pakistan'] == pytest.approx(1/6)
    assert metrics['field_aware_macro_f1'] == pytest.approx(7/12)


def make_model(name, resume=False):
    if name == 'tiny':
        return nn.Sequential(nn.Flatten(), nn.Linear(3 * 8 * 8, 3))
    if name == 'custom_cnn':
        from vision.models.custom_cnn import build_custom_cnn
        return build_custom_cnn()
    if name == 'mobilenet':
        from vision.models.mobilenet import build_mobilenet
        return build_mobilenet(pretrained=True)
    if name == 'resnet':
        from vision.models.resnet import build_resnet
        return build_resnet(pretrained=True)
    if name == 'yolo':
        from vision.yolo_train import YOLOClassifier
        return YOLOClassifier(pretrained=not resume, freeze_backbone=True)
    raise ValueError(name)


def snapshots(model):
    frozen = {n: p.detach().clone() for n, p in model.named_parameters() if not p.requires_grad}
    trainable = {n: p.detach().clone() for n, p in model.named_parameters() if p.requires_grad}
    bn = {}
    for n, m in model.named_modules():
        if isinstance(m, nn.BatchNorm2d) and all(not p.requires_grad for p in m.parameters()):
            for key, value in m.named_buffers():
                bn[f'{n}.{key}' if n else key] = value.detach().clone()
    return frozen, trainable, bn


@pytest.mark.parametrize('name', ['tiny', 'custom_cnn', 'mobilenet', 'resnet', 'yolo'])
@pytest.mark.parametrize('enabled', [False, True], ids=['fixed', 'cosine'])
def test_pipeline(name, enabled, tmp_path):
    torch.manual_seed(42)
    size = 8 if name == 'tiny' else 224
    def samples():
        return [(torch.rand(3, size, size), i, s)
                for s in ('PlantVillage', 'Pakistan') for i in range(3)]
    train = DataLoader(samples(), batch_size=6)
    val = DataLoader(samples(), batch_size=6)
    path = tmp_path / 'best.pt'
    device = torch.device('cpu')
    criterion = nn.CrossEntropyLoss()
    model = make_model(name).to(device)
    frozen, trainable, bn = snapshots(model)
    assert trainable
    if name in ('mobilenet', 'resnet', 'yolo'):
        assert frozen, 'Expected frozen feature extractor'
    def setup(m):
        opt = torch.optim.Adam((p for p in m.parameters() if p.requires_grad), lr=0.001)
        return opt, build_scheduler(opt, enabled=enabled, t_max=2)
    opt, scheduler = setup(model)
    h1 = fit(model, train, val, criterion, opt, device, path, epochs=1, scheduler=scheduler)
    assert any(not torch.equal(p, trainable[n]) for n, p in model.named_parameters() if n in trainable)
    assert all(torch.equal(p, frozen[n]) for n, p in model.named_parameters() if n in frozen)
    assert all(torch.equal(b, bn[n]) for n, b in model.named_buffers() if n in bn)
    expected = 0.0005 if enabled else 0.001
    checkpoint = torch.load(tmp_path / 'last.pt', map_location='cpu', weights_only=True)
    assert h1[0]['learning_rate'] == pytest.approx(0.001)
    assert checkpoint['optimizer_state_dict']['param_groups'][0]['lr'] == pytest.approx(expected)
    # Reconstruct model/optimizer/scheduler to emulate a fresh runtime.
    model = make_model(name, resume=True).to(device)
    opt, scheduler = setup(model)
    h2 = fit(model, train, val, criterion, opt, device, path, epochs=2, resume=True, scheduler=scheduler)
    assert h2[:1] == h1 and [r['epoch'] for r in h2] == [1, 2]
    assert h2[1]['learning_rate'] == pytest.approx(expected)
    checkpoint = torch.load(tmp_path / 'last.pt', map_location='cpu', weights_only=True)
    assert checkpoint['epoch'] == 2
    assert checkpoint['history'] == h2
    assert checkpoint['best_f1'] == max(r['val_field_aware_macro_f1'] for r in h2)
    assert checkpoint['optimizer_state_dict']['state']
    assert checkpoint['optimizer_state_dict']['param_groups'][0]['lr'] == pytest.approx(0 if enabled else 0.001, abs=1e-12)
    if enabled:
        assert checkpoint['scheduler_state_dict']['last_epoch'] == 2
    else:
        assert checkpoint['scheduler_state_dict'] is None
    assert json.loads((tmp_path / 'history.json').read_text()) == h2
    for row in h2:
        assert set(row['val_source_macro_f1']) == {'PlantVillage', 'Pakistan'}
        assert row['val_field_aware_macro_f1'] == pytest.approx(sum(row['val_source_macro_f1'].values()) / 2)
        assert math.isfinite(row['train_loss']) and math.isfinite(row['val_loss'])
    model.load_state_dict(torch.load(path, map_location='cpu', weights_only=True))
    model.eval()
    with torch.no_grad():
        output = model(next(iter(val))[0])
        assert output.shape == (6, 3) and torch.isfinite(output).all()


def write_baseline(root, name, config, epochs):
    folder = root / name
    folder.mkdir()
    (folder / 'config.json').write_text(json.dumps(config), encoding='utf-8')
    (folder / 'history.json').write_text(json.dumps([
        {'epoch': i} for i in range(1, epochs + 1)
    ]), encoding='utf-8')
    return folder


def test_legacy_baseline_config(tmp_path):
    old = {'model': 'mobilenet', 'git_commit': 'old', 'imagenet_normalization': True,
           'learning_rate': 0.001}
    baseline = write_baseline(tmp_path, 'fixed_reference', old, 7)
    new = dict(old, git_commit='new', epochs=7,
               normalization_stats={'mode': 'imagenet', 'mean': [0.485, 0.456, 0.406],
                                    'std': [0.229, 0.224, 0.225]},
               scheduler={'name': 'CosineAnnealingLR', 'T_max': 7, 'eta_min': 0.0})
    run = tmp_path / 'cosine_experiment'
    options = dict(baseline_run=baseline.name, allowed_differences=('git_commit', 'scheduler'))
    report = verify_baseline(run, new, **options)
    assert set(report['differences']) == {'git_commit', 'scheduler'}
    assert json.loads((baseline / 'config.json').read_text()) == old
    with pytest.raises(ValueError, match='Baseline settings differ'):
        verify_baseline(run, dict(new, seed=7), **options)
    with pytest.raises(ValueError, match='Baseline settings differ'):
        verify_baseline(run, dict(new, epochs=6), **options)
    with pytest.raises(ValueError, match='Unknown allowed differences'):
        verify_baseline(run, new, baseline_run=baseline.name, allowed_differences=('typo',))
    new['baseline_comparison'] = report
    protect_run(run, new, False)
    with pytest.raises(FileExistsError):
        protect_run(run, new, False)
    for file in ('best.pt', 'last.pt'):
        (run / file).touch()
    protect_run(run, new, True)
    with pytest.raises(ValueError, match='Configuration changed'):
        protect_run(run, dict(new, seed=7), True)


def test_compare_scheduled_runs(tmp_path):
    config = {'model': 'yolo26n-cls', 'git_commit': 'old', 'epochs': 3,
              'learning_rate': 0.001, 'normalization_stats': {'mode': 'none',
              'mean': [0, 0, 0], 'std': [1, 1, 1]},
              'scheduler': {'name': 'CosineAnnealingLR', 'T_max': 3, 'eta_min': 0.0}}
    baseline = write_baseline(tmp_path, 'cosine_a', dict(config, baseline_comparison={'old': True}), 3)
    current = dict(config, git_commit='new')
    report = verify_baseline(tmp_path / 'cosine_b', current, baseline_run=baseline.name,
                             allowed_differences=('git_commit',))
    assert set(report['differences']) == {'git_commit'}
    assert len(report['baseline_history_sha256']) == 64
    with pytest.raises(ValueError, match='own baseline'):
        verify_baseline(baseline, current, baseline_run=baseline.name)
    with pytest.raises(ValueError, match='Run ID'):
        verify_baseline(tmp_path / 'cosine_b', current, baseline_run='../other')
    (baseline / 'history.json').write_text(json.dumps([{'epoch': 1}]))
    with pytest.raises(ValueError, match='Baseline incomplete'):
        verify_baseline(tmp_path / 'cosine_b', current, baseline_run=baseline.name)


def test_recovered_custom_normalization(tmp_path):
    old = {'model': 'custom_cnn', 'git_commit': 'old', 'manifest_sha256': 'manifest',
           'imagenet_normalization': False, 'learning_rate': 0.001}
    baseline = write_baseline(tmp_path, 'cnn_original', old, 4)
    stats = {'mode': 'dataset', 'mean': [0.4, 0.5, 0.6], 'std': [0.2, 0.2, 0.2]}
    recovery = dict(stats, manifest_sha256='manifest', original_git_commit='old')
    path = baseline / 'normalization.json'
    path.write_text(json.dumps(recovery))
    new = dict(old, epochs=4, scheduler=None, normalization_stats=stats)
    assert verify_baseline(tmp_path / 'cnn_repeat', new, baseline_run=baseline.name)['differences'] == {}
    path.write_text(json.dumps(dict(recovery, original_git_commit='wrong')))
    with pytest.raises(ValueError, match='provenance mismatch'):
        verify_baseline(tmp_path / 'cnn_repeat', new, baseline_run=baseline.name)


def test_independent_experiment_and_invalid_settings(tmp_path):
    new = {'epochs': 5, 'learning_rate': 0.001, 'scheduler': None}
    assert verify_baseline(tmp_path / 'anything', new) is None
    with pytest.raises(ValueError, match='requires a baseline'):
        verify_baseline(tmp_path / 'anything', new, allowed_differences=('git_commit',))
    with pytest.raises(ValueError, match='must not exceed'):
        verify_baseline(tmp_path / 'anything', dict(new, scheduler={
            'name': 'CosineAnnealingLR', 'T_max': 4, 'eta_min': 0.0}))
    model = make_model('tiny')
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
    with pytest.raises(ValueError):
        build_scheduler(optimizer, enabled=True, t_max=2, eta_min=0.01)
    with pytest.raises(ValueError):
        build_scheduler(optimizer, enabled=True, t_max=0)


def test_resume_legacy_checkpoint(tmp_path):
    torch.manual_seed(42)
    samples = [(torch.rand(3, 8, 8), i, s)
               for s in ('PlantVillage', 'Pakistan') for i in range(3)]
    loader = DataLoader(samples, batch_size=6)
    model = make_model('tiny')
    opt = torch.optim.Adam(model.parameters(), lr=0.001)
    path = tmp_path / 'best.pt'
    args = (loader, loader, nn.CrossEntropyLoss())
    fit(model, *args, opt, 'cpu', path, epochs=1)
    last = tmp_path / 'last.pt'
    state = torch.load(last, weights_only=True)
    state.pop('scheduler_type')
    state.pop('scheduler_state_dict')
    state['history'][0].pop('learning_rate')
    torch.save(state, last)
    model = make_model('tiny')
    opt = torch.optim.Adam(model.parameters(), lr=0.001)
    scheduler = build_scheduler(opt, enabled=True, t_max=2)
    with pytest.raises(ValueError, match='Scheduler configuration mismatch'):
        fit(model, *args, opt, 'cpu', path, epochs=2, resume=True, scheduler=scheduler)
    # A fresh optimizer without scheduling can still read the legacy checkpoint.
    opt = torch.optim.Adam(model.parameters(), lr=0.001)
    h = fit(model, *args, opt, 'cpu', path, epochs=2, resume=True)
    assert len(h) == 2 and h[1]['learning_rate'] == pytest.approx(0.001)
