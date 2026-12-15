# First complete findings

The adaptive rule saves examined sketch bits against the registered fixed 512-bit confidence-plus-exact-fallback control. It also performs more exact comparisons. At the lower threshold it makes more false rejections in aggregate. This is a trade-off, not a measured speedup or a uniformly more accurate method.

On all 9,725,042 ISOLET query/gallery pairs repeated across eight frozen projection seeds:

| Cosine threshold | Adaptive mean bits | Fixed mean bits | Adaptive exact fallback | Fixed exact fallback | Adaptive false rejections | Fixed false rejections |
|---|---:|---:|---:|---:|---:|---:|
| 0.8 | 346.294633 | 512 | 31.235237% | 26.185014% | 125 | 93 |
| 0.9 | 213.591879 | 512 | 7.388685% | 5.438939% | 0 | 0 |

Neither confidence method makes a false approval in this finite corpus. Counts in each threshold row cover 77,800,336 repeated pair/seed evaluations, not that many distinct or independent pairs. There are 2,602,832 repeated positive evaluations at 0.8 and 43,112 at 0.9. The exact all-pair reference has no classification approximation error. All four shorter fixed confidence controls and point-estimate diagnostics remain in `analysis/summary.json`.

The primary paired mean-bit differences, adaptive minus fixed 512, are −165.705367 at 0.8 (descriptive query/seed 95% interval −181.465222 to −145.046112) and −298.408121 at 0.9 (−315.035231 to −278.198619). Extra exact comparisons are +5.050222 percentage points at 0.8 (4.785506 to5.333148) and+1.949746 points at 0.9 (1.736602 to2.176906). At 0.8, the paired correctness comparison has 82 fixes, 114 losses and 77,800,140 ties. At 0.9 it has zero fixes, zero losses and 77,800,336 ties. The lower-threshold false-rejection difference interval includes zero. These resampling summaries hold the gallery fixed; they do not establish independent-pair inference or field risk.

An independent reconstruction checks all 77,800,336 pair/seed streams, every saved prefix, all 249,440 per-query arm/threshold records, decisions, stopping levels and defined counters. The first complete run was saved at 70b7d03 before analysis; independent validation at 651b2b1. A full fresh eight-seed run and its independent reconstruction have passed. All 68 deterministic scientific files match the first run byte for byte; container timestamps and elapsed times are excluded as documented.

The application extends the paper with a source-bound query-review and cost-inspection workflow and a finite-look stopping comparison. The finite-look union budget and exact fallback are standard tools, not a new concentration theorem or hash family. Fewer examined bits cannot be converted into lower latency by assigning arbitrary equal costs to XOR bits and 617-dimensional exact products. Common hash construction and feature norms are separate preprocessing costs.

The working protocol title was Angle Budget. The public product name is Sketch Stop; this avoids an existing repository name. Scientific inputs, thresholds and protocol bytes are unchanged.
