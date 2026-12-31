# Test execution record

Executed on 2026-12-31 from the project root:

```bash
python -m unittest discover -s tests -v
```

**Result: 30 tests passed.** The tests cover required CSV headers, header normalization, extra-value and malformed-quote rejection, short-row handling, source-line retention, blank-field flags, within-case exact-label strength comparisons, cross-case separation, unambiguous multi-file source references, input immutability, summary counts, audit document structure, and SHA-256 payload-change detection.

Python syntax compilation also passed for `app.py` and `doseanchor_core.py`. These checks validate the deterministic rule engine and Python syntax only; they do not validate clinical correctness, the rendered Streamlit interface, deployment, or production readiness. The Streamlit interface must still be launched and checked in the target environment.
