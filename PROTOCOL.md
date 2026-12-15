# Angle Budget: prospective full-corpus protocol

Committed before projection generation, implementation or scored outcomes. Historical source: Charikar, *Similarity Estimation Techniques from Rounding Algorithms* (STOC 2002), section 3. Source coverage and data provenance are in SOURCE_READING.md. The finite-look stopping rule is an application of a standard concentration inequality, not a new theorem or hash family.

## Question and comparisons

Can adaptive prefix comparison reduce examined sketch bits relative to a strong fixed 512-bit confidence-plus-exact-fallback control, and how many additional exact comparisons does it require? Primary report is the paired difference in mean examined bits, accompanied by differences in exact fallback count, false approvals and false rejections. Never combine these unlike costs into an invented speedup. Decision accuracy alone is insufficient: both methods may tie because they use exact fallback.

Arms: exact cosine for every pair; point-estimate sketches of 64, 128, 256, 512 bits; single-look confidence-plus-exact-fallback controls of 64, 128, 256, 512 bits; and adaptive 32/64/128/256/512-bit confidence-plus-exact fallback. The512-bit confidence control is the registered primary comparator. Show every registered control; do not select a favorable fixed budget after outcomes. The point-estimate arms are diagnostics and not the only baselines.

## Complete corpus and frozen inputs

Use every official ISOLET training feature vector (6,238) as gallery and every official test feature vector (1,559) as queries, in original row order:9,725,042 distinct pairs. Retain all 617 coordinates as provided, with no learned embedding, centering or feature selection. Original values have exactly four decimal places and are scaled by the source into[-1,1]; parse them without a floating-point round trip as integers at scale 10,000. Prove integer accumulation bounds before using int64. Parse and validate the last target column, then discard it from all experiment inputs and outputs. Letter labels are not similarity judgments.

Eight fixed projection seed labels: 2026121501 through 2026121508 inclusive. For each seed use NumPy 2.4.4 Generator(PCG64(seed)).standard_normal((617,512),dtype=float64), dimension-major row order, with no normalization or resampling. Freeze each complete little-endian float64 matrix and all corpus arrays before scoring. Repeats load these exact frozen matrices; they do not generate new ones. Check all matrix values finite. Record generator/version and compressed/decompressed hashes. The source ZIP SHA-256 is fe2e0d45f1057d112e051d309070992fc178e7f6922cc7b4e8b2bd310303a053. Data is CC BY 4.0; credit Cole and Fanty, DOI10.24432/C51G69. Raw source metadata contacts and source-paper PDF stay out of publication.

The same pairs recur across eight seeds and two thresholds. There are 77,800,336 pair/seed streams and 155,600,672 pair/seed/threshold evaluations per arm, not 155 million independent samples. No subsampling or removal of hard cases. Corpus structural checks and zero-vector counts are input validation, not a scored pilot. Additional boundary fixtures are separate diagnostics, never mixed into the corpus denominator.

## Metric and exact reference

Cosine thresholds are 4/5 and 9/10, with equality accepted. For nonzero vectors u,v and a positive threshold a/b, the exact predicate is dot(u,v)>=0 and b²*dot(u,v)² >= a²*norm²(u)*norm²(v). Integer dots and norms may use int64 only after an explicit safe bound; squared comparison products use Python arbitrary-precision integers. No floating square root or target letter determines truth. A zero norm is undefined and yields an explicit invalid/abstain outcome, reported separately, never an implicit match or a dropped row.

For Gaussian hyperplanes, each bit is1 when the exact dot product with the frozen binary64 coefficients is nonnegative, else0. Record numeric roundoff checking and exact exception counts. The independent checker uses a different numeric reduction, a conservative gamma(2d) forward-error bound and exact binary-rational integer arithmetic where the sign interval includes zero. Overflow/underflow assumptions and all ambiguous cases are checked. The finite frozen PRNG instantiation is not a proof of ideal independent Gaussian randomness or a deployed risk guarantee.

## Stopping and fallback

Let q be mismatch probability and q_tau=acos(tau)/pi. The point-estimate arm accepts when its mismatch fraction<=q_tau. Confidence methods use alpha=0.01 per fixed pair. For a fixed budget n, radius=sqrt(log(2/alpha)/(2n)). For the adaptive five registered looks, radius=sqrt(log(2*5/alpha)/(2n)); the union bound spends alpha/5 at each look. Clip interval endpoints to[0,1]. With a conservative numeric guard1e-12, accept when upper+guard<=q_tau, reject when lower-guard>q_tau, otherwise continue or perform exact comparison at the final budget. Zero/invalid vectors follow the explicit invalid branch.

The ideal-model alpha statement is pointwise for one pair and, for adaptive, its five looks. It is not a familywise guarantee across the corpus, seeds, thresholds or methods, nor a measured deployment bound. Shared projections create dependencies across pairs. Do not label the application threshold certified safe.

The candidate must physically skip later XOR/popcount blocks for resolved pairs. A full Hamming computation followed by reading an earlier prefix is not a physical early-stop result. Fallback must recompute selected exact dot products from feature vectors, not look up oracle labels. Hash generation is common preprocessing; retain its cost separately. If data sharing reuses a count across diagnostic arms, record physical reuse and logical per-arm cost distinctly. Record executed pair-block bytes, selected exact comparisons and scalar dot dimensions; these are defined kernel counters, not CPU instruction or memory-bandwidth measurements. Descriptive wall times include indexing/scatter overhead and cannot establish a stable latency gain on a concurrently occupied laptop.

## Validation, analysis and failure policy

Freeze implementation and separate checker before scoring. Preserve the first outputs and any failure before analysis; do not overwrite or rerun to select a favorable seed. Terminal counts must include every query/gallery/seed/threshold and registered arm. Save sufficient prefix counts/decisions and input provenance to reconstruct every outcome, not only selected examples. Hash masks and selected cases must be traceable to first evidence.

The independent checker imports no runner/generator/decision helpers. It reconstructs corpus integers from the original source locally, checks all frozen array shapes/hashes, recomputes projection signs with explicit error/exact-exception handling, reconstructs Hamming prefixes and exact integer comparisons by a separate reduction, and checks all decisions, stopping levels and defined counters. Shared NumPy/primitive runtime is a limitation, not a fully independent numerical-library audit. Any resource-driven amendment must precede the affected scoring and preserve the original protocol and failure.

For each seed/threshold/arm report TP,TN,FP,FN,invalids, class denominators, precision/recall and balanced accuracy when defined; no majority-negative accuracy shortcut. Report all early-accept/early-reject/undecided-at-budget counts, average/quantile examined bits and actual fallback counts. Primary paired differences are computed on the same queries, gallery, seeds and threshold. Keep gallery fixed; descriptive two-way query/seed bootstrap uses 2,000 replicates and seed 314159, with degenerate/undefined replicates reported. It does not turn dependent pairs into independent field samples. No p-value, recognition accuracy or semantic relevance claim.

Require a complete fresh run, independent validation and comparison of decompressed scientific arrays plus decision/counter summaries before publication. Compression/container bytes and descriptive elapsed times can be reported separately. No model inference or GPU/MPS work; use a single CPU numerical thread and bounded query blocks while the separate Mert run remains active.

## Application and publication

Build Angle Budget as a concise saved-evidence query-review tool: show actual findings, a useful query/pair and a finite animated prefix trace first. Allow inspection of exact feature coordinates, prefix evidence, strong controls, unresolved/failure queues and separate operation counts. Coordinate order is unspecified in ISOLET, so do not invent physical-frequency labels or audio. Hypothetical cost weights are clearly separate from measured execution. Notes/export are local and source-bound. Preserve errors, negative trade-offs, citations and manual QA gaps. Publish a curated repository and verified hosted assets; no outreach or Gmail.
