# Whose "um" disappears?

> For the same filled pause ("um" or "uh"), do speech recognisers miss it more often when the speaker is not a native English speaker?

**For Whisper with a prompt, I found no sign of this on the EdAcc corpus. Measured against the transcripts, the average gap met the criterion set in advance for a gap smaller than 10 points. Gaps of several points remain possible.** It missed 24.0% of filled pauses from second-language (L2) speakers and 24.3% from speakers of UK, US, Irish and South African English. L2 speakers still lost about twice as many per 100 words, mostly because they said "uh" more often, and this system misses "uh" more often than "um". The result does not extend to speech recognisers in general, and on another corpus the same models did miss more from non-native speakers (see Limits).

Paper (preprint, not peer reviewed): [paper/paper.pdf](paper/paper.pdf). Vietnamese translation: [paper/vi/paper_vi.pdf](paper/vi/paper_vi.pdf)

## Why this question

"Um" can show that a speaker is undecided, or is looking for a word, sometimes in a second language. Speech recognisers often drop it. If they drop it more often for some speakers, a voice assistant that relies on hesitation may serve those speakers worse.

Two explanations lead to different answers. **A:** filled pauses carry the sounds of the first language, so recognisers miss them at different rates. **B:** recognisers miss everyone's at the same rate, and L2 speakers lose more only because they produce more.

## Result

The main set has 102 speakers and 8,323 filled pauses in unscripted video calls ([EdAcc](https://groups.inf.ed.ac.uk/edacc/)). The protocol was locked before any recogniser was run on it.

No model was trained. Four published recognisers were run on the same audio. The main measure is the miss rate: missed filled pauses ÷ filled pauses in the professional transcript, which is 1 − recall. Precision, extra filled pauses and word error rate are in the paper.

| System | N1 missed | L2 missed | L2 minus N1, points (95% interval) | Reading fixed in the protocol |
|---|---|---|---|---|
| **S2, primary:** Whisper large-v3 with a prompt | 24.3% | 24.0% | **−0.3 (−7.0 to 6.4)** | Any difference is smaller than 10 points |
| S1: Whisper large-v3 | 87.7% | 93.6% | +5.9 (−0.1 to 11.8) | Inconclusive |
| S3: CrisperWhisper 2.0 | 13.6% | 12.3% | −1.3 (−6.1 to 3.5) | Inconclusive |
| S4: wav2vec 2.0, Switchboard | 31.1% | 26.7% | −4.5 (−15.7 to 6.8) | Inconclusive |

N1: English varieties from the UK, US, Ireland and South Africa (25 speakers). L2: any first language other than English (62 speakers). A third group, N2, has 15 speakers of English varieties from Jamaica, Nigeria, India, Kenya and Ghana. With S2 its miss rate was 27.6%, and the comparison with N1 was inconclusive.

With S2, L2 speakers lost 0.99 filled pauses per 100 words and N1 speakers 0.44. The excess of 0.55 splits into 0.63 from using more filled pauses and −0.08 from the miss rate. Looking at the two words separately, a check added after the results, almost all of the 0.63 comes from "uh": L2 speakers said "uh" 2.8 times per 100 words against 0.9. They said "um" about as often as N1 speakers. If the two words are pooled, the gap in the miss rate is +4.5 points (−1.1 to 10.1).

S2 also wrote more filled pauses that are not in the transcript for L2 speakers: 2.4 per 100 words against 0.8 for N1. Results for every system and check are in Appendix A of the paper.

![Difference in miss rate between L2 and N1 speakers for four systems](paper/figures/gaps.png)

## Limits

- **Another corpus points the other way.** A preregistered study ran the same four models on AMI meetings and released its [tables](https://zenodo.org/records/24483975) in November 2026. For filled pauses of the same type, Whisper with a different prompt kept 7.5 points fewer from non-native speakers (95% interval 2.4 to 12.2). I found it after my analysis was finished. Section 4 of the paper compares the two.
- **One system.** The main result concerns Whisper with one particular prompt.
- **A wide margin.** 10 points is about 40% of the miss rate, and the margin was a judgement made before the main run.
- **Default Whisper leans the other way.** S1 kept 6.4% of L2 filled pauses and 12.3% of N1's. The interval for the main estimate just includes zero, but three of its eight robustness checks do not.
- **The transcripts may be incomplete.** The listening check found no sign of a difference between groups, but it was weak: the listener heard a filled pause in only 28 of 60 clips whose transcript has one, and nothing shows which of the two was wrong in the others. In the extreme cases that it cannot exclude, the gap for S2 could be anywhere from −29 to +22 points.
- **Observational data.** Recording quality, topic and speaking style also differ between speakers.

## What is in the repository

| Path | Contents |
|---|---|
| `PROTOCOL.md`, `configs/protocol.sha256` | Locked protocol and its hash |
| `DEVIATIONS.md` | Everything changed after the lock |
| `configs/` | Speaker groups, pilot conversations, model revisions and settings |
| `src/whose_um/` | Data checks, recognisers, alignment, statistics, figures |
| `tests/` | Tests on made-up data, and a check of the paper's numbers against `results/` |
| `notebooks/` | The Colab notebook used for the main run |
| `results/` | Aggregate results only |
| `paper/` | Paper, references and figures; `paper/vi/` has the Vietnamese translation |

Audio, listening clips, segment-level transcripts, recogniser output and model weights are not included.

## Reproducing

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r requirements.lock && uv pip install --no-deps -e .
python -m pytest
python -m whose_um.download data/edacc         # about 7 GB
python -m whose_um.check_counts data/edacc     # must end with ALL COUNTS MATCH
python -m whose_um.check_audio data/edacc
for s in S1 S2 S3 S4; do python -m whose_um.run_asr $s --subset pilot; done
python -m whose_um.pilot                       # pooled results, picks the primary system
for s in S1 S2 S3 S4; do python -m whose_um.run_asr $s --subset main; done
python -m whose_um.analyse --margin 0.10       # results/main.json
python -m whose_um.explore                     # results/exploratory.json
python -m whose_um.groupings                   # results/groupings.json
python -m whose_um.figures && typst compile --root . paper/paper.typ
```

The recognisers need a GPU. On a Colab T4 the main set took about 8 hours. The mixed-model check needs R with `lme4`. `typst` is the [Typst](https://typst.app) command-line tool.

## Use of AI tools

The author proposed the research direction, chose the question, set the speaker groups and approved the protocol. The author also listened to 102 short clips, without seeing the transcript or the speaker's group, to check the reference transcripts. H2 to H4, the 10-point margin and the wording of the question were suggested by AI tools and accepted by the author. At the author's request, Claude (Anthropic) made the remaining design choices, wrote the code, ran the models and the analysis, and drafted and revised the paper and this page. Other AI tools were used for feedback on the design and on drafts.

## Licences

The code is released under the MIT licence. EdAcc is licensed under CC BY-SA. CrisperWhisper 2.0 weights are licensed for non-commercial research only. Neither is redistributed here.
