# Changes after the protocol was locked

The protocol was locked on 2026-12-23, before any recogniser was run on the main set. The primary analysis was run once, on 2026-12-24, with the locked code and settings.

| Date (UTC) | Change | Reason |
|---|---|---|
| 2026-12-24 | Added one exploratory check (`isolated_matches` in `src/whose_um/explore.py`): the pooled miss rate of S2 if a kept filled pause also needs a matching word right before or after it. | Written after the results were seen. S2 invented more filled pauses for L2 speakers, and some of these could match a real one by chance. It does not replace any planned result. |
| 2026-12-24 | Added `losses_by_type` to the same file: the use of "um" and "uh" per 100 words, and the planned loss split for each word separately. | Written while revising the draft, after the results were seen. The planned split adds the two words up, which hides that almost all of the extra use by L2 speakers is "uh". |
| 2026-12-24 | Added `invented_per_100_words_without_loops`: the planned rate of extra filled pauses in S2, without segments where it repeats a phrase over and over. | Same time. It shows how much of the L2 to N1 difference in extra filled pauses comes from such segments. |
| 2026-12-24 | Added `src/whose_um/groupings.py`: H1 for all four systems without the two South African speakers, and with N1 and N2 together as one native group. | Written after the results were seen, to check how much depends on the grouping. For S2 the reading does not change. For S1 both intervals exclude zero, but the locked reading of S1 stays "inconclusive". |

Not deviations, but worth knowing:

- **H2 was not run.** The protocol made it exploratory and optional. Nothing is claimed about vowel quality.
- **The gender comparison** covers speakers recorded as female or male. One speaker with another entry is not in it.
- **The last notebook cell was started twice**, because the browser tab was closed before its output was saved. All segments were already finished, so the second start transcribed nothing.
- **A closely related study was found after the results.** The literature search was repeated on 2026-12-24, after the analysis. It found the released tables of a preregistered study that compares native and non-native speakers in AMI with the same four models (doi:10.5281/zenodo.24483975). The paper discusses it. No analysis here was changed because of it.
