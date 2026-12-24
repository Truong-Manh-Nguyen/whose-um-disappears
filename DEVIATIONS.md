# Changes after the protocol was locked

The protocol was locked on 2026-12-23, before any recogniser was run on the main set. The primary analysis was run once, on 2026-12-24, with the locked code and settings.

| Date (UTC) | Change | Reason |
|---|---|---|
| 2026-12-24 | Added one exploratory check (`isolated_matches` in `src/whose_um/explore.py`): the pooled miss rate of S2 if a kept filled pause also needs a matching word right before or after it. | Written after the results were seen. S2 invented more filled pauses for L2 speakers, and some of these could match a real one by chance. It does not replace any planned result. |

Not deviations, but worth knowing:

- **H2 was not run.** The protocol made it exploratory and optional. Nothing is claimed about vowel quality.
- **The gender comparison** covers speakers recorded as female or male. One speaker with another entry is not in it.
- **The last notebook cell was started twice**, because the browser tab was closed before its output was saved. All segments were already finished, so the second start transcribed nothing.
