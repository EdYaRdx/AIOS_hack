# MAS / Search / H14 research packet

This directory is a read-only research bundle for the deep MAS/search/H14
forensics pass. It is intentionally separate from production configuration.

Run the evidence builder from the repository root:

```powershell
.\.venv\Scripts\python.exe experiments\mas_h14_research\run_research.py
```

The builder consumes tracked Phase 10-14/17 evidence and performs cheap
structural probes against the current candidate generator. It does not call
Polza, a trajectory provider, Official CHDD, or Strict OPM. It does not change
production defaults, organizer originals, BLIND inputs, surrogate weights, or
release artifacts.

The machine-readable conclusion is in `final_research_report.json`; the short
human-readable conclusion is in `final_research_report.md`. Files with
`NOT_COMPLETED`, `NOT_EXECUTED`, or `PARTIAL` status are deliberate boundaries,
not fabricated results.
