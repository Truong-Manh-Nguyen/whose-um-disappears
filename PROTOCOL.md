# Protocol: whose "um" disappears?

**Status: LOCKED on 2026-12-23 (UTC), after approval by the author.** The SHA-256 of this file is recorded in `configs/protocol.sha256`, and the code refuses to run any recogniser on the main set unless it matches. At the time of locking, no recogniser had been run on the main set and no recogniser result split by speaker group had been computed or seen.

## 1. Question

For the same filled pause ("um" or "uh"), do speech recognisers miss it more often when the speaker is not a native English speaker? No direction is expected, so all tests are two-sided.

- **A.** Filled pauses carry the sounds of the first language, so recognisers miss them at different rates.
- **B.** Recognisers miss everyone's filled pauses at the same rate. L2 speakers lose more only because they produce more.

## 2. Data

EdAcc, `edinburghcstr/edacc`, revision `d9ae7bd344f0562b766ec93ee5ce8f2f9568ce66`. Groups come from the `l1` column (`configs/data.yaml`):

- **N1**: English varieties from the UK, US, Ireland and South Africa.
- **N2**: English varieties from Jamaica, Nigeria, India, Kenya and Ghana.
- **L2**: every other first language.

N1 and N2 are technical labels, not ranks. The pilot set is 10 conversations (20 speakers), drawn with seed 20261223. The main set is the other 51 conversations: 25 N1, 15 N2 and 62 L2 speakers. Rows marked `IGNORE_TIME_SEGMENT_IN_SCORING` are left out. No other segment or speaker is excluded from the primary analysis.

A reference filled pause is `UM` ("um"), or `UH` or `UHH` ("uh"), unless "uh" is followed by `HUH` or `OH`. `MM`, `HMM`, `AH` and `EH` do not count.

## 3. Recognisers

Models, revisions and settings are in `configs/systems.yaml`; package versions are in `requirements.lock`. Raw output is scored.

| Code | System | Filled pauses kept in the pilot (20 speakers, pooled) |
|---|---|---|
| S1 | Whisper large-v3 | 9.6% |
| **S2, primary** | Whisper large-v3 with a prompt containing "um" and "uh" | 73.9% |
| S3 | CrisperWhisper 2.0 large, verbatim | 87.4% |
| S4 | wav2vec 2.0 fine-tuned on Switchboard | 73.4% |

The primary system is the first in the order S1, S2, S4, S3 that kept 10% to 90% of filled pauses in the pilot. This rule was fixed before the pilot. S1 fell short by 4 of 1,109 filled pauses. The rule was not changed.

Known weakness of S2: it repeats a phrase over and over in some segments (8 of 2,366 in the pilot), and in segments over 30 seconds each window is conditioned on its own earlier output.

## 4. Scoring

Both texts are lower-cased, stripped of punctuation, and given one form for numbers and contractions (`src/whose_um/normalise.py`). In recogniser output, um, umm, uhm, erm and `[um]` are "um"; uh, uhh, er and `[uh]` are "uh"; longer spellings of these count too.

Words are aligned by minimum edit distance. Ties go to the alignment that pairs most filled pauses with filled pauses. A filled pause is **kept** if it is paired with any "um" or "uh", and **missed** if it is deleted or paired with another word.

## 5. Hypotheses

| | Claim tested | Role |
|---|---|---|
| **H1** | Miss rates differ between L2 and N1 | Primary, the only one |
| **H3** | The L2 to N1 gap for "um" and "uh" differs from the gap for "a" and "the" | Secondary |
| **H4** | Miss rates differ between N2 and N1 | Secondary |
| **H2** | Within a group, filled pauses whose vowel lies further from the N1 mean are missed more often | Exploratory, only if time allows |

## 6. Estimates

**H1, on S2.**

1. Miss rate per speaker, separately for "um" and "uh".
2. Group mean with weight n / (1 + (n − 1) × 0.15) for a speaker with n tokens.
3. Difference L2 minus N1 for each type.
4. The estimate is the plain mean of the two differences.
5. Standard error from 2,000 bootstrap draws of whole conversations. The interval is the estimate ± t × standard error, with degrees of freedom equal to the number of conversations containing the rarer group, minus one (16 for H1).

The t interval replaces the percentile interval of the first plan. In simulations on the real speaker layout with made-up misses, it covered the true value 95% of the time, against 93% for the percentile interval.

**H3** uses the same steps on the log-odds scale, because "a" and "the" have a different base miss rate. The gaps for "a" and "the" are also reported separately. **H4** uses the same steps as H1 with N2 in place of L2. The p-values of H3 and H4 are Holm-adjusted; H1 is tested at 0.05.

**Reason B.** Filled pauses lost per 100 words are reported for each group, and the L2 to N1 gap is split into a part from producing more and a part from a higher miss rate.

## 7. Reading H1

| Result | May be written | May not be written |
|---|---|---|
| 95% interval above 0 | L2 filled pauses were missed more often, consistent with A | "Because of pronunciation" |
| 95% interval below 0 | N1 filled pauses were missed more often; neither A nor B explains this | |
| Interval contains 0 and all conditions below hold | We can rule out an average difference larger than 10 percentage points; this leans towards B | "There is no difference" |
| Anything else | Inconclusive | "The groups are the same" |

Conditions for the third row: the 90% interval lies within ±10 points; the mean miss rate of each group is between 20% and 80%; and the differences for "um" and for "uh" are each within ±10 points.

The third row may be out of reach. If the groups truly do not differ, simulations give a 70% chance of meeting the interval condition when speakers vary little, 28% when they vary moderately, and 8% when they vary a lot.

If H4 is not significant, the text must not say that N1 and N2 are the same.

**Scope of the claim.** H1 on S2 supports a statement about prompted Whisper. A statement about speech recognisers in general requires that S2 and S4 both have 95% intervals on the same side of 0. S1, S3 and S4 are reported in full whatever they show.

## 8. Robustness checks for H1

None of these replaces the primary result. All are reported.

- Segments under 30 seconds only.
- Segments without `<OVERLAP>`.
- Speakers with at least 5 of each type.
- "um" and "uh" pooled into one type. Within a conversation the two speakers' shares of "um" correlate at about 0.45 after group means are removed, so the label may partly reflect the transcriber.
- Two treatments of segments with repetition loops (a phrase of up to 8 words at least 6 times in a row, absent from the reference): dropped, and with every filled pause counted as missed.
- H1 on the log-odds scale.
- Logistic mixed model with speaker and conversation intercepts (`lme4`).
- Mean gap within the conversations that pair an L2 and an N1 speaker. Descriptive only.

For every group and system the report also gives: "um" and "uh" swaps, deletions and replacements, invented filled pauses per 100 words, the share of output filled pauses that match the reference, segments with loops, and word error rate without filled pauses.

## 9. Check of the reference transcripts

One listener (the author) counted "um" and "uh" in 102 clips of 1 to 10 seconds from the main set, 34 per group, without seeing the transcript, group or recogniser output. The listener hears the accent, so blinding to group is incomplete.

| | N1 | N2 | L2 |
|---|---|---|---|
| Clips with a filled pause in the transcript | 20 | 20 | 20 |
| ... in which the listener heard one | 9 | 11 | 8 |
| Clips without one in the transcript | 14 | 14 | 14 |
| ... in which the listener heard one | 0 | 1 | 1 |

**What it shows.** No sign that the transcripts leave out filled pauses more often in one group.

**What it does not show.** The listener heard a filled pause in only 28 of the 60 clips whose transcript has one. In the pilot, at least one of S2, S3 and S4 also produced 994 of 1,109 transcribed filled pauses (90%), so most of these marks are probably real and the listener missed them. The check is therefore weak, and it does not validate the transcripts. The listener also wrote "uh" for 10 of the 12 single "um" that they heard, one more reason for the pooled check in section 8.

**Worst case.** The 95% upper limits on clips with an unmarked pause, scaled to all clips of 1 to 10 seconds in the group and divided by the listener's detection rate (28/60), allow up to 0.62 unmarked filled pauses per marked one in N1 and 0.42 in L2, at one per clip. H1 is recomputed twice, with all of these missed by the recogniser: once with them only in N1, once only in L2. These are extreme bounds and are expected to be wide.

**Tipping point.** If H1 is significant, the report gives the smallest number of unmarked and missed filled pauses per marked one, all in the group with the lower miss rate, that would bring the interval, and the estimate, to 0.

Neither calculation replaces the primary result. If a more reliable listener repeats the check later, the result is reported beside this one.

## 10. Exploratory

L2 speakers with a US or British accent label (10), Vietnamese speakers (8), gender, and H2. No firm conclusions are drawn from these.

## 11. Limits known in advance

This is an observational study: it cannot show that accent causes misses. Recording quality, speaking style and topic also differ between speakers. The N1 speakers come from only 17 conversations.

## 12. Changes

The main analysis is run once. Every later change goes into `DEVIATIONS.md` with its reason and time.
