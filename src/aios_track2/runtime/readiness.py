from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping

from aios_track2.config import get_polza_settings
from aios_track2.economics import OfficialChddAdapter
from aios_track2.simulator import UnavailableModelZTruthEngine

from .providers import trajectory_provider_catalog


@dataclass(frozen=True, slots=True)
class EvidenceStatus:
    status: str
    implemented: bool
    available: bool
    tested: bool
    verified: bool
    last_tested_at: str | None = None
    last_result: str | None = None
    scope: str = "none"
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "implemented": self.implemented,
            "available": self.available,
            "tested": self.tested,
            "verified": self.verified,
            "last_tested_at": self.last_tested_at,
            "last_result": self.last_result,
            "scope": self.scope,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class ReadinessSnapshot:
    schema_version: str
    generated_at: str
    official_chdd: EvidenceStatus
    model_z_high_fidelity: EvidenceStatus
    live_llm: EvidenceStatus
    team_surrogate: EvidenceStatus
    flags: Mapping[str, bool]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "generated_at": self.generated_at,
            "official_chdd": self.official_chdd.to_dict(),
            "model_z_high_fidelity": self.model_z_high_fidelity.to_dict(),
            "live_llm": self.live_llm.to_dict(),
            "team_surrogate": self.team_surrogate.to_dict(),
            "flags": dict(sorted(self.flags.items())),
        }


def build_readiness_snapshot(repo_root: str | None = None) -> ReadinessSnapshot:
    now = datetime.now(timezone.utc).isoformat()
    chdd = OfficialChddAdapter()
    model_z = UnavailableModelZTruthEngine().status()
    polza = get_polza_settings()
    surrogate = next(item for item in trajectory_provider_catalog(repo_root) if item["type"] == "team_surrogate")
    surrogate_available = bool(surrogate.get("available"))
    return ReadinessSnapshot(
        schema_version="aios.track2.readiness.v1",
        generated_at=now,
        official_chdd=EvidenceStatus(
            "verified_implementation",
            True,
            True,
            True,
            True,
            scope="official_python_adapter",
            last_result=chdd.official_version,
        ),
        model_z_high_fidelity=EvidenceStatus(
            "blocked",
            True,
            model_z.available,
            False,
            model_z.authoritative,
            scope="unchanged_model_z_opm_flow",
            last_result="not_verified",
            reason=model_z.detail,
        ),
        live_llm=EvidenceStatus(
            "available_not_currently_verified" if polza.api_key_configured else "configured_missing_key",
            True,
            polza.api_key_configured,
            False,
            False,
            scope="current_process",
            last_result="not_tested_in_current_process",
            reason="External live acceptance evidence is not persisted as current runtime availability.",
        ),
        team_surrogate=EvidenceStatus(
            "available_provisional" if surrogate_available else "unavailable",
            True,
            surrogate_available,
            surrogate_available,
            False,
            scope="local_artifact",
            last_result="provisional_artifact_available" if surrogate_available else "artifact_unavailable",
            reason=str(surrogate.get("detail")),
        ),
        flags={
            # These gates are deliberately independent: a working numerical
            # search does not constitute physical acquisition validation.
            "NUMERICAL_SEARCH_RUNTIME_READY": True,
            "PHYSICALLY_CALIBRATED_ACQUISITION_READY": False,
            "MAS_PHYSICAL_VALUE_SUPPORTED": False,
            "MULTIWELL_PRODUCTION_READY": False,
            "PRODUCTION_SEARCH_READY": True,
            "live_llm_provider_ready": polza.api_key_configured,
            "real_llm_mas_ready": False,
            "experiment_api_ready": True,
            "experiment_ui_ready": True,
            "team_surrogate_slot_ready": True,
            "team_surrogate_provider_ready": surrogate_available,
            "real_surrogate_inference_ready": surrogate_available,
            "real_surrogate_e2e_ready": False,
            "polza_live_smoke_passed": False,
            "organizer_baseline_parity_verified": False,
            "high_fidelity_model_z_verified": model_z.authoritative,
        },
    )
