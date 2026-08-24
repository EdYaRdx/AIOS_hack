from __future__ import annotations

from aios_track2.domain import ControlSchedule, FieldState, Provenance, Trajectory

from .base import HighFidelityUnavailableError, SimulatorStatus


class UnavailableModelZTruthEngine:
    """Explicit blocker boundary required by ADR 0005."""

    name = "model-z-high-fidelity"
    provenance = Provenance.VERIFIED_HIGH_FIDELITY

    def status(self) -> SimulatorStatus:
        return SimulatorStatus(
            available=False,
            authoritative=False,
            provenance=self.provenance,
            detail=(
                "No unchanged-Model-Z simulator path has been verified. "
                "OPM Flow/PINCHREG compatibility remains unverified."
            ),
            blocker_id="BLK-001",
        )

    def predict(self, state: FieldState, schedule: ControlSchedule) -> Trajectory:
        del state, schedule
        raise HighFidelityUnavailableError(self.status().detail)
