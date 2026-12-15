# Source reading: similarity estimation

Moses S. Charikar, *Similarity Estimation Techniques from Rounding Algorithms*, STOC 2002. Historical research source, not a claim about the author's newest work or present advising availability. Current Stanford faculty role is separately verified against the official department profile.

## Coverage and acquisition

The Princeton course-archive PDF has nine pages, 158,779 bytes and SHA-256 dd3765476e0f14f515d4fd818ec44d38667798b8947c1d5c3a0f795313c8c8ad. All 620 LF-delimited layout-extracted text lines were read in ranges 1–250, 251–500 and 501–620, including proofs, conclusion and references. Native Chrome review inspected the title page, section 3's hash/collision equations on page 5 and the sole numbered figure (Figure 1) on page 7. No claim that every rendered page was visually inspected. The PDF and extracted text remain private, not redistributed.

Section 2 discusses when exact collision-probability representations can exist. Section 3 uses independent Gaussian random hyperplanes, with bit 1 when the dot product is nonnegative. Collision probability is 1 minus angle/pi; cosine is recovered through the corresponding trigonometric transform, not by equating collision frequency with cosine. Undefined zero-vector angles need an explicit application contract.

The remainder covers metric-distribution sketches, a continuous-set view of weighted sets (Figure 1) and a separate permutation-based Hamming-space nearest-neighbor procedure. Those methods were read but are outside the proposed executable scope. A linear scan over binary sketches must not be described as reproducing section 5's sublinear nearest-neighbor structure. The historical distribution-sketch bounds and their assumptions must not be reused as a guarantee for the proposed application.

## Dataset source and coverage

UCI ISOLET: https://archive.ics.uci.edu/dataset/54/isolet, Cole and Fanty (1991), DOI 10.24432/C51G69, CC BY 4.0 as stated by UCI. The official ZIP is 10,072,073 bytes, SHA-256 fe2e0d45f1057d112e051d309070992fc178e7f6922cc7b4e8b2bd310303a053. Acquisition receipt lists every archive member. isolet.names (all feature declarations), isolet.info (through the class distribution) and Index were read to EOF. Both compressed data members were decompressed and every row/column parsed for structural validation: 6,238 gallery rows and 1,559 query rows, 617 features plus one target column, all feature values printed to four decimal places. Counts and original decompressed hashes are in sources/raw-validation.json.

The official train/test split groups speakers separately. This project uses all as-provided feature coordinates without fitting a representation. The target letter labels are not geometric relevance judgments and will not be used to score similarity decisions. The feature order is explicitly unknown in the source metadata, so an interface may display coordinate indices, not invented frequency/physical units or reconstructed audio. No speaker identification or recognition accuracy is studied.

The SIFT corpus was considered before scoring. Its web-host certificate did not match the hostname; validation was not bypassed. The canonical public FTP endpoint opened, but a primary licence page was not verified. No SIFT dataset file is included. ISOLET is selected for its explicit sharing licence, documented split and higher-dimensional signed feature data, before any sketch evaluation.

## Planned extension and limits

Evaluate a standard finite-look concentration-bound stopping rule around the paper's angular sketch, with exact comparison for unresolved pairs. Compare against exact cosine, fixed-length point-estimate sketches and strong fixed-length confidence-plus-exact-fallback controls. Count preprocessing, examined sketch bits and exact comparisons separately; early stopping is not automatically a latency or total-cost improvement. A saved-evidence query-review application will expose the prefix decisions, unresolved pairs and actual failures. This is an operational study of established tools, not a new hash family or confidence theorem.

At the time of source intake, no scored experiment existed. The protocol, complete input matrices and independent checker were subsequently frozen before scoring; the first complete run and independent reconstruction are now saved. See FINDINGS.md for current results and repeat status.
