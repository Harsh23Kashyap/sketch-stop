# Sketch Stop

A query-review tool and full-corpus angular-sketch comparison related to Moses Charikar's *Similarity Estimation Techniques from Rounding Algorithms* (STOC 2002). The experiment asks whether an adaptive prefix rule saves examined bits against a fixed 512-bit confidence-plus-exact-fallback control, and what it costs in additional exact comparisons.

The first complete run, independent reconstruction and full fresh repeat are finished. All 68 deterministic scientific files match. Core native application QA is recorded locally; publication is pending. The saved findings show fewer examined bits with more exact fallback, and more aggregate false rejections at the lower threshold. See [FINDINGS.md](FINDINGS.md).

The prospective protocol uses the earlier working title *Angle Budget*. Publication uses *Sketch Stop* because the former repository name already belongs to a different study. Protocol bytes and scientific choices are unchanged.

## Scope

Every ISOLET training vector is a gallery row (6,238), and every test vector is a query (1,559). All 617 coordinates are retained, with exact four-decimal integer encoding. The 9,725,042 pairs are evaluated with eight frozen projection matrices and two thresholds. Target letter labels are validated during ingestion and discarded. These are repeated evaluations of one feature corpus, not independent field samples, semantic relevance judgments or letter recognition results.

Registered controls include exact cosine, four point-estimate budgets, four single-look confidence budgets with fresh exact fallback, and a five-look adaptive confidence rule. The adaptive kernel physically stops XOR work on resolved pairs. It recomputes selected feature dots for unresolved pairs. Shared preprocessing, logical budgets and actual defined kernel counters are distinct; none is a measured latency improvement.

Read [PROTOCOL.md](PROTOCOL.md), [SOURCE_READING.md](SOURCE_READING.md), [IMPLEMENTATION_NOTES.md](IMPLEMENTATION_NOTES.md) and [DESIGN.md](DESIGN.md).

## Reproduce

Use Python 3.14.7 and a project-local virtual environment. NumPy is pinned; no GPU or model service is used.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
.venv/bin/python validate_inputs.py --download-source
.venv/bin/python probe_projection_portability.py
.venv/bin/python check_boundaries.py
.venv/bin/python run_study.py reproduction
.venv/bin/python independent_check.py reproduction
.venv/bin/python compare_repeat.py first-run reproduction
.venv/bin/python analyze_study.py reproduction reproduction-analysis
```

The runner refuses an existing output directory and preserves the first failure. Do not remove or overwrite a failed attempt to make the history look clean. Frozen arrays are loaded directly; the input validator can reconstruct them from the original UCI ZIP and regenerate all projection matrices. All complete saved scientific evidence is required for comparison; elapsed-time receipts are separate.

The checker imports no runner, kernel or generator helper. It uses Python scalar norms, feature-wise outer-product dot reduction, a different projection reduction with exact exceptions, and unpacked mismatch-bit accumulation. It shares Python and NumPy, so it is not an independent numerical-library audit.

## Application

The static query desk loads complete evidence in bounded shards. A selected pair exposes exact coordinates, saved mismatch counts, confidence intervals, the actual adaptive stopping point and the fixed control. Every registered arm is visible in the per-query cost table. Personal notes and source-bound JSON exports stay local.

Font notices are retained under `site/fonts`. Derived ISOLET features retain attribution to Ron Cole and Mark Fanty (1991), UCI DOI [10.24432/C51G69](https://doi.org/10.24432/C51G69), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Paper PDFs and private contact or QA records are not redistributed.

## Application checks and limits

Core local checks cover query/pair selection, alternate settings, actual saved-error inspection, notes and undo, JSON and static HTML downloads, editor/style rollback, keyboard skip, 390px and 200% application-text fit, missing-data and checksum recovery. Sixteen named text-colour pairs pass 4.5:1. Spoken screen-reader use, OS reduced-motion emulation, exhaustive diagram/editor contrast, all formatting controls and all timing paths remain unverified. No official performance score or hosted check is claimed before publication. Snapshot fonts load from the original site; the snapshot is not a bundled offline application.

## Matrix portability

The first Linux CI attempt stopped at the optional Gaussian-regeneration equality check before executing the study. The local Apple generation repeat was exact. All scientific repeats load the original frozen matrices, as required by the prospective protocol. `probe_projection_portability.py` records platform/version, differing coordinates and the maximum difference; regenerated values never enter scoring. CI still reconstructs the full original corpus, verifies every frozen input hash, runs every registered comparison and requires exact equality of all deterministic scientific outputs. The first failed run remains available as run49602421412.
