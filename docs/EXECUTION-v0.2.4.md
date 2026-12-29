# v0.2.4 execution ledger

PR 1 integrated bd280fc and 4aea9d5 (including 3c2902b) in ecd962c.
The merge tree matched the PR exactly. Local check.sh, java.sh and workflow.py
exited 0. PR run 52579967585 had a cancelled ARM Mac job and was retried.
Main run 52583402205 began on the merge. The subsequent branding checkpoint
pins six actions and allows a version-specific main push to tag only after
all nine files pass integrity. The separate tag workflow rechecks all files.
Next validate real inference and harden ordinary generation.

The optional v0.2.3 publication was blocked by automatic review. Its files
remain historical. Only the exact v0.2.4 publication message on main can
initiate the new tag job, and only after the integrity gate passes.
