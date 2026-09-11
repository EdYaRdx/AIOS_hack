from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from aios_track2.domain import (
    ControlSchedule,
    FieldState,
    Provenance,
    Trajectory,
    TrajectoryPoint,
    WellMode,
)
from aios_track2.simulator import (
    ProviderPredictionError,
    ProviderSchemaError,
    ProviderUnsupportedHorizonError,
    SimulatorStatus,
    SurrogateArtifactSchemaError,
    SurrogateArtifactUnavailableError,
    SurrogateRuntimeUnavailableError,
    TRAJECTORY_UNITS,
)

from .contract import REQUIRED_TARGETS


_ARTIFACT_SCHEMA = "aios.track2.wellst-artifact.v1"
_RUNTIME_CONTEXT_SCHEMA = "aios.track2.wellst-runtime-context.v1"
_NORMALIZER_SCHEMA = "aios.track2.target-normalizer.v1"
_RESPONSE_NORMALIZER_SCHEMA = "aios.track2.response-normalizer.v1"
_LOG1P_TARGETS = frozenset(
    {"wlpr", "womr", "wwir", "monthly_liquid", "monthly_oil", "monthly_injection"}
)
_PRODUCER_TARGETS = frozenset({"wlpr", "womr", "monthly_liquid", "monthly_oil"})
_INJECTOR_TARGETS = frozenset({"wwir", "monthly_injection"})
_INITIAL_FEATURES = frozenset({"is_producer", "is_injector", "is_shut", "wlpr", "womr", "wwir", "bhp", "thp"})
_CONTROL_FEATURES = frozenset(
    {
        "target_rate",
        "is_producer",
        "is_injector",
        "is_shut",
        "delta_target_rate",
        "mode_changed",
        "time_since_change_months",
        "baseline_target_rate",
        "baseline_is_producer",
        "baseline_is_injector",
        "baseline_is_shut",
        "baseline_delta_target_rate",
        "baseline_mode_changed",
        "baseline_time_since_change_months",
        "candidate_target_rate",
        "candidate_is_producer",
        "candidate_is_injector",
        "candidate_is_shut",
        "candidate_delta_target_rate",
        "candidate_mode_changed",
        "candidate_time_since_change_months",
        "absolute_rate_delta",
        "relative_rate_delta",
        "is_unchanged",
        "is_increase",
        "is_decrease",
        "is_stop_event",
        "is_reopen_event",
        "is_mode_transition",
        "months_since_intervention",
        "remaining_horizon_months",
        "field_injection_delta",
        "field_production_control_delta",
    }
)
_SCENARIO_FEATURES = frozenset(
    {
        "month_index",
        "sin_month",
        "cos_month",
        "total_producer_target",
        "total_injector_target",
        "active_producers",
        "active_injectors",
        "time_fraction",
        "mean_producer_target",
        "mean_injector_target",
        "active_producer_fraction",
        "active_injector_fraction",
    }
)
_REQUIRED_FILES = (
    "manifest.json",
    "metrics.json",
    "model_config.json",
    "model_state_dict.pt",
    "normalization.json",
    "runtime_context.json",
    "runtime_context.npz",
)
_OPTIONAL_CHECKPOINT_METADATA = frozenset(
    {"baseline_mean", "baseline_scale", "baseline_source_indices", "baseline_configured"}
)


@dataclass(frozen=True, slots=True)
class WellSTConfig:
    num_wells: int
    static_features: int
    initial_features: int
    control_features: int
    scenario_features: int
    target_features: int
    well_embedding_dim: int = 24
    static_hidden_dim: int = 48
    control_hidden_dim: int = 48
    hidden_dim: int = 128
    gru1_layers: int = 1
    gru2_layers: int = 1
    dropout: float = 0.05
    mixer: str = "set"
    prediction_mode: str = "absolute"
    positive_log1p_outputs: bool = False
    positive_log1p_parameterization: str = "clip"
    output_lower_bounds: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "output_lower_bounds", tuple(float(item) for item in self.output_lower_bounds))
        dimensions = (
            self.num_wells,
            self.static_features,
            self.initial_features,
            self.control_features,
            self.target_features,
            self.well_embedding_dim,
            self.static_hidden_dim,
            self.control_hidden_dim,
            self.hidden_dim,
            self.gru1_layers,
            self.gru2_layers,
        )
        if any(value < 1 for value in dimensions):
            raise SurrogateArtifactSchemaError("WellST model dimensions must be positive")
        if self.scenario_features < 0 or not 0 <= self.dropout < 1:
            raise SurrogateArtifactSchemaError("WellST scenario features or dropout are invalid")
        if self.mixer != "set":
            raise SurrogateArtifactSchemaError("only WellST mixer='set' is supported")
        if self.prediction_mode not in {"absolute", "baseline_response"}:
            raise SurrogateArtifactSchemaError(
                "WellST prediction_mode must be absolute or baseline_response"
            )
        if self.positive_log1p_parameterization not in {"clip", "softplus"}:
            raise SurrogateArtifactSchemaError("unsupported WellST positive output parameterization")
        if self.output_lower_bounds and len(self.output_lower_bounds) != self.target_features:
            raise SurrogateArtifactSchemaError("WellST output bounds do not match target count")


@dataclass(frozen=True, slots=True)
class TargetNormalizer:
    target_names: tuple[str, ...]
    modes: tuple[str, ...]
    mean: tuple[float, ...]
    scale: tuple[float, ...]

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "TargetNormalizer":
        schema_version = value.get("schema_version")
        if schema_version not in {_NORMALIZER_SCHEMA, _RESPONSE_NORMALIZER_SCHEMA}:
            raise SurrogateArtifactSchemaError("unsupported target normalizer schema")
        try:
            normalizer = cls(
                tuple(str(item) for item in value["target_names"]),
                tuple(str(item) for item in value["modes"]),
                tuple(float(item) for item in value["mean"]),
                tuple(float(item) for item in value["scale"]),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise SurrogateArtifactSchemaError("invalid target normalizer payload") from exc
        if normalizer.target_names != REQUIRED_TARGETS:
            raise SurrogateArtifactSchemaError("artifact target ordering does not match product contract")
        expected_modes = (
            tuple("standard" for _ in REQUIRED_TARGETS)
            if schema_version == _RESPONSE_NORMALIZER_SCHEMA
            else tuple("log1p" if name in _LOG1P_TARGETS else "standard" for name in REQUIRED_TARGETS)
        )
        if normalizer.modes != expected_modes:
            raise SurrogateArtifactSchemaError("artifact target transforms do not match product contract")
        if not np.isfinite(np.asarray(normalizer.mean)).all() or not np.isfinite(np.asarray(normalizer.scale)).all():
            raise SurrogateArtifactSchemaError("artifact normalizer contains non-finite values")
        if any(value <= 0 for value in normalizer.scale):
            raise SurrogateArtifactSchemaError("artifact normalizer scales must be positive")
        return normalizer

    def decode_numpy(self, values: np.ndarray) -> np.ndarray:
        array = np.asarray(values, dtype=np.float64)
        if array.shape[-1] != len(self.target_names) or not np.isfinite(array).all():
            raise ProviderPredictionError("surrogate output has invalid shape or non-finite values")
        output = array.copy()
        for index, mode in enumerate(self.modes):
            output[..., index] = output[..., index] * self.scale[index] + self.mean[index]
            if mode == "log1p":
                output[..., index] = np.expm1(output[..., index])
        return output


@dataclass(frozen=True, slots=True)
class WellSTArtifactInfo:
    artifact_id: str
    architecture_id: str
    dataset_version: str
    fidelity: str
    feature_schema_version: str
    target_schema_version: str
    checkpoint_sha256: str
    dataset_manifest_hash: str
    split_manifest_hash: str
    training_git_commit: str | None
    source_product_git_commit: str | None
    seed: int | None
    device: str
    static_feature_count: int
    initial_feature_count: int
    control_feature_count: int
    target_count: int
    prediction_mode: str
    metrics: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "architecture_id": self.architecture_id,
            "dataset_version": self.dataset_version,
            "fidelity": self.fidelity,
            "feature_schema_version": self.feature_schema_version,
            "target_schema_version": self.target_schema_version,
            "checkpoint_sha256": self.checkpoint_sha256,
            "dataset_manifest_hash": self.dataset_manifest_hash,
            "split_manifest_hash": self.split_manifest_hash,
            "training_git_commit": self.training_git_commit,
            "source_product_git_commit": self.source_product_git_commit,
            "seed": self.seed,
            "device": self.device,
            "static_feature_count": self.static_feature_count,
            "initial_feature_count": self.initial_feature_count,
            "control_feature_count": self.control_feature_count,
            "target_count": self.target_count,
            "prediction_mode": self.prediction_mode,
            "scenario_count": self.metrics.get("scenario_count"),
            "metrics_available": bool(self.metrics),
        }


class WellSTBackend:
    """Private WellST runtime loaded from a state-dict artifact.

    This backend owns framework-specific model code. The public provider only
    exposes product domain objects and ``Trajectory`` metadata.
    """

    def __init__(self, artifact_dir: str | Path, *, device: str = "auto") -> None:
        self.artifact_dir = Path(artifact_dir).resolve()
        (
            self.manifest,
            self.metrics,
            self.config,
            self.normalizer,
            self.context,
            self.baseline_normalizer,
        ) = self._load_artifact()
        self._torch = _import_torch()
        self._model_class = _build_model_class(self._torch)
        well_ids = self.context.get("well_ids")
        if not isinstance(well_ids, list):
            raise SurrogateArtifactSchemaError("runtime context well_ids must be a list")
        self.well_ids = tuple(str(item) for item in well_ids)
        feature_names = self.context.get("feature_names")
        if not isinstance(feature_names, Mapping):
            raise SurrogateArtifactSchemaError("runtime context feature_names must be an object")
        self.feature_names = {
            str(key): tuple(str(item) for item in value)
            for key, value in feature_names.items()
            if isinstance(value, (list, tuple))
        }
        self._validate_context()
        arrays_path = self.artifact_dir / "runtime_context.npz"
        with np.load(arrays_path, allow_pickle=False) as arrays:
            self.static_well_features = np.asarray(arrays["static_well_features"], dtype=np.float32)
            self.baseline_controls = (
                np.asarray(arrays["baseline_controls"], dtype=np.float32)
                if self.config.prediction_mode == "baseline_response"
                else None
            )
            self.baseline_reference = (
                np.asarray(arrays["baseline_reference"], dtype=np.float32)
                if self.config.prediction_mode == "baseline_response"
                else None
            )
        if self.static_well_features.shape != (len(self.well_ids), self.config.static_features):
            raise SurrogateArtifactSchemaError("runtime static features do not match WellST config")
        if not np.isfinite(self.static_well_features).all():
            raise SurrogateArtifactSchemaError("runtime static features contain non-finite values")
        if self.config.prediction_mode == "baseline_response":
            if self.baseline_controls is None or self.baseline_reference is None:
                raise SurrogateArtifactSchemaError(
                    "baseline_response artifact must provide baseline controls and reference"
                )
            expected_controls = (len(self.context.get("baseline_dates", ())), len(self.well_ids), 7)
            expected_reference = (len(self.context.get("baseline_dates", ())), len(self.well_ids), len(REQUIRED_TARGETS))
            if self.baseline_controls.shape != expected_controls:
                raise SurrogateArtifactSchemaError("baseline controls do not match runtime context")
            if self.baseline_reference.shape != expected_reference:
                raise SurrogateArtifactSchemaError("baseline reference does not match runtime context")
            if not np.isfinite(self.baseline_controls).all() or not np.isfinite(self.baseline_reference).all():
                raise SurrogateArtifactSchemaError("baseline response context contains non-finite values")
        self.device = _resolve_device(self._torch, device)
        try:
            model = self._model_class(self.config)
            state_dict = _torch_load(self._torch, self.artifact_dir / "model_state_dict.pt")
            if not isinstance(state_dict, dict):
                raise SurrogateArtifactSchemaError("checkpoint is not a state dictionary")
            state_dict = self._strip_unsupported_checkpoint_metadata(state_dict, set(model.state_dict()))
            model.load_state_dict(state_dict)
            self.model = model.to(self.device).eval()
        except SurrogateArtifactSchemaError:
            raise
        except Exception as exc:
            raise SurrogateArtifactSchemaError("WellST checkpoint is incompatible with model config") from exc
        metadata = self.manifest.get("metadata", {})
        if not isinstance(metadata, Mapping):
            raise SurrogateArtifactSchemaError("manifest metadata must be an object")
        self.info = WellSTArtifactInfo(
            artifact_id=str(self.manifest["artifact_id"]),
            architecture_id=str(self.manifest["architecture_id"]),
            dataset_version=str(metadata["dataset_version"]),
            fidelity=str(metadata["fidelity"]),
            feature_schema_version=str(self.manifest["feature_schema_version"]),
            target_schema_version=str(self.manifest["target_schema_version"]),
            checkpoint_sha256=str(self.manifest["checkpoint_sha256"]),
            dataset_manifest_hash=str(self.manifest["dataset_manifest_hash"]),
            split_manifest_hash=str(self.manifest["split_manifest_hash"]),
            training_git_commit=str(metadata.get("training_git_commit")) if metadata.get("training_git_commit") else None,
            source_product_git_commit=str(metadata.get("product_git_commit")) if metadata.get("product_git_commit") else None,
            seed=int(self.manifest["seed"]) if self.manifest.get("seed") is not None else None,
            device=str(self.device),
            static_feature_count=self.config.static_features,
            initial_feature_count=self.config.initial_features,
            control_feature_count=self.config.control_features,
            target_count=self.config.target_features,
            prediction_mode=self.config.prediction_mode,
            metrics=self.metrics,
        )

    def status(self) -> SimulatorStatus:
        return SimulatorStatus(
            available=True,
            authoritative=False,
            provenance=Provenance.PREDICTED,
            detail=(
                f"Loaded provisional {self.info.architecture_id} artifact "
                f"{self.info.artifact_id} on {self.info.device}."
            ),
        )

    def predict(self, state: FieldState, schedule: ControlSchedule, *, provider_name: str) -> Trajectory:
        static, initial, controls, scenario, valid, modes, baseline_inputs, baseline_targets = self._prepare_inputs(
            state, schedule
        )
        try:
            precision = str(self.manifest.get("training", {}).get("precision", "fp32"))
            autocast = (
                self._torch.autocast(device_type="cuda", dtype=self._torch.bfloat16)
                if self.device.type == "cuda" and precision == "bf16" and self._torch.cuda.is_bf16_supported()
                else nullcontext()
            )
            with self._torch.inference_mode(), autocast:
                normalized = self.model(static, initial, controls, scenario, valid, baseline_inputs)
            decoded = self.normalizer.decode_numpy(normalized.detach().float().cpu().numpy()[0])
            if baseline_targets is not None:
                decoded = decoded + baseline_targets
        except Exception as exc:
            if isinstance(exc, ProviderPredictionError):
                raise
            raise ProviderPredictionError("WellST artifact inference failed") from exc
        if not np.isfinite(decoded).all():
            raise ProviderPredictionError("WellST artifact produced non-finite trajectory values")
        return self._trajectory_from_decoded(decoded, schedule, modes, provider_name)

    def _load_artifact(
        self,
    ) -> tuple[
        dict[str, Any],
        dict[str, Any],
        WellSTConfig,
        TargetNormalizer,
        dict[str, Any],
        TargetNormalizer | None,
    ]:
        missing = [name for name in _REQUIRED_FILES if not (self.artifact_dir / name).is_file()]
        if missing:
            raise SurrogateArtifactUnavailableError(
                f"surrogate artifact is missing required files: {', '.join(missing)}"
            )
        try:
            manifest = _read_json(self.artifact_dir / "manifest.json")
            metrics = _read_json(self.artifact_dir / "metrics.json")
            config_payload = _read_json(self.artifact_dir / "model_config.json")
            normalization_payload = _read_json(self.artifact_dir / "normalization.json")
            context = _read_json(self.artifact_dir / "runtime_context.json")
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise SurrogateArtifactSchemaError("surrogate artifact contains invalid JSON") from exc
        if manifest.get("schema_version") != _ARTIFACT_SCHEMA:
            raise SurrogateArtifactSchemaError("unsupported WellST artifact schema")
        required_manifest = (
            "artifact_id",
            "architecture_id",
            "feature_schema_version",
            "target_schema_version",
            "checkpoint_sha256",
            "model_config_hash",
            "normalization_hash",
            "dataset_manifest_hash",
            "split_manifest_hash",
            "seed",
        )
        if any(not manifest.get(key) and key != "seed" for key in required_manifest):
            raise SurrogateArtifactSchemaError("artifact manifest is missing required identity fields")
        if _sha256_file(self.artifact_dir / "model_state_dict.pt") != manifest.get("checkpoint_sha256"):
            raise SurrogateArtifactSchemaError("artifact checkpoint sha256 mismatch")
        if _sha256_bytes(_canonical_json(config_payload)) != manifest.get("model_config_hash"):
            raise SurrogateArtifactSchemaError("artifact model config sha256 mismatch")
        if _sha256_bytes(_canonical_json(normalization_payload)) != manifest.get("normalization_hash"):
            raise SurrogateArtifactSchemaError("artifact normalization sha256 mismatch")
        runtime_hashes = manifest.get("runtime_context")
        if not isinstance(runtime_hashes, Mapping):
            raise SurrogateArtifactSchemaError("artifact runtime context hashes are missing")
        if _sha256_file(self.artifact_dir / "runtime_context.json") != runtime_hashes.get("json_sha256"):
            raise SurrogateArtifactSchemaError("artifact runtime context JSON hash mismatch")
        if _sha256_file(self.artifact_dir / "runtime_context.npz") != runtime_hashes.get("arrays_sha256"):
            raise SurrogateArtifactSchemaError("artifact runtime context arrays hash mismatch")
        if manifest.get("architecture_id") not in {"WellST-v1", "WellST-v1-baseline-response"} or manifest.get("target_schema_version") != "aios.track2.trajectory-targets.v1":
            raise SurrogateArtifactSchemaError("artifact architecture or target schema is unsupported")
        metadata = manifest.get("metadata")
        if not isinstance(metadata, Mapping) or not metadata.get("dataset_version") or not metadata.get("fidelity"):
            raise SurrogateArtifactSchemaError("artifact provenance metadata is incomplete")
        if context.get("schema_version") != _RUNTIME_CONTEXT_SCHEMA:
            raise SurrogateArtifactSchemaError("unsupported WellST runtime context schema")
        if context.get("feature_schema_version") != manifest.get("feature_schema_version"):
            raise SurrogateArtifactSchemaError("runtime context feature schema does not match artifact manifest")
        if context.get("dataset_version") != metadata.get("dataset_version"):
            raise SurrogateArtifactSchemaError("runtime context dataset version does not match artifact manifest")
        try:
            config = WellSTConfig(**config_payload)
            baseline_normalizer = None
            if config.prediction_mode == "baseline_response":
                if normalization_payload.get("schema_version") != "aios.track2.dual-normalizer.v1":
                    raise SurrogateArtifactSchemaError("baseline_response artifact requires a dual normalizer")
                baseline_payload = normalization_payload.get("baseline")
                response_payload = normalization_payload.get("response")
                if not isinstance(baseline_payload, Mapping) or not isinstance(response_payload, Mapping):
                    raise SurrogateArtifactSchemaError("baseline_response normalizers are incomplete")
                baseline_normalizer = TargetNormalizer.from_dict(baseline_payload)
                normalizer = TargetNormalizer.from_dict(response_payload)
            else:
                normalizer = TargetNormalizer.from_dict(normalization_payload)
        except (TypeError, ValueError) as exc:
            raise SurrogateArtifactSchemaError("artifact model config or normalizer is invalid") from exc
        if config.target_features != len(REQUIRED_TARGETS) or normalizer.target_names != REQUIRED_TARGETS:
            raise SurrogateArtifactSchemaError("artifact target dimensions do not match product contract")
        return dict(manifest), dict(metrics), config, normalizer, dict(context), baseline_normalizer

    @staticmethod
    def _strip_unsupported_checkpoint_metadata(
        state_dict: dict[str, Any], model_keys: set[str]
    ) -> dict[str, Any]:
        extra = set(state_dict) - model_keys
        unknown = extra - _OPTIONAL_CHECKPOINT_METADATA
        if unknown:
            raise SurrogateArtifactSchemaError(
                f"checkpoint contains unsupported state entries: {sorted(unknown)!r}"
            )
        if not extra:
            return state_dict
        if "baseline_configured" not in state_dict:
            raise SurrogateArtifactSchemaError("checkpoint baseline metadata is incomplete")
        configured = bool(state_dict["baseline_configured"].item())
        if configured:
            raise SurrogateArtifactSchemaError(
                "checkpoint baseline calibration is unsupported by the product backend"
            )
        for key, expected_shape in (
            ("baseline_mean", (len(REQUIRED_TARGETS),)),
            ("baseline_scale", (len(REQUIRED_TARGETS),)),
            ("baseline_source_indices", (len(REQUIRED_TARGETS),)),
        ):
            value = state_dict.get(key)
            if value is None or tuple(value.shape) != expected_shape:
                raise SurrogateArtifactSchemaError(f"checkpoint {key} shape is invalid")
        return {key: value for key, value in state_dict.items() if key not in _OPTIONAL_CHECKPOINT_METADATA}

    def _validate_context(self) -> None:
        if len(self.well_ids) != self.config.num_wells or len(set(self.well_ids)) != len(self.well_ids):
            raise SurrogateArtifactSchemaError("artifact well inventory is invalid")
        if set(self.feature_names) != {"static_well", "initial_state", "controls", "scenario"}:
            raise SurrogateArtifactSchemaError("artifact feature groups do not match runtime contract")
        static_features = self.feature_names["static_well"]
        if (
            len(static_features) != self.config.static_features
            or len(set(static_features)) != len(static_features)
            or any(not name.strip() for name in static_features)
        ):
            raise SurrogateArtifactSchemaError("artifact static feature ordering is invalid")
        unknown_initial = set(self.feature_names["initial_state"]) - _INITIAL_FEATURES
        unknown_controls = set(self.feature_names["controls"]) - _CONTROL_FEATURES
        unknown_scenario = set(self.feature_names["scenario"]) - _SCENARIO_FEATURES
        if unknown_initial or unknown_controls or unknown_scenario:
            raise SurrogateArtifactSchemaError("artifact uses unavailable runtime features")
        if len(self.feature_names["initial_state"]) != self.config.initial_features or len(self.feature_names["controls"]) != self.config.control_features or len(self.feature_names["scenario"]) != self.config.scenario_features:
            raise SurrogateArtifactSchemaError("artifact feature schema does not match model dimensions")
        if self.context.get("target_names") != list(REQUIRED_TARGETS):
            raise SurrogateArtifactSchemaError("runtime context target ordering is invalid")
        if not isinstance(self.context.get("units"), Mapping):
            raise SurrogateArtifactSchemaError("runtime context units are missing")

    def _prepare_inputs(self, state: FieldState, schedule: ControlSchedule):
        if not schedule.steps:
            raise ProviderSchemaError("surrogate schedule must contain at least one step")
        expected = set(self.well_ids)
        state_map = {well.well_id: well for well in state.wells}
        if set(state_map) != expected:
            raise ProviderSchemaError(
                "initial FieldState well inventory does not match surrogate artifact"
            )
        baseline_indices = self._baseline_indices(schedule)
        controls, modes = self._control_tensor(schedule, baseline_indices)
        initial = np.asarray(
            [[_initial_feature(state_map[well_id], name) for name in self.feature_names["initial_state"]] for well_id in self.well_ids],
            dtype=np.float32,
        )
        scenario = self._scenario_tensor(schedule, modes)
        static_tensor = self._torch.from_numpy(self.static_well_features).unsqueeze(0).to(self.device)
        initial_tensor = self._torch.from_numpy(initial).unsqueeze(0).to(self.device)
        control_tensor = self._torch.from_numpy(controls).unsqueeze(0).to(self.device)
        scenario_tensor = None if scenario is None else self._torch.from_numpy(scenario).unsqueeze(0).to(self.device)
        valid = self._torch.ones((1, len(schedule.steps), len(self.well_ids)), dtype=self._torch.bool, device=self.device)
        baseline_inputs = None
        baseline_targets = None
        if self.config.prediction_mode == "baseline_response":
            assert self.baseline_reference is not None and self.baseline_normalizer is not None
            baseline_inputs = self._torch.from_numpy(self.baseline_reference[baseline_indices]).unsqueeze(0).to(self.device)
            baseline_targets = self.baseline_normalizer.decode_numpy(self.baseline_reference[baseline_indices])
        return static_tensor, initial_tensor, control_tensor, scenario_tensor, valid, modes, baseline_inputs, baseline_targets

    def _baseline_indices(self, schedule: ControlSchedule) -> list[int]:
        if self.config.prediction_mode != "baseline_response":
            return []
        dates = tuple(str(item) for item in self.context.get("baseline_dates", ()))
        positions = {item: index for index, item in enumerate(dates)}
        try:
            return [positions[step.date.isoformat()] for step in schedule.steps]
        except KeyError as exc:
            raise ProviderUnsupportedHorizonError(
                "schedule dates are outside the baseline_response artifact horizon"
            ) from exc

    def _control_tensor(
        self, schedule: ControlSchedule, baseline_indices: list[int]
    ) -> tuple[np.ndarray, list[list[WellMode]]]:
        expected = set(self.well_ids)
        result = np.zeros((len(schedule.steps), len(self.well_ids), len(self.feature_names["controls"])), dtype=np.float32)
        modes: list[list[WellMode]] = []
        previous_rate = {well_id: 0.0 for well_id in self.well_ids}
        previous_mode: dict[str, WellMode | None] = {well_id: None for well_id in self.well_ids}
        since_change = {well_id: 0 for well_id in self.well_ids}
        first_intervention: dict[str, int | None] = {well_id: None for well_id in self.well_ids}
        baseline_feature_names = (
            "target_rate",
            "is_producer",
            "is_injector",
            "is_shut",
            "delta_target_rate",
            "mode_changed",
            "time_since_change_months",
        )
        for t, step in enumerate(schedule.steps):
            by_id = {control.well_id: control for control in step.controls}
            if set(by_id) != expected:
                raise ProviderSchemaError("schedule well inventory does not match surrogate artifact")
            row_modes: list[WellMode] = []
            baseline_row = (
                self.baseline_controls[baseline_indices[t]]
                if self.config.prediction_mode == "baseline_response" and self.baseline_controls is not None
                else None
            )
            baseline_by_well = {
                well_id: dict(zip(baseline_feature_names, baseline_row[well_index], strict=True))
                for well_index, well_id in enumerate(self.well_ids)
            } if baseline_row is not None else {}
            field_injection_delta = 0.0
            field_production_delta = 0.0
            if baseline_by_well:
                for well_id, control in by_id.items():
                    base = baseline_by_well[well_id]
                    field_injection_delta += (
                        control.target_rate if control.mode is WellMode.INJECTOR else 0.0
                    ) - (float(base["target_rate"]) if float(base["is_injector"]) else 0.0)
                    field_production_delta += (
                        control.target_rate if control.mode is WellMode.PRODUCER else 0.0
                    ) - (float(base["target_rate"]) if float(base["is_producer"]) else 0.0)
            for well_index, well_id in enumerate(self.well_ids):
                control = by_id[well_id]
                baseline = baseline_by_well.get(well_id)
                if t == 0 and baseline is not None:
                    previous_rate[well_id] = float(baseline["target_rate"]) - float(baseline["delta_target_rate"])
                    previous_mode[well_id] = control.mode
                    since_change[well_id] = int(float(baseline["time_since_change_months"]))
                changed = previous_mode[well_id] is not None and control.mode is not previous_mode[well_id]
                rate_changed = control.target_rate != previous_rate[well_id]
                if t == 0 and baseline is not None:
                    changed = bool(float(baseline["mode_changed"])) or control.mode is not _mode_from_flags(baseline)
                if changed or rate_changed:
                    since_change[well_id] = 0
                elif t > 0:
                    since_change[well_id] += 1
                if baseline is not None and (
                    control.mode is not _mode_from_flags(baseline)
                    or control.target_rate != float(baseline["target_rate"])
                ) and first_intervention[well_id] is None:
                    first_intervention[well_id] = t
                intervention_months = (
                    0 if first_intervention[well_id] is None else t - first_intervention[well_id]
                )
                candidate_values = {
                    "target_rate": float(control.target_rate),
                    "is_producer": float(control.mode is WellMode.PRODUCER),
                    "is_injector": float(control.mode is WellMode.INJECTOR),
                    "is_shut": float(control.mode is WellMode.SHUT),
                    "delta_target_rate": float(control.target_rate - previous_rate[well_id]),
                    "mode_changed": float(changed),
                    "time_since_change_months": float(since_change[well_id]),
                    "absolute_rate_delta": float(control.target_rate - float(baseline["target_rate"])) if baseline is not None else 0.0,
                }
                base_rate = float(baseline["target_rate"]) if baseline is not None else 0.0
                candidate_values["relative_rate_delta"] = candidate_values["absolute_rate_delta"] / max(abs(base_rate), 1.0)
                candidate_values.update(
                    {
                        "is_unchanged": float(baseline is not None and candidate_values["absolute_rate_delta"] == 0 and control.mode is _mode_from_flags(baseline)),
                        "is_increase": float(candidate_values["absolute_rate_delta"] > 0),
                        "is_decrease": float(candidate_values["absolute_rate_delta"] < 0),
                        "is_stop_event": float(baseline is not None and _mode_from_flags(baseline) is not WellMode.SHUT and control.mode is WellMode.SHUT),
                        "is_reopen_event": float(baseline is not None and _mode_from_flags(baseline) is WellMode.SHUT and control.mode is not WellMode.SHUT),
                        "is_mode_transition": float(baseline is not None and control.mode is not _mode_from_flags(baseline)),
                        "months_since_intervention": float(intervention_months),
                        "remaining_horizon_months": float(len(schedule.steps) - t - 1),
                        "field_injection_delta": field_injection_delta,
                        "field_production_control_delta": field_production_delta,
                    }
                )
                for feature_index, name in enumerate(self.feature_names["controls"]):
                    if name.startswith("baseline_") and baseline is not None:
                        result[t, well_index, feature_index] = float(baseline[name.removeprefix("baseline_")])
                    elif name.startswith("candidate_"):
                        result[t, well_index, feature_index] = candidate_values[name.removeprefix("candidate_")]
                    elif name in candidate_values:
                        result[t, well_index, feature_index] = candidate_values[name]
                    else:
                        result[t, well_index, feature_index] = _control_feature(
                            control.mode, control.target_rate, previous_rate[well_id], changed, since_change[well_id], name
                        )
                previous_rate[well_id] = control.target_rate
                previous_mode[well_id] = control.mode
                row_modes.append(control.mode)
            modes.append(row_modes)
        return result, modes

    def _scenario_tensor(self, schedule: ControlSchedule, modes: list[list[WellMode]]) -> np.ndarray | None:
        names = self.feature_names["scenario"]
        if not names:
            return None
        result = np.zeros((len(schedule.steps), len(names)), dtype=np.float32)
        for time_index, step in enumerate(schedule.steps):
            by_id = {control.well_id: control for control in step.controls}
            for feature_index, name in enumerate(names):
                result[time_index, feature_index] = _scenario_feature(
                    step.date.month, time_index, len(schedule.steps), by_id, modes[time_index], name
                )
        return result

    def _trajectory_from_decoded(
        self, decoded: np.ndarray, schedule: ControlSchedule, modes: list[list[WellMode]], provider_name: str
    ) -> Trajectory:
        if decoded.shape != (len(schedule.steps), len(self.well_ids), len(REQUIRED_TARGETS)):
            raise ProviderPredictionError("surrogate output shape does not match schedule")
        negative_count = int(np.count_nonzero(decoded < 0.0))
        projected = np.maximum(decoded, 0.0)
        positions = {name: index for index, name in enumerate(REQUIRED_TARGETS)}
        points: list[TrajectoryPoint] = []
        for time_index, step in enumerate(schedule.steps):
            for well_index, well_id in enumerate(self.well_ids):
                mode = modes[time_index][well_index]
                values = projected[time_index, well_index]
                producer_values = {name: float(values[positions[name]]) for name in _PRODUCER_TARGETS}
                injector_values = {name: float(values[positions[name]]) for name in _INJECTOR_TARGETS}
                if mode is WellMode.PRODUCER:
                    wwir = monthly_injection = 0.0
                    wlpr, womr = producer_values["wlpr"], producer_values["womr"]
                    monthly_liquid, monthly_oil = producer_values["monthly_liquid"], producer_values["monthly_oil"]
                    weff = 1.0
                elif mode is WellMode.INJECTOR:
                    wlpr = womr = monthly_liquid = monthly_oil = 0.0
                    wwir, monthly_injection = injector_values["wwir"], injector_values["monthly_injection"]
                    weff = 1.0
                else:
                    wlpr = womr = wwir = monthly_liquid = monthly_oil = monthly_injection = 0.0
                    weff = 0.0
                points.append(
                    TrajectoryPoint(
                        step.date,
                        well_id,
                        mode,
                        wlpr=wlpr,
                        womr=womr,
                        wwir=wwir,
                        bhp=float(values[positions["bhp"]]),
                        thp=float(values[positions["thp"]]),
                        monthly_liquid=monthly_liquid,
                        monthly_oil=monthly_oil,
                        monthly_injection=monthly_injection,
                        weff=weff,
                    )
                )
        return Trajectory(
            tuple(sorted(points, key=lambda item: (item.date, item.well_id))),
            provider=provider_name,
            provenance=Provenance.PREDICTED,
            metadata={
                "provider_version": "team-surrogate-wellst-v1",
                "model_version": self.info.artifact_id,
                "dataset_version": self.info.dataset_version,
                "feature_schema_version": self.info.feature_schema_version,
                "target_schema_version": self.info.target_schema_version,
                "artifact_id": self.info.artifact_id,
                "architecture_id": self.info.architecture_id,
                "prediction_mode": self.info.prediction_mode,
                "checkpoint_sha256": self.info.checkpoint_sha256,
                "dataset_manifest_hash": self.info.dataset_manifest_hash,
                "split_manifest_hash": self.info.split_manifest_hash,
                "training_git_commit": self.info.training_git_commit,
                "source_product_git_commit": self.info.source_product_git_commit,
                "seed": self.info.seed,
                "fidelity": self.info.fidelity,
                "device": self.info.device,
                "units": dict(TRAJECTORY_UNITS),
                "source_units": dict(self.context["units"]),
                "available_fields": list(REQUIRED_TARGETS),
                "uncertainty_available": False,
                "baseline_reference_available": self.config.prediction_mode == "baseline_response",
                "ood_status": "not_available_in_single_artifact",
                "warning": "Predicted provisional WellST trajectory; not organizer high-fidelity verified.",
                "negative_output_count_before_projection": negative_count,
                "monthly_totals_policy": "explicit_artifact_targets_not_rederived",
            },
        )


def _import_torch():
    try:
        import torch
    except ImportError as exc:
        raise SurrogateRuntimeUnavailableError(
            "team surrogate requires the optional torch runtime"
        ) from exc
    return torch


def _resolve_device(torch, requested: str):
    value = requested.strip().lower()
    if value not in {"auto", "cpu", "cuda"}:
        raise SurrogateArtifactSchemaError("surrogate device must be auto, cpu, or cuda")
    if value == "cuda" and not torch.cuda.is_available():
        raise SurrogateRuntimeUnavailableError("requested CUDA device is unavailable")
    return torch.device("cuda" if value == "cuda" or (value == "auto" and torch.cuda.is_available()) else "cpu")


def _build_model_class(torch):
    nn = torch.nn
    functional = nn.functional

    def mlp(input_features: int, output_features: int, dropout: float):
        layers: list[Any] = [nn.Linear(input_features, output_features), nn.SiLU()]
        if dropout:
            layers.append(nn.Dropout(dropout))
        return nn.Sequential(*layers)

    class WellSTSurrogate(nn.Module):
        def __init__(self, config: WellSTConfig) -> None:
            super().__init__()
            self.config = config
            self.well_embedding = nn.Embedding(config.num_wells, config.well_embedding_dim)
            self.static_encoder = mlp(config.static_features, config.static_hidden_dim, config.dropout)
            self.initial_encoder = mlp(config.initial_features, config.static_hidden_dim, config.dropout)
            self.control_encoder = mlp(config.control_features, config.control_hidden_dim, config.dropout)
            self.baseline_encoder = (
                mlp(config.target_features, config.control_hidden_dim, config.dropout)
                if config.prediction_mode == "baseline_response"
                else None
            )
            self.scenario_encoder = mlp(config.scenario_features, config.control_hidden_dim, config.dropout) if config.scenario_features else None
            fused_features = (
                config.well_embedding_dim
                + config.static_hidden_dim * 2
                + config.control_hidden_dim
                + (config.control_hidden_dim if config.prediction_mode == "baseline_response" else 0)
                + (config.control_hidden_dim if config.scenario_features else 0)
            )
            self.fusion = mlp(fused_features, config.hidden_dim, config.dropout)
            self.gru1 = nn.GRU(config.hidden_dim, config.hidden_dim, num_layers=config.gru1_layers, batch_first=True, dropout=config.dropout if config.gru1_layers > 1 else 0.0)
            self.context_encoder = mlp(config.hidden_dim, config.hidden_dim, config.dropout)
            self.context_gate = nn.Linear(config.hidden_dim * 2, config.hidden_dim)
            self.gru2 = nn.GRU(config.hidden_dim, config.hidden_dim, num_layers=config.gru2_layers, batch_first=True, dropout=config.dropout if config.gru2_layers > 1 else 0.0)
            self.output_head = nn.Linear(config.hidden_dim, config.target_features)

        def forward(
            self,
            static_well,
            initial_state,
            controls,
            scenario=None,
            valid_mask=None,
            baseline_reference=None,
            output_mask=None,
        ):
            batch, timesteps, wells, _ = _check_inputs(self.config, static_well, initial_state, controls, scenario)
            device = controls.device
            dtype = next(self.parameters()).dtype
            static_well = static_well.to(device=device, dtype=dtype)
            initial_state = initial_state.to(device=device, dtype=dtype)
            controls = controls.to(device=device, dtype=dtype)
            if scenario is not None:
                scenario = scenario.to(device=device, dtype=dtype)
            if self.config.prediction_mode == "baseline_response":
                if baseline_reference is None or baseline_reference.shape != (
                    batch,
                    timesteps,
                    wells,
                    self.config.target_features,
                ):
                    raise ValueError("baseline reference shape does not match WellST config")
                baseline_reference = baseline_reference.to(device=device, dtype=dtype)
            mask = _resolve_mask(torch, valid_mask, batch, timesteps, wells, device)
            mask_float = mask.unsqueeze(-1).to(dtype=controls.dtype)
            static_encoded = self.static_encoder(static_well)
            if static_well.ndim == 2:
                static_encoded = static_encoded.unsqueeze(0).expand(batch, -1, -1)
            initial_encoded = self.initial_encoder(initial_state)
            identity = self.well_embedding(torch.arange(wells, device=device)).unsqueeze(0).expand(batch, -1, -1)
            local_parts = [
                static_encoded.unsqueeze(1).expand(-1, timesteps, -1, -1),
                initial_encoded.unsqueeze(1).expand(-1, timesteps, -1, -1),
                identity.unsqueeze(1).expand(-1, timesteps, -1, -1),
                self.control_encoder(controls),
            ]
            if self.baseline_encoder is not None:
                baseline_encoded = self.baseline_encoder(baseline_reference)
                local_parts.append(baseline_encoded)
            if scenario is not None:
                scenario_encoded = self.scenario_encoder(scenario)
                local_parts.append(scenario_encoded.unsqueeze(2).expand(-1, -1, wells, -1))
            fused = self.fusion(torch.cat(local_parts, dim=-1))
            local_sequence = fused.permute(0, 2, 1, 3).reshape(batch * wells, timesteps, self.config.hidden_dim)
            first_temporal, _ = self.gru1(local_sequence)
            first_temporal = first_temporal.reshape(batch, wells, timesteps, self.config.hidden_dim).permute(0, 2, 1, 3)
            denominator = mask_float.sum(dim=2, keepdim=True).clamp_min(1.0)
            pooled = (first_temporal * mask_float).sum(dim=2, keepdim=True) / denominator
            context = self.context_encoder(pooled.squeeze(2)).unsqueeze(2).expand(-1, -1, wells, -1)
            gate = torch.sigmoid(self.context_gate(torch.cat((first_temporal, context), dim=-1)))
            mixed = (first_temporal + gate * context) * mask_float
            mixed_sequence = mixed.permute(0, 2, 1, 3).reshape(batch * wells, timesteps, self.config.hidden_dim)
            second_temporal, _ = self.gru2(mixed_sequence)
            second_temporal = second_temporal.reshape(batch, wells, timesteps, self.config.hidden_dim).permute(0, 2, 1, 3)
            outputs = self.output_head(second_temporal) * mask_float
            if output_mask is not None:
                if output_mask.shape != (batch, timesteps, wells, self.config.target_features) or output_mask.dtype is not torch.bool:
                    raise ValueError("output_mask must be boolean [batch,time,well,target]")
                outputs = outputs * output_mask.to(device=device, dtype=outputs.dtype)
            return outputs

    return WellSTSurrogate


def _check_inputs(config, static_well, initial_state, controls, scenario):
    if controls.ndim != 4 or controls.shape[2] != config.num_wells or controls.shape[3] != config.control_features:
        raise ValueError("controls shape does not match WellST config")
    batch, timesteps, wells, _ = controls.shape
    if initial_state.shape != (batch, wells, config.initial_features):
        raise ValueError("initial state shape does not match WellST config")
    if static_well.shape not in {(wells, config.static_features), (batch, wells, config.static_features)}:
        raise ValueError("static feature shape does not match WellST config")
    if config.scenario_features and (scenario is None or scenario.shape != (batch, timesteps, config.scenario_features)):
        raise ValueError("scenario feature shape does not match WellST config")
    if not config.scenario_features and scenario is not None:
        raise ValueError("scenario features are not expected by WellST config")
    return batch, timesteps, wells, config.target_features


def _resolve_mask(torch, mask, batch: int, timesteps: int, wells: int, device):
    if mask is None:
        return torch.ones((batch, timesteps, wells), dtype=torch.bool, device=device)
    if mask.shape != (batch, timesteps, wells) or mask.dtype is not torch.bool:
        raise ValueError("valid mask does not match WellST shape")
    return mask.to(device=device)


def _torch_load(torch, path: Path):
    try:
        return torch.load(path, map_location="cpu", weights_only=True)
    except TypeError:
        return torch.load(path, map_location="cpu")


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"{path.name} must contain an object")
    return value


def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _initial_feature(well, name: str) -> float:
    if name == "is_producer":
        return float(well.mode is WellMode.PRODUCER)
    if name == "is_injector":
        return float(well.mode is WellMode.INJECTOR)
    if name == "is_shut":
        return float(well.mode is WellMode.SHUT)
    return float(getattr(well, name))


def _mode_from_flags(values: Mapping[str, Any]) -> WellMode:
    flags = {
        WellMode.PRODUCER: float(values["is_producer"]),
        WellMode.INJECTOR: float(values["is_injector"]),
        WellMode.SHUT: float(values["is_shut"]),
    }
    active = [mode for mode, value in flags.items() if value > 0.5]
    if len(active) != 1:
        raise ProviderSchemaError("baseline control row must contain exactly one well mode")
    return active[0]


def _control_feature(mode: WellMode, rate: float, previous_rate: float, changed: bool, since_change: int, name: str) -> float:
    if name == "target_rate":
        return float(rate)
    if name == "is_producer":
        return float(mode is WellMode.PRODUCER)
    if name == "is_injector":
        return float(mode is WellMode.INJECTOR)
    if name == "is_shut":
        return float(mode is WellMode.SHUT)
    if name == "delta_target_rate":
        return float(rate - previous_rate)
    if name == "mode_changed":
        return float(changed)
    if name == "time_since_change_months":
        return float(since_change)
    raise ProviderSchemaError(f"unsupported control feature: {name}")


def _scenario_feature(month: int, index: int, total_steps: int, controls: Mapping[str, Any], modes: list[WellMode], name: str) -> float:
    if name == "month_index":
        return float(index)
    if name == "sin_month":
        return float(np.sin(2.0 * np.pi * (month - 1) / 12.0))
    if name == "cos_month":
        return float(np.cos(2.0 * np.pi * (month - 1) / 12.0))
    if name == "total_producer_target":
        return float(sum(item.target_rate for item in controls.values() if item.mode is WellMode.PRODUCER))
    if name == "total_injector_target":
        return float(sum(item.target_rate for item in controls.values() if item.mode is WellMode.INJECTOR))
    if name == "active_producers":
        return float(sum(mode is WellMode.PRODUCER for mode in modes))
    if name == "active_injectors":
        return float(sum(mode is WellMode.INJECTOR for mode in modes))
    if name == "time_fraction":
        return float(index / max(1, total_steps - 1))
    if name == "mean_producer_target":
        return float(sum(item.target_rate for item in controls.values() if item.mode is WellMode.PRODUCER) / max(1, len(controls)))
    if name == "mean_injector_target":
        return float(sum(item.target_rate for item in controls.values() if item.mode is WellMode.INJECTOR) / max(1, len(controls)))
    if name == "active_producer_fraction":
        return float(sum(mode is WellMode.PRODUCER for mode in modes) / max(1, len(modes)))
    if name == "active_injector_fraction":
        return float(sum(mode is WellMode.INJECTOR for mode in modes) / max(1, len(modes)))
    raise ProviderSchemaError(f"unsupported scenario feature: {name}")
