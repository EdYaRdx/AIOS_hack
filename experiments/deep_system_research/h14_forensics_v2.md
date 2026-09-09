# H14 raw forensics v2

Fresh parse compares only the candidate AIOS window `2007-01-01..2025-08-01` and finds `186` changed controls on wells `6`. Intended semantics are well6 injector RATE200 over 224 monthly dates. The immutable baseline content matches after line-ending normalization; the raw worktree hash is the CRLF variant. The parser/manifest evidence does not expose a per-command simulator trace.
