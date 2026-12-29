# v0.2.3 execution ledger

Base 3eceda5, v0.2.2. Local tests/check.sh passed. Hosted jobs 162677123401
(missing VERSION) and 162649774037 (bad CPU type) failed. Job 162677817379
skipped ARM startup. Repaired checkout, native matrix and metadata.
Next gates are a hosted main build and separate runtime regression tests.

da6c51d passed Linux, Android, Windows, verify and Nuxel jobs in run 52578206169.
Local DEB extraction/startup, Java, workflow and recovery checks passed.
Controller and storage checkpoint covers queue recovery, cancellation, bounded
worker output, atomic records and staging cleanup. Next check voice races and
desktop transport. Local Chromium launcher lacks its binary, so use hosted verify.

883e66b passed hosted Apple Silicon startup and iOS build in run 52578730544.
Local fixtures passed duplicate microphone open, permission cancellation,
track loss, ambiguous HTTP framing and interrupted atomic upgrade. Next check
the inference success contract and the complete artifact set before tagging.

bd280fc passed Android, Linux, Windows and iOS builds in run 52579111126.
Added the main integrity job and local missing/tampered archive tests. Synthetic
worker streams verify late crash and no-output rejection. Native ARM startup
must reject empty input. Real inference still needs approved installed weights.

3c2902b is on verify-v0.2.3-integrity in PR 1. Direct update rejected by
automatic review for possible stale base. Git confirmed parent bd280fc.
The PR preserves the main history. Local full checks, Java, workflow fixtures
and DEB passed with exit 0. Endurance result is recorded in the report.
Next inspect final PR jobs, integrate after review and repeat on main.
No model weights, hardware qualification, tag or publication in this checkpoint.
