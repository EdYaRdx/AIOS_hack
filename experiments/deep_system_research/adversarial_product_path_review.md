# Adversarial product-path review

The served UI is the embedded `_html()` in `src/aios_track2/api/server.py`, not the untracked `api/ui.py`. API smoke must therefore be considered the product path. The canonical catalog is explicit and arbitrary paths are rejected. CLI and API are separate entry points and may differ in preset exposure; the parity artifact records this rather than assuming parity.

Counterevidence: a Docker container can serve an older image if it was not rebuilt, so the packet records image/container verification separately from source measurements.
