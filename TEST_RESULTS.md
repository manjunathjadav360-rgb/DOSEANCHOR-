# Test execution record

Run the test suite from the project root:

`python -m unittest discover -s tests -v`

The tests cover required CSV headers, header normalization, blank key-field flags, exact-label strength comparisons, summary counts, audit structure, and SHA-256 payload-change detection.

The local run completed with **22 tests passing**. These unit tests validate the deterministic rule engine only; they do not validate clinical correctness, user-interface behavior, or production readiness.
