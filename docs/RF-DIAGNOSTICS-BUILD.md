# RF diagnostics build

This branch build applies `tools/apply_mlr_rf_diagnostics.py` after the V5A customization scripts. The workflow verifies that the generated board API and receiver diagnostics are present before running native tests and packaging the Windows installer.

This is a diagnostic firmware build, not a confirmed RF sensitivity fix. Install only after the generated build passes the workflow checks and the test procedure is reviewed.
