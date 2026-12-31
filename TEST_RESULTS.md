# Test execution record

Run the test suite from the project root:

`python -m unittest discover -s tests -v`

The tests cover required CSV headers, header normalization, blank-field flags, within-case exact-label strength comparisons, cross-case separation, summary counts, audit structure, and SHA-256 payload-change detection.

The latest local run completed with **24 tests passing**. These unit tests validate the deterministic rule engine only; they do not validate clinical correctness, user-interface behavior, or production readiness.
