FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AIOS_REPO_ROOT=/app

COPY pyproject.toml README.md AGENTS.md ./
COPY src ./src
COPY configs ./configs
COPY experiments/campaign/configs/baseline_real_initial_state_v1.json ./experiments/campaign/configs/baseline_real_initial_state_v1.json
COPY experiments/campaign/initial_state ./experiments/campaign/initial_state
COPY external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py ./external/organizer/chdd/original/extracted/CHDD_PYTHON/chdd_model.py
COPY external/organizer/chdd/original/extracted/CHDD_PYTHON/excel_io.py ./external/organizer/chdd/original/extracted/CHDD_PYTHON/excel_io.py
COPY external/organizer/model_z/original/archive/Model_Z_final_OPM.zip ./external/organizer/model_z/original/archive/Model_Z_final_OPM.zip
COPY external/organizer/model_z/original/extracted/Model_Z ./external/organizer/model_z/original/extracted/Model_Z

RUN python -m pip install --no-cache-dir ".[surrogate]"

COPY experiments/phase17/golden_physical_incumbent.json ./experiments/phase17/golden_physical_incumbent.json
COPY experiments/phase17/product_reproduction.json ./experiments/phase17/product_reproduction.json
COPY experiments/phase17/artifact_manifest.json ./experiments/phase17/artifact_manifest.json
COPY experiments/physical_optimization_campaign/physical_incumbent.json ./experiments/physical_optimization_campaign/physical_incumbent.json
COPY experiments/physical_optimization_campaign/candidate_materialization.json ./experiments/physical_optimization_campaign/candidate_materialization.json
COPY experiments/physical_optimization_campaign/schedules/R1-W6-RATE195.inc ./experiments/physical_optimization_campaign/schedules/R1-W6-RATE195.inc
COPY experiments/final_submission/wells_schedule.inc ./experiments/final_submission/wells_schedule.inc
COPY artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/manifest.json ./artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/manifest.json
COPY artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/metrics.json ./artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/metrics.json
COPY artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/model_config.json ./artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/model_config.json
COPY artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/model_state_dict.pt ./artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/model_state_dict.pt
COPY artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/normalization.json ./artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/normalization.json
COPY artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/runtime_context.json ./artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/runtime_context.json
COPY artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/runtime_context.npz ./artifacts/team_surrogate/model_z_opm_data_batch_20260902_unique01_04_spatial_physical_seed42/runtime_context.npz

EXPOSE 8000
CMD ["aios-track2", "serve", "--host", "0.0.0.0", "--port", "8000"]
