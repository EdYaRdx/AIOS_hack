"""Scenario-driven runtime integration layer."""

from .optimize import OptimizationRunResult, optimize_scenario
from .providers import build_trajectory_provider, trajectory_provider_catalog
from .scenario import (
    ArtifactConfig,
    HorizonConfig,
    MasConfig,
    OptimizationScenario,
    ProviderConfig,
    load_optimization_scenario,
)
from .regions import RegionMap, resolve_region_map
from .report import OptimizationRunReport, RunCandidateSummary, RunReport, RunResult
from .readiness import EvidenceStatus, ReadinessSnapshot, build_readiness_snapshot
from .acceptance import build_full_horizon_scenario, run_full_horizon_acceptance
from .surrogate_acceptance import (
    CANONICAL_SCENARIO,
    CHAMPION_ARTIFACT_ID,
    SurrogateAcceptanceError,
    run_surrogate_acceptance,
    validate_surrogate_artifact,
)
from .experiments import ExperimentSpec, export_experiment_csv, run_experiment
from .packaging import PackageResult, build_submission
from .artifacts import ArtifactCheck, check_artifacts, load_artifact_manifest
from .physical import (
    GOLDEN_INCUMBENT_ID,
    GOLDEN_MANIFEST_RELATIVE,
    PHYSICAL_CHDD_ABS_TOLERANCE,
    PhysicalVerificationError,
    PhysicalVerificationRequest,
    PhysicalVerificationResult,
    PhysicalVerificationService,
    audit_schedule_controls,
    load_golden_physical_manifest,
)
from .economic_audit import audit_report, build_economics_payload, build_submission_claim, load_parity_references
from .initial_state import INITIAL_FEATURE_ORDER, INITIAL_STATE_COLUMNS, InitialStateValidationError, load_initial_state_csv
from .campaign import (
    CAMPAIGN_ID,
    CampaignLedger,
    CampaignState,
    CampaignStateStore,
    IncumbentRegistry,
    OpmReplayRecord,
    TopKPromotionRecord,
    record_opm_replay,
    record_surrogate_run,
)
from .opm import (
    OPM_IMAGE,
    OPM_IMAGE_DIGEST,
    OPM_VERSION,
    StrictOpmCapability,
    StrictOpmPipelineError,
    StrictOpmReplayUnavailable,
    check_strict_opm_capability,
    run_strict_opm_replay,
    run_upstream_strict_opm_replay,
)
from .search_plan import (
    SearchPlanCompiler,
    SearchPlanExecutabilityResult,
    SearchPlanResolution,
    assess_search_plan_executability,
    compile_search_plan,
    ensure_executable_search_plan,
)
from .candidate_set import CandidateSet

__all__ = [
    "ArtifactConfig",
    "HorizonConfig",
    "MasConfig",
    "OptimizationRunResult",
    "OptimizationRunReport",
    "RunReport",
    "RunCandidateSummary",
    "RunResult",
    "OptimizationScenario",
    "ProviderConfig",
    "build_trajectory_provider",
    "trajectory_provider_catalog",
    "load_optimization_scenario",
    "optimize_scenario",
    "RegionMap",
    "resolve_region_map",
    "SearchPlanCompiler",
    "SearchPlanExecutabilityResult",
    "SearchPlanResolution",
    "assess_search_plan_executability",
    "ensure_executable_search_plan",
    "compile_search_plan",
    "CandidateSet",
    "EvidenceStatus",
    "ReadinessSnapshot",
    "build_readiness_snapshot",
    "build_full_horizon_scenario",
    "run_full_horizon_acceptance",
    "CANONICAL_SCENARIO",
    "CHAMPION_ARTIFACT_ID",
    "SurrogateAcceptanceError",
    "run_surrogate_acceptance",
    "validate_surrogate_artifact",
    "ExperimentSpec",
    "export_experiment_csv",
    "run_experiment",
    "PackageResult",
    "build_submission",
    "ArtifactCheck",
    "check_artifacts",
    "load_artifact_manifest",
    "GOLDEN_INCUMBENT_ID",
    "GOLDEN_MANIFEST_RELATIVE",
    "PHYSICAL_CHDD_ABS_TOLERANCE",
    "PhysicalVerificationError",
    "PhysicalVerificationRequest",
    "PhysicalVerificationResult",
    "PhysicalVerificationService",
    "audit_schedule_controls",
    "load_golden_physical_manifest",
    "audit_report",
    "build_economics_payload",
    "build_submission_claim",
    "load_parity_references",
    "INITIAL_FEATURE_ORDER",
    "INITIAL_STATE_COLUMNS",
    "InitialStateValidationError",
    "load_initial_state_csv",
    "CAMPAIGN_ID",
    "CampaignLedger",
    "CampaignState",
    "CampaignStateStore",
    "IncumbentRegistry",
    "OpmReplayRecord",
    "TopKPromotionRecord",
    "record_opm_replay",
    "record_surrogate_run",
    "StrictOpmReplayUnavailable",
    "StrictOpmPipelineError",
    "StrictOpmCapability",
    "check_strict_opm_capability",
    "OPM_IMAGE",
    "OPM_IMAGE_DIGEST",
    "OPM_VERSION",
    "run_strict_opm_replay",
    "run_upstream_strict_opm_replay",
]
