# Аудит upstream surrogate

## Источник

```text
repository = https://github.com/alexeikrivilev-cyber/AIOSHack
branch     = main
commit     = 9ce494522ea4c1b325d4f5ff0f5abdb40f9d905b
date       = 2026-08-31
```

Проверены `training/wellst.py`, `training/pipeline.py` и
`training/artifact_provider.py`. В current product адаптированы только
inference semantics, необходимые для загруженного state-dict artifact. Старый
bundled product upstream не переносился.

## Текущая стратегия upstream

Активное направление — data-centric: больше независимых scenarios, physical и
static features, shared physical backbone, Model Z specialization, replay и
calibration, active acquisition. Bottleneck — coverage независимых Model Z
control-response данных и физическое представление. Поставленный artifact
содержит два scenario и имеет provisional pretraining label.

## Воспроизводимый training path

Training code остаётся в upstream repository и не смешивается с current
product. Канонические команды:

```powershell
python -m training.dataset_builder package --spec <scenario.json> --raw-csv <raw.csv> --output-dir data/packages
python -m training.dataset_builder manifest --packages-dir data/packages --dataset-version <version> --model-z-hash <sha> --output data/<version>/dataset.json --split-json data/<version>/split.json
python -m training.runner preflight --dataset data/<version>/dataset.json --fidelity provisional_pretrain
python -m training.runner train --dataset data/<version>/dataset.json --config <config> --fidelity provisional_pretrain
python -m training.runner evaluate --artifact runs/<run>/artifact --dataset data/<version>/dataset.json --split development
python -m training.runner system-test --artifact runs/<run>/artifact --scenario <scenario.json>
```

В текущей интеграции metrics artifact сохраняются как сообщены upstream; если
split label отсутствует, train/development claim не формируется.
