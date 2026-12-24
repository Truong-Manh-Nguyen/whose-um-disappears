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
#let num(x, digits: 1, sign: false) = {
  let s = str(calc.round(calc.abs(x), digits: digits))
  if digits > 0 {
    if not s.contains(".") { s += "." }
    while s.split(".").at(1).len() < digits { s += "0" }
  }
  if x < 0 { "−" + s } else if sign { "+" + s } else { s }
}
#let pct(x) = num(100 * x)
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
    #text(size: 9pt, fill: rgb("#a33"))[Draft of 24 December 2026. Not yet reviewed by the author. Not for circulation.]
  ]
  #v(0.4em)
  #pad(x: 1.2cm)[
    #set text(size: 9.5pt)
    *Abstract.* Speech recognisers often drop “um” and “uh”, which can signal that a speaker is hesitating. If they drop them more often for some speakers than for others, a system that relies on hesitation may serve those speakers worse. I asked whether recognisers miss an “um” or “uh” more often when the speaker’s first language is not English. The data are 8,323 filled pauses from 102 speakers in video calls from the EdAcc corpus. The protocol was locked before any recogniser was run on these speakers. The primary system, Whisper large-v3 with a prompt containing “um” and “uh”, missed 24.0% of filled pauses from second-language (L2) speakers and 24.3% from speakers of UK, US, Irish and South African English (difference −0.3 points, 95% interval −7.0 to 6.4, with “um” and “uh” weighted equally). Measured against the transcripts, an average difference larger than 10 points can be ruled out, but smaller ones cannot. L2 speakers still lost more filled pauses per 100 words (0.99 against 0.44). Almost all of this excess comes from “uh”: they used it about three times as often, and the system misses it about twice as often as “um”. The system also wrote more filled pauses that are not in the transcript for L2 speakers. The other three systems were inconclusive. Whisper without a prompt kept 6.4% of L2 filled pauses and 12.3% of the other group’s, but the interval for this difference includes zero. All results rest on transcripts that I could check only weakly.
  ]
]

= 1. Question

A filled pause such as “um” or “uh” is easy to treat as noise. For a dialogue system it can be useful information: the speaker may be undecided, or may be looking for a word, perhaps in a second language. In one recent study, removing “um”, “uh” and “erm” from transcripts made it harder to classify dialogue acts in meetings, but had almost no effect in call-centre dialogues @onyekwelu2026.

Whisper, a widely used recogniser, removes most of them. In a study of non-native speakers, Whisper wrote only 2.5% as many “um” and “uh” as were spoken, and 40.8% when it was given a prompt @mcguire2025. In another, with speakers from India, Indonesia and Latin America, it kept 1.6% to 7.1% @husain2026. Neither study compared these speakers with native speakers on filled pauses. Such comparisons matter, because recognisers have been found to serve groups unequally: error rates of commercial systems were almost twice as high for Black as for white speakers in the US @koenecke2020, and gender gaps change direction across languages and models @attanasio2024.

This paper asks one question. *For the same filled pause, “um” or “uh”, do speech recognisers miss it more often when the speaker is not a native English speaker?* Before seeing any result, I set out two explanations for why L2 speakers might lose more.

- *A.* Filled pauses carry the sounds of the first language, so recognisers miss them at different rates.
- *B.* Recognisers miss everyone’s filled pauses at the same rate. L2 speakers lose more only because they produce more.

The study can separate a gap in the miss rate from a gap in use. It cannot show why a gap in the miss rate exists. I had no expected direction, so all tests are two-sided.

= 2. Data and method

*Speakers.* EdAcc contains almost 40 hours of video calls between friends, with speakers of many English varieties @sanabria2023. Professional transcribers wrote down the speech, including hesitations. I first separated speakers whose first language is English from all others (*L2*), and then split the first set by variety: *N1*, from the UK, US, Ireland and South Africa, and *N2*, from Jamaica, Nigeria, India, Kenya and Ghana. The main comparison is L2 with N1. N2 is compared with N1 separately, which keeps a gap between native varieties visible. Ten of the 61 conversations, drawn at random, served as a pilot. The other 51 form the main set, with 25 N1, 15 N2 and 62 L2 speakers. Their most common first languages are Vietnamese (8), Spanish (8) and Bulgarian (5).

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
  caption: [The four recognisers. All are published models used as they are. No model was trained for this study.],
) <models>
]

*Recognisers.* I trained no model. I ran four published recognisers on the same audio and compared what they wrote (@models). S2 uses the prompt “Um, so, uh, I was, um, thinking about it, and, uh, I’m not sure.” Repeating the prompt in every 30-second window also made the model condition on its own earlier output, so S2 differs from S1 in two ways. S1, S2 and S4 used greedy decoding, S3 the default settings of its software, and S1 to S3 were told that the language is English.

*Primary system.* All four systems are reported. One was chosen in advance to answer the question, so that I could not pick a system after seeing its result. The rule was to take the first in the order S1, S2, S4, S3 that kept between 10% and 90% of filled pauses in the pilot. A system that drops or keeps almost everything leaves little room to see a difference. S1 kept 9.6%, 4 of 1,109 filled pauses too few, so S2 became the primary system. Had S1 reached 10%, the main result of this paper would have been inconclusive.

*Scoring.* The professional transcript is treated as the correct answer. The recognisers transcribed each segment of the corpus separately, and each output was aligned with the transcript word by word, with as few edits as possible. A filled pause is _kept_ if it is paired with any “um” or “uh”, and _missed_ if it is deleted or paired with another word. Spellings such as “umm”, “erm” and “er” count; “mm” and “hmm” do not. @measures defines the measures. The question is about filled pauses, so the miss rate is the main one. The usual word error rate would hide them, because they are only a few words in every hundred.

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

*Main test (H1).* L2 speakers use relatively more “uh”, and recognisers may treat the two words differently. I therefore computed the L2 minus N1 difference in mean miss rate for each word and took the plain average of the two. A speaker with _n_ filled pauses has weight _n_ / (1 + 0.15 (_n_ − 1)), so that talkative speakers count more, but not in proportion. Standard errors come from 2,000 bootstrap draws of whole conversations. Intervals use a t distribution with 16 degrees of freedom, because N1 speakers sit in only 17 conversations. Two secondary tests, adjusted together with Holm’s method, ask whether the gap differs from the gap for “a” and “the” (H3) and whether N2 differs from N1 (H4). A test of vowel quality (H2) was optional and was not run.

*Reading the result.* If the 95% interval for H1 lies entirely above or below zero, one group was missed more often. If it contains zero, the result is inconclusive, unless the difference can be called small under the rule below.

*Locked protocol.* The groups, tests, primary system, a 10-point margin and the wording allowed for each outcome were fixed before any recogniser was run on the main set. The difference may be called smaller than 10 points only if its 90% interval lies within ±10, both groups’ miss rates are between 20% and 80%, and the estimates for “um” and “uh” are each within ±10. The margin is a judgement, not a value taken from a downstream task. It is wide: 10 points is about 40% of S2’s miss rate.

= 3. Results

#place(top + center, scope: "parent", float: true)[
  #figure(image("figures/gaps.pdf", width: 82%), caption: [Difference in miss rate between L2 and N1 speakers. Points to the right of zero mean that L2 filled pauses were missed more often. The grey band is the ±10-point margin. It applies to a system only if both groups’ miss rates lie between 20% and 80%, which is not the case for S1 and S3.]) <gaps>
]

*Primary result.* S2 missed 24.0% of filled pauses from L2 speakers and 24.3% from N1 speakers (@rates). The difference was −0.3 points (95% interval −7.0 to 6.4; 90% interval −5.9 to 5.2; p = 0.92). The gap was +2.2 points for “um” and −2.9 for “uh”. All three conditions for the margin hold, so an average difference larger than 10 points can be ruled out for this system. Under the protocol this leans towards explanation B. It does not show that the two rates are equal: gaps of 6 points in either direction remain possible. Nor can a gap of 10 points be ruled out for “uh” alone, where the 90% interval reaches −11.0.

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

*Why L2 speakers still lose more.* S2 lost 0.99 filled pauses per 100 words for L2 and 0.44 for N1 (@losses), an excess of 0.55 (95% interval 0.22 to 0.88). Splitting it for each word into use and miss rate gives 0.63 from using more filled pauses and −0.08 (−0.28 to 0.13) from the miss rate. After seeing the results, I looked at the two words separately. The use of “um” was similar: 1.2 per 100 words for L2 and 1.1 for N1. The use of “uh” was not: 2.8 against 0.9. Greater use of “uh” alone accounts for 0.61 of the 0.63. So neither explanation is complete. L2 speakers lose more partly because they produce more, and partly because what they produce more of is the word that S2 misses more often.

#place(bottom + center, scope: "parent", float: true)[
  #figure(image("figures/losses.pdf", width: 82%), caption: [Filled pauses lost by the primary system (S2), with 95% intervals. Left: losses per 100 words. Right: the L2 excess over N1, split into its parts. The split between “uh” and “um” was added after the results were seen.]) <losses>
]

The answer therefore depends on the question. For the same word, the average gap is close to zero. If “um” and “uh” are pooled, it is +4.5 points (−1.1 to 10.1).

*Filled pauses that are not in the transcript.* A miss rate says nothing about extra output. S2 wrote 2.4 filled pauses per 100 words with no counterpart in the transcript for L2 speakers and 0.8 for N1, so its precision was 56% and 65%. Many come from segments where S2 repeats a phrase over and over. Without those segments the rates are 0.8 and 0.4. Some may be real filled pauses that the transcriber left out.

*Other systems.* S3 and S4 also showed no clear difference. Neither met the conditions for the margin: S3 missed fewer than 20% in both groups, and the interval for S4 is too wide (@gaps). S1 is different. It missed most filled pauses in every group, and the gap was +5.9 points (−0.1 to 11.8; p = 0.053). Near the ceiling a small gap in points is a large one in relative terms: S1 kept 6.4% of L2 filled pauses and 12.3% of N1’s. Three of its eight robustness checks exclude zero: pooling “um” and “uh”, the log-odds scale and a mixed model. Under the protocol it is still inconclusive.

*Other words and secondary tests.* S2 recognised the other words of L2 speakers less well: its word error rate without filled pauses was 22.5% for L2, 18.2% for N1 and 26.3% for N2. All four systems also missed “a” and “the” more often for L2 than for N1 speakers. In S2 the gap for “um” and “uh” was smaller than this, by 0.51 on the log-odds scale (95% interval 0.04 to 0.98), but the difference did not pass the adjustment for two tests (p = 0.074). It did in S4 (p = 0.023), which is not the primary system. The N2 to N1 difference in S2 was +3.3 points (−6.7 to 13.3), which is inconclusive.

*Robustness.* For S2, all eight checks of H1 kept zero inside the 95% interval, and the 90% interval stayed within ±10 points in all six that are measured in points. Appendix A has the rest.

= 4. What limits the result

*It depends on the transcripts.* I listened to 102 short clips without seeing the transcript or the group. In the 42 clips without a marked filled pause I heard one in two, which gives no sign of a difference between groups. But I also heard one in only 28 of the 60 clips whose transcript has one. In the pilot, at least one of S2, S3 and S4 also wrote 90% of the marked filled pauses, so most marks are probably real and the listener missed them. The check does not validate the transcripts. If they lacked as many filled pauses as it cannot exclude, all missed by S2 and all in one group, the gap could be as low as −29 points or as high as +22. These extremes are far outside the margin. The labels matter too: whether a sound is written “um” or “uh” may partly reflect the transcriber, and the main estimate relies on that distinction.

*It is about one system.* The protocol allows a statement about recognisers in general only if S2 and S4 agree on a clear difference. They do not. The main result concerns Whisper with one particular prompt, which is not how it is usually run. For Whisper as shipped, the S1 estimate is the relevant one, and it leans the other way.

*The groups are a choice.* I set them before any result, but other splits are possible. After seeing the results, I repeated the main test without the two South African speakers, and with N1 and N2 together as one native group. For S2 the gap stayed small: −1.1 points (−8.1 to 6.0) and −1.6 (−7.0 to 3.8). For S1 both intervals exclude zero: +6.8 points (0.6 to 13.1) and +4.6 (0.5 to 8.7). These checks were added later, so S1 remains inconclusive under the protocol. They are one more reason to test default Whisper on new speakers.

*Chance matches.* Some extra filled pauses could match a real one by chance. After seeing the results, I counted a kept filled pause as missed if neither neighbouring word matched. The raw miss rate rose from 22.6% to 25.0% for N1 and from 24.5% to 27.9% for L2. This widens the raw gap by one point. The check cannot catch an extra filled pause next to a correct word.

*Observational data.* Recording quality, topic and speaking style also differ between speakers. In the eight conversations between an L2 and an N1 speaker, the mean gap was +0.9 points.

= 5. Conclusion

With a prompted Whisper, L2 speakers lost about twice as many filled pauses per 100 words as speakers of UK, US, Irish and South African English. For the same word, the average miss rate was similar. The excess came mostly from greater use of “uh”, which this system misses more often than “um”. Anyone who checks a recogniser for this kind of unfairness should therefore report three things for each group: how often each filled pause is used, how often each is missed, and how many are written that were not transcribed. The next step is a test of default Whisper on new speakers, with transcripts checked by more than one trained listener.

#set text(size: 8.8pt)
*Code and data.* The repository holds the code, tests, locked protocol and its hash, deviations and aggregate results. It contains no audio or segment-level transcripts. EdAcc is licensed under CC BY-SA. CrisperWhisper 2.0 is licensed for non-commercial research.

*Use of AI tools.* The wording of the question came from a suggestion by an AI tool. The author chose the question, set the speaker groups, did the listening check and approved the protocol. Claude (Anthropic) proposed H2 to H4 and the 10-point margin, made the remaining design choices at the author’s request, wrote the code, ran the models and the analysis, and drafted and revised this paper. Gemini (Google) commented on the design before the protocol was locked and reviewed a draft.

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

The protocol asks for these results whatever they show. Rows marked “added later” were not planned. The tables are generated from the result files. Intervals are 95%.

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
