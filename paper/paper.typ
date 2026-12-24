// Build from the repository root: typst compile --root . paper/paper.typ   (figures come from python -m whose_um.figures)
#set document(title: "Whose “um” disappears?", author: "Truong Manh Nguyen")
#set page(paper: "a4", margin: (x: 1.9cm, top: 1.9cm, bottom: 1.8cm), columns: 2, numbering: "1")
#set text(font: "Libertinus Serif", size: 10pt, lang: "en", region: "GB")
#set par(justify: true, leading: 0.56em, spacing: 0.75em)
#show heading.where(level: 1): it => block(above: 1.1em, below: 0.55em, text(size: 11pt, weight: "bold", it.body))
#show figure.caption: set text(size: 8.8pt)
#show figure.caption: set align(left)
#show link: set text(fill: rgb("#1f5fae"))
#set table(stroke: none, inset: (x: 4pt, y: 2.6pt))
#show table: set par(justify: false)
#let rule = table.hline(stroke: 0.6pt)

#let main = json("../results/main.json").systems
#let extra = json("../results/exploratory.json")
#let regrouped = json("../results/groupings.json").systems
#let counts = json("../results/data_counts.json").main.groups
#let num(x, digits: 1, sign: false) = {
  let s = str(calc.round(calc.abs(x), digits: digits))
  if digits > 0 {
    if not s.contains(".") { s += "." }
    while s.split(".").at(1).len() < digits { s += "0" }
  }
  if x < 0 { "−" + s } else if sign { "+" + s } else { s }
}
#let pct(x) = num(100 * x)
#let thousands(n) = if n < 1000 { str(n) } else { str(calc.quo(n, 1000)) + "," + ("00" + str(calc.rem(n, 1000))).slice(-3) }
#let points(d) = [#num(100 * d.estimate, sign: true) (#num(100 * d.low95), #num(100 * d.high95))]
#let odds(d) = [#num(d.estimate, digits: 2, sign: true) (#num(d.low95, digits: 2), #num(d.high95, digits: 2))]
#let systems = ("S1", "S2", "S3", "S4")

#place(top + center, scope: "parent", float: true, clearance: 1.2em)[
  #align(center)[
    #text(size: 17pt, weight: "bold")[Whose “um” disappears?] \
    #v(0.1em)
    #text(size: 12pt)[Filled pauses, second-language English and four speech recognisers] \
    #v(0.3em)
    Truong Manh Nguyen \
    #text(size: 9pt, fill: rgb("#a33"))[Preprint, 24 December 2026. Not peer reviewed.]
  ]
  #v(0.4em)
  #pad(x: 1.2cm)[
    #set text(size: 9.5pt)
    *Abstract.* Speech recognisers often drop “um” and “uh”, which can signal that a speaker is hesitating. If they drop more of them for some speakers than for others, a system that relies on hesitation may serve those speakers worse. I compared how often four published recognisers miss “um” and “uh” from speakers whose first language is not English and from speakers of UK, US, Irish and South African English. The reference transcripts of the main set, 51 video calls from the EdAcc corpus with 102 speakers, mark 8,323 filled pauses. The protocol was locked before any recogniser was run on these calls. The primary system, Whisper large-v3 with a prompt containing “um” and “uh”, missed 24.0% of filled pauses from second-language (L2) speakers and 24.3% from the other group. With the two words weighted equally, the average gap was close to zero (difference −0.3 points, 95% interval −7.0 to 6.4, L2 minus the other group) and met the criterion set in advance for a gap smaller than 10 points. Gaps of several points remain possible. L2 speakers still lost more filled pauses per 100 words, 0.99 against 0.44, mostly because they said “uh” about three times as often, and the system misses “uh” about twice as often as “um”. The other three systems met neither the criterion for a gap nor the one for a small gap. Tables released with another study show that the same models did keep fewer filled pauses of the same type from non-native speakers in recorded meetings. My result therefore describes one prompted system on one corpus, measured against transcripts that I could check only weakly.
  ]
]

= 1. Question

A filled pause such as “um” or “uh” is often treated as noise. For a dialogue system it can be information: the speaker may be undecided, or may be looking for a word, perhaps in a second language. In one recent study, removing “um”, “uh” and “erm” from transcripts made dialogue acts harder to classify in a meeting corpus, but had almost no effect in a call-centre corpus @onyekwelu2026.

Whisper, a widely used recogniser, removes most filled pauses. In a study of non-native speakers it wrote only 2.5% as many “um” and “uh” as were spoken, and 40.8% when it was given a prompt @mcguire2025. In another, with speakers from India, Indonesia and Latin America, it kept 1.6% to 7.1% of a set that also included “ah” @husain2026. Neither study compared these speakers with native speakers on filled pauses. Such comparisons matter because recognisers have been found to serve groups unequally. Error rates of commercial systems were almost twice as high for Black as for white speakers in the US @koenecke2020, and gender gaps change direction across languages and models @attanasio2024. One study that does compare native and non-native speakers on filled pauses released its result tables a month before this paper @dang2026. I found it after my analysis was finished and discuss it in Section 4.

This paper asks one question. *For the same filled pause, “um” or “uh”, do speech recognisers miss it more often when the speaker is not a native English speaker?* Before seeing any result, I set out two reasons why L2 speakers might lose more.

- *A.* Filled pauses carry the sounds of the first language, so recognisers miss them at different rates.
- *B.* Recognisers miss everyone’s filled pauses at the same rate. L2 speakers lose more only because they produce more.

In practice, different miss rates and different use can both contribute. The study can separate the two, but it cannot show why miss rates differ if they do. I had no expected direction, so the tests for a difference are two-sided.

= 2. Data and method

*Speakers.* EdAcc contains almost 40 hours of video calls between friends, with speakers of many English varieties @sanabria2023. Professional transcribers wrote down the speech, including hesitations. The corpus records one first language or variety per speaker. I first separated speakers of a variety of English from all others (*L2*), and then split the first set: *N1*, from the UK, US, Ireland and South Africa, and *N2*, from Jamaica, Nigeria, India, Kenya and Ghana. The main comparison is L2 with N1. N2 is compared with N1 separately, which keeps a gap between native varieties visible. Ten of the 61 conversations, drawn at random, served as a pilot. The other 51 form the main set, with 25 N1, 15 N2 and 62 L2 speakers. Their most common first languages are Vietnamese (8), Spanish (8) and Bulgarian (5).

#place(top + center, scope: "parent", float: true)[
  #set text(size: 9.2pt)
  #figure(
  table(
    columns: (auto, 1.15fr, 1.25fr, 1.45fr), align: left,
    rule,
    [], [Model], [Type], [Why it is included],
    table.hline(stroke: 0.3pt),
    [S1], [Whisper large-v3 @radford2023], [Transformer encoder-decoder, writes text token by token], [Widely used; tends to leave filled pauses out],
    [*S2, primary*], [Whisper large-v3 with a prompt], [Same model and weights as S1], [The prompt contains “um” and “uh”, so the model writes more of them],
    [S3], [CrisperWhisper 2.0 large, verbatim mode @wagner2026], [Whisper-type model trained further], [Made to write every word as spoken, including fillers],
    [S4], [wav2vec 2.0 large, Switchboard version @hsu2021], [Transformer encoder with a CTC output layer, writes characters], [Different design; fine-tuned on 300 hours of telephone calls],
    rule,
  ),
  caption: [The four recognisers. All are published models, used as they are.],
) <models>
]

*Recognisers.* I ran four published recognisers on the same audio and compared what they wrote (@models). None was trained or adapted for this study. S2 uses the prompt “Um, so, uh, I was, um, thinking about it, and, uh, I’m not sure.” Repeating the prompt in every 30-second window also made the model condition on its own earlier output, so S2 differs from S1 in two ways. S1, S2 and S4 used greedy decoding, S3 the default settings of its software, and S1 to S3 were told that the language is English.

*Primary system.* All four systems are reported. One was chosen in advance to answer the question, so that I could not pick a system after seeing its result. The rule was to take the first in the order S1, S2, S4, S3 that kept between 10% and 90% of filled pauses in the pilot. A system that drops or keeps almost everything leaves little room to see a difference. S1 kept 107 of 1,109 (9.6%), four too few, so S2 became the primary system. Had S1 reached 10%, the main result of this paper would have been inconclusive.

*Scoring.* The professional transcript is treated as the correct answer. The recognisers transcribed each segment of the corpus separately, and each output was aligned with the transcript word by word, with as few edits as possible. A filled pause is _kept_ if it is paired with any “um” or “uh”, and _missed_ if it is deleted or paired with another word. Spellings such as “umm”, “erm” and “er” count; “mm” and “hmm” do not. @measures defines the measures. The question is about filled pauses, so the miss rate is the main one. Word error rate would hide them, because they are only a few words in every hundred.

#figure(
  table(
    columns: (auto, 1fr), align: left,
    rule,
    [Measure], [Definition],
    table.hline(stroke: 0.3pt),
    [*Miss rate* (main)], [missed ÷ filled pauses in the transcript, which is 1 − recall],
    [Precision], [matched ÷ filled pauses in the output],
    [Extra output], [unmatched filled pauses in the output, per 100 words],
    [Word error rate], [wrong, missing and added words ÷ words in the transcript, with filled pauses removed],
    rule,
  ),
  caption: [How the output is scored. Lower is better, except for precision.],
) <measures>

*Main test (H1).* L2 speakers use relatively more “uh”, and recognisers may treat the two words differently. I therefore computed the L2 minus N1 difference in mean miss rate for each word and took the plain average of the two. A speaker with _n_ filled pauses has weight _n_ / (1 + 0.15 (_n_ − 1)), so that talkative speakers count more, but not in proportion. Standard errors come from 2,000 bootstrap draws of whole conversations. Intervals use a t distribution with 16 degrees of freedom, because N1 speakers sit in only 17 conversations. Appendix B gives the details. Two secondary tests, adjusted together with Holm’s method, ask whether the gap differs from the gap for “a” and “the” (H3) and whether N2 differs from N1 (H4). A test of vowel quality (H2) was optional and was not run.

*Reading the result.* If the 95% interval for H1 lies entirely above or below zero, one group was missed more often. The gap may be called smaller than 10 points if three conditions hold: its 90% interval lies within ±10, which corresponds to two one-sided tests at 5%; both groups’ miss rates are between 20% and 80%; and the estimates for “um” and “uh” are each within ±10. Anything else is inconclusive.

*Locked protocol.* The groups, tests, primary system, margin and the wording allowed for each outcome were fixed before any recogniser was run on the main set. The 10-point margin is a judgement and was not taken from a downstream task. It is wide: a group at the edge of it would lose about 34 instead of 24 of every 100 filled pauses. Whether that is acceptable depends on the application.

= 3. Results

#place(top + center, scope: "parent", float: true)[
  #figure(image("figures/gaps.pdf", width: 82%), caption: [Difference in miss rate between L2 and N1 speakers. Points to the right of zero mean that L2 filled pauses were missed more often. The grey band is the ±10-point margin. It applies only if both groups’ miss rates lie between 20% and 80%, which rules out S1 and S3.]) <gaps>
]

*Primary result.* S2 missed 24.0% of filled pauses from L2 speakers and 24.3% from N1 speakers (@rates). The difference was −0.3 points (95% interval −7.0 to 6.4; 90% interval −5.9 to 5.2; p = 0.92). The gap was +2.2 points for “um” and −2.9 for “uh”. All three conditions hold, so against these transcripts the average gap can be called smaller than 10 points. Under the protocol this leans towards explanation B. It does not show that the two rates are equal, because gaps of 6 points in either direction remain possible. Nor does it settle each word separately: for “uh” alone, where the 90% interval reaches −11.0, a gap of 10 points cannot be ruled out.

#figure(
  table(
    columns: 5, align: (left, right, right, right, left),
    rule,
    [], [N1], [N2], [L2], [Reading of H1],
    table.hline(stroke: 0.3pt),
    [*S2, primary*], [24.3], [27.6], [24.0], [below 10 points],
    [“um” only], [15.0], [16.9], [17.2], [],
    [“uh” only], [33.6], [38.4], [30.7], [],
    [S1], [87.7], [90.9], [93.6], [inconclusive],
    [S3], [13.6], [15.3], [12.3], [inconclusive],
    [S4], [31.1], [28.4], [26.7], [inconclusive],
    rule,
  ),
  caption: [Filled pauses missed, in %. Each system’s row is the mean of the weighted rates for “um” and “uh”.],
) <rates>

*Why L2 speakers still lose more.* S2 lost 0.99 filled pauses per 100 words for L2 and 0.44 for N1 (@losses), an excess of 0.55 (95% interval 0.22 to 0.88). Splitting it for each word into use and miss rate gives 0.63 from using more filled pauses and −0.08 (−0.28 to 0.13) from the miss rate. After seeing the results, I looked at the two words separately. The use of “um” was similar: 1.2 per 100 words for L2 and 1.1 for N1. The use of “uh” was not: 2.8 against 0.9. Lost “uh” makes up 0.54 of the 0.55, and greater use of “uh” alone accounts for 0.61 of the 0.63. L2 speakers therefore lose more partly because they produce more, and partly because what they produce more of is the word that S2 misses more often.

#place(bottom + center, scope: "parent", float: true)[
  #figure(image("figures/losses.pdf", width: 82%), caption: [Filled pauses lost by the primary system (S2), with 95% intervals. Left: losses per 100 words. Right: the L2 excess over N1, split into its parts. The split between “uh” and “um” was added after the results were seen.]) <losses>
]

This is also why the gap depends on how the two words are combined. Weighted equally, they give −0.3 points. If “um” and “uh” are pooled before speakers are weighted, the gap is +4.5 points (−1.1 to 10.1), and if every filled pause counts the same, it is +1.8. The last two mix the miss rate with the choice of word.

*Filled pauses that are not in the transcript.* S2 wrote 2.4 filled pauses per 100 words with no counterpart in the transcript for L2 speakers and 0.8 for N1, so its precision was 56% and 65%. Many come from segments where S2 repeats a phrase over and over. Without those segments the rates are 0.8 and 0.4. Some may be real filled pauses that the transcriber left out. For L2 speakers S2 added more filled pauses than it lost, so a simple count of “um” and “uh” in its output would be too high, even though a quarter of the marked ones are missing.

*Other systems.* S3 and S4 also showed no clear difference, but neither can be called small under the protocol. The interval for S3 lies well within ±10, but S3 missed fewer than 20% in both groups, where a gap has little room to appear. The interval for S4 is too wide (@gaps). S1 missed most filled pauses in every group, and the gap was +5.9 points (−0.1 to 11.8; p = 0.053). So close to the ceiling, a small gap in points is a large one in relative terms: S1 kept 6.4% of L2 filled pauses and 12.3% of N1’s. Three of its eight robustness checks exclude zero: pooling “um” and “uh”, the log-odds scale and a mixed model. Under the protocol it is still inconclusive.

*Other words and secondary tests.* S2 recognised the other words of L2 speakers less well: its word error rate without filled pauses was 22.5% for L2, 18.2% for N1 and 26.3% for N2. All four systems also missed “a” and “the” more often for L2 than for N1 speakers. In S2 the gap for “um” and “uh” was smaller than this, by 0.51 on the log-odds scale (95% interval 0.04 to 0.98), but this did not pass the adjustment for two tests (p = 0.074). In S4, which is not the primary system, it did: 0.72 (0.18 to 1.25; p = 0.023). The N2 to N1 difference in S2 was +3.3 points (−6.7 to 13.3), which is inconclusive.

*Robustness.* For S2, all eight checks of H1 kept zero inside the 95% interval, and the 90% interval stayed within ±10 points in all six that are measured in points. Appendix A has the rest.

= 4. Another corpus points the other way

A preregistered study by #cite(<dang2026>, form: "prose") ran the same four models on AMI, a corpus of recorded meetings, with 84 native and 106 non-native speakers. The paper is not public yet. What follows comes from the released tables, where this comparison is marked as exploratory. For filled pauses of the same type, Whisper large-v3 with a different prompt kept 7.5 points fewer from non-native speakers (95% interval 2.4 to 12.2). The gap was 6.1 points (1.4 to 10.9) for CrisperWhisper 2.0 and 7.7 (2.1 to 13.1) for the Switchboard model. Whisper without a prompt kept only 3% of all filled pauses, and the gap was 2.0 (1.0 to 3.0). With stretches of overlapping speech left out, the first three gaps shrink to 5.2 (0.2 to 9.6), 1.8 (−0.8 to 4.6) and 4.4 (0.7 to 8.2).

The two studies count differently. In theirs, an “um” written as “uh” is lost, and “mm” and “mhm” count as filled pauses. The recordings, the native speakers and the prompt differ too. The intervals overlap, so the results do not contradict each other outright, but theirs favour a gap where mine is close to zero. A near-zero gap for prompted Whisper on EdAcc should not be assumed to hold elsewhere.

= 5. What limits the result

*It depends on the transcripts.* I listened to 102 short clips without seeing the transcript or the group. Of the 42 clips without a marked filled pause, I heard one in 2, which gives no sign of a difference between groups. But I also heard one in only 28 of the 60 clips whose transcript has one. In the pilot, at least one of S2, S3 and S4 also wrote 90% of the marked filled pauses. This supports the transcripts to some extent, but recognisers can share errors, and I cannot tell whether the listener or the transcript was wrong in the other 32 clips. If the transcripts lacked as many filled pauses as the check cannot exclude, all missed by S2 and all in one group, the gap could be as low as −29 points or as high as +22. These extremes are far outside the margin. The labels matter too: whether a sound is written “um” or “uh” may partly reflect the transcriber, and the main estimate relies on that distinction.

*It is about one system.* The protocol allows a statement about recognisers in general only if S2 and S4 agree on a clear difference. They do not. The main result concerns Whisper with one particular prompt, which is not how it is usually run. For Whisper as shipped, the S1 estimate is the relevant one, and it leans towards missing more from L2 speakers.

*The groups are a choice.* I set them before any result, but other splits are possible, and first language says nothing about how well someone speaks English. After seeing the results, I repeated the main test without the two South African speakers, and with N1 and N2 together as one native group. For S2 the gap stayed small: −1.1 points (−8.1 to 6.0) and −1.6 (−7.0 to 3.8). For S1 both intervals exclude zero: +6.8 points (0.6 to 13.1) and +4.6 (0.5 to 8.7). These checks were added later, so S1 remains inconclusive under the protocol. 

*Chance matches.* Some extra filled pauses could match a real one by chance. After seeing the results, I counted a kept filled pause as missed if neither neighbouring word matched. The raw miss rate rose from 22.6% to 25.0% for N1 and from 24.5% to 27.9% for L2. This widens the raw gap by one point. The check cannot catch an extra filled pause next to a correct word.

*Observational data.* Recording quality, topic and speaking style also differ between speakers. The study describes what recognisers write relative to a transcript. It did not measure harm to users. In the eight conversations between an L2 and an N1 speaker, the mean gap was +0.9 points.

= 6. Conclusion

Measured against the EdAcc transcripts, a prompted Whisper lost about twice as many filled pauses per 100 words from L2 speakers as from speakers of UK, US, Irish and South African English. The equally weighted average gap in the miss rate was close to zero and met the criterion for a gap smaller than 10 points. Most of the excess came from greater use of “uh”, which this system misses more often than “um”. On another corpus, the same models did miss more filled pauses of the same type from non-native speakers. Anyone who checks a recogniser for this kind of unfairness should therefore report three things for each group and each word: how often it is used, how often it is missed, and how often it is written without being in the transcript. The next step is a replication with Whisper without a prompt, on new speakers and with transcripts checked by more than one trained listener.

#set text(size: 8.8pt)
*Code and data.* The repository holds the code, tests, locked protocol and its hash, deviations and aggregate results. It contains no audio or segment-level transcripts. EdAcc is licensed under CC BY-SA. CrisperWhisper 2.0 is licensed for non-commercial research.

*Use of AI tools.* The author proposed the research direction, chose the question, set the speaker groups and approved the protocol. The author also listened to the 102 clips, without seeing the transcript or the group, to check the reference transcripts. H2 to H4, the 10-point margin and the wording of the question were suggested by AI tools and accepted by the author. At the author’s request, Claude (Anthropic) made the remaining design choices, wrote the code, ran the models and the analysis, and drafted and revised this paper. Other AI tools were used for feedback on the design and on drafts.

#[
  #set par(justify: false, leading: 0.48em, spacing: 0.55em)
  #set text(size: 8pt)
  #bibliography("references.bib", title: text(size: 10.5pt)[References], style: "apa")
]

#pagebreak()
#set page(columns: 1)
#set text(size: 9.5pt)
#set par(justify: false)
#show figure: set block(breakable: false)
#show table: set text(size: 8.6pt)

= Appendix A. All planned results

The protocol asks for these results whatever they show. Rows marked “added later” were not planned. The tables are generated from the result files. Intervals are 95%, and differences are computed before rounding.

#let checks = (
  ("um_and_uh_pooled", [“um” and “uh” pooled]),
  ("segments_under_30_s", [Segments under 30 seconds]),
  ("without_overlap", [Segments without overlapping speech]),
  ("without_repetition_loops", [Segments with repetition loops dropped]),
  ("loops_counted_as_missed", [Filled pauses in such segments counted as missed]),
  ("speakers_with_5_of_each", [Speakers with at least 5 of each word]),
)
#figure(
  table(
    columns: (2fr, 1fr, 1fr, 1fr, 1fr), align: (left, right, right, right, right),
    rule, [], ..systems.map(s => [#s]), table.hline(stroke: 0.3pt),
    [*H1, main estimate (points)*], ..systems.map(s => points(main.at(s).tests.H1)),
    [“um” only], ..systems.map(s => points(main.at(s).h1_by_type.um)),
    [“uh” only], ..systems.map(s => points(main.at(s).h1_by_type.uh)),
    ..checks.map(((key, name)) => (name, ..systems.map(s => points(main.at(s).robustness_H1.at(key))))).flatten(),
    [Conversations between L2 and N1 (8), mean], ..systems.map(s => num(100 * main.at(s).within_mixed_conversations.mean_gap, sign: true)),
    [Added later: without South African speakers (points)], ..systems.map(s => points(regrouped.at(s).without_south_african.gap)),
    [Added later: L2 minus all native speakers (points)], ..systems.map(s => points(regrouped.at(s).all_native_together.gap)),
    table.hline(stroke: 0.3pt),
    [Log-odds scale], ..systems.map(s => odds(main.at(s).robustness_H1.log_odds_scale)),
    [Mixed model, log odds ratio (p)], ..systems.map(s => {
      let m = main.at(s).robustness_H1.mixed_model.groupL2
      [#num(m.log_odds_ratio, digits: 2, sign: true) (#num(m.p, digits: 3))]
    }),
    table.hline(stroke: 0.3pt),
    [*H3, log-odds scale*], ..systems.map(s => odds(main.at(s).tests.H3)),
    [Holm-adjusted p], ..systems.map(s => num(main.at(s).holm_p.H3, digits: 3)),
    [Gap for “a” / “the”, log-odds scale], ..systems.map(s => {
      let g = main.at(s).gap_by_word_log_odds
      [#num(g.a, digits: 2, sign: true) / #num(g.the, digits: 2, sign: true)]
    }),
    [*H4, N2 minus N1 (points)*], ..systems.map(s => points(main.at(s).tests.H4)),
    [Holm-adjusted p], ..systems.map(s => num(main.at(s).holm_p.H4, digits: 3)),
    rule,
  ),
  caption: [Tests and robustness checks. Differences are L2 minus N1 unless stated. Holm’s method is applied within each system.],
)

#let groups = ("N1", "N2", "L2")
#let three(f) = systems.map(s => groups.map(g => f(main.at(s).groups.at(g))).join(" / "))
#let share(o, kind, what) = {
  let n = ("kept", "swapped", "replaced", "deleted").map(k => o.at(kind + "_" + k)).sum()
  num(100 * o.at(kind + "_" + what) / n, digits: 0)
}
#figure(
  table(
    columns: (2fr, 1fr, 1fr, 1fr, 1fr), align: (left, right, right, right, right),
    rule, [N1 / N2 / L2], ..systems.map(s => [#s]), table.hline(stroke: 0.3pt),
    [“um” missed, %], ..three(g => pct(g.miss_rate.um.estimate)),
    [“uh” missed, %], ..three(g => pct(g.miss_rate.uh.estimate)),
    ..("um", "uh").map(k => ("swapped", "replaced", "deleted").map(w => (
      [“#k” #if w == "swapped" [written as “#(if k == "um" { "uh" } else { "um" })”] else if w == "replaced" [replaced by another word] else [deleted], % of all],
      ..three(g => share(g.outcomes, k, w))))).flatten(),
    [Extra filled pauses per 100 words], ..three(g => num(g.invented_per_100_words, digits: 2)),
    [Precision for filled pauses, %], ..three(g => num(100 * g.output_pauses_matched, digits: 0)),
    [Segments with repetition loops], ..three(g => str(g.segments_with_loops)),
    [Word error rate without filled pauses, %], ..three(g => pct(g.wer_without_filled_pauses)),
    rule,
  ),
  caption: [What each system does, by group. The first two rows are weighted means over speakers. The others are pooled over all words in the group.],
)

#let e = extra.planned
#let row(key, first, second) = {
  let r = e.at(key)
  (first, second, [#pct(r.miss_rate.at(0)) / #pct(r.miss_rate.at(1))], points(r.gap))
}
#figure(
  table(
    columns: 4, align: (left, left, right, right), column-gutter: 1em,
    rule, [First group (speakers)], [Second group], [Missed, %], [Difference, points], table.hline(stroke: 0.3pt),
    ..row("L2_with_US_or_British_accent_label_vs_other_L2", [L2, accent labelled US or British (10)], [Other L2 (52)]),
    ..row("L2_without_that_label_vs_N1", [L2 without that label (52)], [N1 (25)]),
    ..row("Vietnamese_vs_other_L2", [L2, Vietnamese (8)], [Other L2 (54)]),
    ..row("women_vs_men_in_N1", [N1, women (11)], [N1, men (13)]),
    ..row("women_vs_men_in_L2", [L2, women (29)], [L2, men (33)]),
    rule,
  ),
  caption: [Exploratory comparisons for S2. Every interval includes zero, and no conclusion is drawn. One N1 speaker with another gender entry is not in the comparison of women and men.],
)

= Appendix B. Details of the method

#figure(
  table(
    columns: 6, align: (left, right, right, right, right, right), column-gutter: 1em,
    rule, [Main set], [Speakers], [Words], [“um”], [“uh”], [Speakers with 5 or more “um” / “uh”], table.hline(stroke: 0.3pt),
    ..groups.map(g => {
      let c = counts.at(g)
      (g, str(c.speakers), thousands(c.words), thousands(c.um), thousands(c.uh), str(c.speakers_5_um) + " / " + str(c.speakers_5_uh))
    }).flatten(),
    rule,
  ),
  caption: [What the reference transcripts of the main set contain. The pilot is not included.],
)

*Speaker weights.* _n_ is the number of times the speaker used the word in question, so “um” and “uh” have separate weights, and a speaker who never used a word does not enter its mean. The constant 0.15 was fixed in the protocol. It stands for the assumed similarity of filled pauses from one speaker: at 0 every filled pause would count the same, at 1 every speaker would.

*Use and miss rate.* For each word, let _u_ be the uses per 100 words and _m_ the share missed, pooled over a group. The loss is _u_ · _m_. The part of the excess due to use is the difference in _u_ times the mean of the two _m_, and the part due to the miss rate is the difference in _m_ times the mean of the two _u_. The parts are added over “um” and “uh”, and nothing is left over. Intervals use the same bootstrap as H1.

*Alignment.* Both texts are lower-cased and stripped of punctuation, and numbers and contractions are given one form. Insertions, deletions and substitutions cost the same. Among alignments of equal cost, the one that pairs most filled pauses with filled pauses is used. An “um” written as “uh”, or the reverse, therefore counts as kept.

*Repetition loops.* A segment has a loop if a phrase of up to eight words occurs at least six times in a row in the output and not in the transcript. The rule and both ways of treating such segments were planned.

*Listening check.* The clips last 1 to 10 seconds, 34 from each group: 20 with a filled pause in the transcript and 14 without. The listener, who is the author, heard one in 9 (N1), 11 (N2) and 8 (L2) of the 20, and in 0, 1 and 1 of the 14. The listener hears the accent, so blinding to group is incomplete.

*Extreme cases.* The upper 95% limits for clips with an unmarked filled pause, scaled to all clips of 1 to 10 seconds and divided by the share of marked ones that the listener heard (28 of 60), allow up to 0.62 unmarked filled pauses per marked one in N1 and 0.42 in L2. H1 was recomputed with all of these counted as missed, once only in N1 (−29 points) and once only in L2 (+22 points).

*Protocol and versions.* The protocol was locked on 23 December 2026. The repository holds it with its SHA-256 hash, the exact model and data revisions, the package versions, and a list of every change made after the lock.
