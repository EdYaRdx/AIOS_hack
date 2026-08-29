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
from .search_plan import SearchPlanCompiler, compile_search_plan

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
    "compile_search_plan",
]
