from __future__ import annotations

from dataclasses import replace

from .intents import (
    InjectionSearchIntent,
    ProductionSearchIntent,
    SearchIntentKind,
)
from aios_track2.optimization import SearchEventType


def build_evidence_fixed_intents(
    production: ProductionSearchIntent,
    injection: InjectionSearchIntent,
) -> tuple[ProductionSearchIntent | InjectionSearchIntent, ...]:
    """Expand live role outputs into a bounded, typed evidence-backed set.

    The added intents widen search families and exploration scope only. They do
    not contain rates, schedules, trajectories, or economic values; the
    compiler and numerical optimizer remain authoritative for those decisions.
    """
    production_core = replace(
        production,
        allowed_events=tuple(
            dict.fromkeys(
                (*production.allowed_events, SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE)
            )
        ),
        intent_type=SearchIntentKind.PRODUCTION_ADJUSTMENT,
    )
    injection_core = replace(
        injection,
        allowed_events=tuple(
            dict.fromkeys(
                (*injection.allowed_events, SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE)
            )
        ),
        intent_type=SearchIntentKind.INJECTION_BALANCE,
    )

    def exploration_intents(intent: ProductionSearchIntent | InjectionSearchIntent):
        events = (SearchEventType.STOP, SearchEventType.RATE_PLATEAU_CHANGE)
        yield replace(
            intent,
            target_regions=(),
            candidate_wells=(),
            priority={},
            allowed_events=events,
            intent_type=SearchIntentKind.EXPLORE,
            exploration=True,
            reason_codes=tuple(dict.fromkeys((*intent.reason_codes, "evidence_candidate_scope_breadth"))),
        )
        yield replace(
            intent,
            target_regions=(),
            candidate_wells=(),
            priority={},
            allowed_events=(SearchEventType.STOP,),
            intent_type=SearchIntentKind.SHUT_TEST,
            exploration=True,
            reason_codes=tuple(dict.fromkeys((*intent.reason_codes, "evidence_stop_family_recall"))),
        )

    return (
        production_core,
        injection_core,
        *exploration_intents(production),
        *exploration_intents(injection),
    )

