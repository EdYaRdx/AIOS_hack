"""Pinned upstream provisional strict-OPM replay implementation.

The modules in this package are copied verbatim from the audited upstream
repository.  Keep the provenance below next to the vendored code so a replay
record can identify the exact implementation that produced it.
"""

UPSTREAM_REPOSITORY = "https://github.com/alexeikrivilev-cyber/AIOSHack"
UPSTREAM_COMMIT = "1221e3cdfc40e02d3d8e601e22ce8a9ecb5e4eab"

UPSTREAM_FILE_SHA256 = {
    "prepare_opm_compat_experiment.py": "37C6B16539518A5C97FB4C6782BE77A82121449DA0935B0F7DBBC60103B620BE",
    "prepare_opm_product_replay.py": "2FBC82CAB98A1C217C29036F04FEAA376247DDC3554C647BF8D8EDDCBF4216AB",
    "materialize_opm_candidate_schedule.py": "B5114D5CBAE387113A163BE7DE0B109A39C1C19C418400B02F810A56E4D6733F",
    "export_opm_summary.py": "98643FD6B198684D25663B57BCC936F1298B35570B40A4F1783C8B01B355EF7B",
    "score_opm_replay_chdd.py": "0FDD64B0073723F9CF77856874826B2728B9B0733330577378E0D4939F0CB9CB",
}

__all__ = ["UPSTREAM_REPOSITORY", "UPSTREAM_COMMIT", "UPSTREAM_FILE_SHA256"]
