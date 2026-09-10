"""Pinned upstream provisional strict-OPM replay implementation.

The modules in this package are vendored from the audited upstream repository.
The product replay helper carries a small local fail-closed duplicate-date
hardening patch; hashes below identify the exact bytes used by this checkout.
"""

UPSTREAM_REPOSITORY = "https://github.com/alexeikrivilev-cyber/AIOSHack"
UPSTREAM_COMMIT = "1221e3cdfc40e02d3d8e601e22ce8a9ecb5e4eab"

UPSTREAM_FILE_SHA256 = {
    "prepare_opm_compat_experiment.py": "C243834FFC627E919C407CFF800C151CFFDDAF909FDADA9D4621C30FD176B485",
    "prepare_opm_product_replay.py": "5E510F58CD22E118CD96D577ECACB30CB0F1C6101D3B2AC3C03730A1BFD919BF",
    "materialize_opm_candidate_schedule.py": "C636E18BF0F5167411B8EC34960E8249E63F21380B5525457FEB6B47A7502E72",
    "export_opm_summary.py": "870D9FB030C66F43B543941355FD5F3B0676A0DC43622D64D71D829EA0A939A6",
    "score_opm_replay_chdd.py": "E350338506E0BDD4E2A71509A43B0DB9CD4B9A9C1CC3AF8D09B06492AC7DB619",
}

UPSTREAM_LOCAL_PATCHES = {
    "prepare_opm_product_replay.py": "reject ambiguous duplicate date segments instead of overwriting them"
}

__all__ = ["UPSTREAM_REPOSITORY", "UPSTREAM_COMMIT", "UPSTREAM_FILE_SHA256", "UPSTREAM_LOCAL_PATCHES"]
