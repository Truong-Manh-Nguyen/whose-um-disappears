// Build: typst compile paper/paper.typ paper/paper.pdf   (figures come from python -m whose_um.figures)
#set document(title: "Whose “um” disappears?", author: "Truong Manh Nguyen")
#set page(paper: "a4", margin: (x: 1.9cm, top: 1.9cm, bottom: 1.8cm), columns: 2, numbering: "1")
#set text(font: "Libertinus Serif", size: 10pt, lang: "en", region: "GB")
#set par(justify: true, leading: 0.56em, spacing: 0.75em)
#show heading.where(level: 1): it => block(above: 1.1em, below: 0.55em, text(size: 11pt, weight: "bold", it.body))
#show figure.caption: set text(size: 8.8pt)
#show figure.caption: set align(left)
#show link: set text(fill: rgb("#1f5fae"))
#set table(stroke: none, inset: (x: 4pt, y: 2.6pt))
#let rule = table.hline(stroke: 0.6pt)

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
    *Abstract.* Speech recognisers often drop “um” and “uh”, which can signal that a speaker is hesitating. If they drop them more often for some speakers than for others, a system that relies on hesitation will serve those speakers worse. I asked whether recognisers miss the same filled pause more often when the speaker’s first language is not English. The data are 102 speakers and 8,323 filled pauses in unscripted video calls from the EdAcc corpus. The analysis was locked before any recogniser was run on these speakers. For the primary system, Whisper large-v3 with a prompt containing “um” and “uh”, second-language (L2) speakers and speakers of UK, US, Irish and South African English had almost the same miss rate (24.0% and 24.3%; difference −0.3 points, 95% interval −7.0 to 6.4). An average difference larger than 10 points can be ruled out. L2 speakers still lost more filled pauses per 100 words (0.99 against 0.44), because they produced about twice as many. The result does not extend to recognisers in general: the other three systems were inconclusive, and Whisper without a prompt leaned towards missing more L2 filled pauses. It also depends on how complete the reference transcripts are.
  ]
]

= 1. Question

A filled pause such as “um” or “uh” is easy to treat as noise. For a dialogue system it can be useful information: the speaker may be undecided, or may be looking for a word, perhaps in a second language. Removing filled pauses and punctuation from transcripts lowered dialogue act classification scores in a recent study @onyekwelu2026.

Many recognisers do remove them. Whisper leaves out many filler words @wagner2024. In one study of non-native speakers, it wrote only 2.5% as many “um” and “uh” as were spoken, and 40.8% when it was given a prompt @mcguire2025. In another, with speakers from India, Indonesia and Latin America, it kept 1.6% to 7.1% @husain2026. Neither study compared these speakers with native speakers on filled pauses. Work on other groups shows that such comparisons matter: error rates of commercial recognisers were almost twice as high for Black as for white speakers in the US @koenecke2020, and gender gaps change direction across languages and models @attanasio2024.

This paper asks one question. *For the same filled pause, do speech recognisers miss it more often when the speaker is not a native English speaker?* Two explanations would lead to different answers.

- *A.* Filled pauses carry the sounds of the first language, so recognisers miss them at different rates. Dutch speakers, for example, only partly adapt their filled pauses to English @deboer2020.
- *B.* Recognisers miss everyone’s filled pauses at the same rate. L2 speakers lose more only because they produce more. L2 speakers of Dutch also pause more often within utterances than native speakers do @dejong2016.

I had no expected direction, so all tests are two-sided.

= 2. Data and method

*Speakers.* EdAcc contains almost 40 hours of video calls between friends, with speakers of many English varieties @sanabria2023. Professional transcribers wrote down the speech, including hesitations. I grouped speakers by first language: *N1*, English varieties from the UK, US, Ireland and South Africa; *N2*, English varieties from Jamaica, Nigeria, India, Kenya and Ghana; and *L2*, any other first language. N1 and N2 are labels, not ranks. Ten of the 61 conversations served as a pilot. The other 51 form the main set, with 25 N1, 15 N2 and 62 L2 speakers.

*Recognisers.* S1 is Whisper large-v3 @radford2023. S2 is the same model with a prompt that contains “um” and “uh”. S3 is CrisperWhisper 2.0 in verbatim mode @wagner2026. S4 is wav2vec 2.0 fine-tuned on Switchboard telephone calls @hsu2021. The primary system was the first in the order S1, S2, S4, S3 that kept between 10% and 90% of filled pauses in the pilot. S1 kept 9.6%, so S2 became the primary system.

*Scoring.* Reference and output were aligned by minimum edit distance. A filled pause is _kept_ if it is paired with any “um” or “uh”, and _missed_ if it is deleted or paired with another word. If the recogniser writes “uh” for “um”, the filled pause still counts as kept.

*Main test (H1).* Recognisers may handle “um” and “uh” differently, and L2 speakers use relatively more “uh”. I therefore computed the L2 minus N1 difference in mean miss rate for each type and averaged the two. Speakers with more filled pauses received more weight, with a limit. Standard errors come from 2,000 bootstrap draws of whole conversations, and intervals use a t distribution with 16 degrees of freedom, because N1 speakers sit in only 17 conversations. Two secondary tests, adjusted together, ask whether the gap differs from the gap for “a” and “the” (H3) and whether N2 differs from N1 (H4).

*Locked protocol.* The groups, tests, primary system, a 10-point margin and the wording allowed for each outcome were fixed, and the file’s hash recorded, before any recogniser was run on the main set. A difference may be called smaller than 10 points only if the 90% interval lies within ±10, both groups’ miss rates are between 20% and 80%, and the gaps for “um” and “uh” are each within ±10.

= 3. Results

#place(top + center, scope: "parent", float: true)[
  #figure(image("figures/gaps.pdf", width: 88%), caption: [Difference in miss rate between L2 and N1 speakers. Points to the right of zero mean that L2 filled pauses were missed more often. The grey band is the ±10-point margin. It applies to a system only if both groups’ miss rates lie between 20% and 80%, which is not the case for S1 and S3.]) <gaps>
]

*Primary result.* S2 missed 24.0% of filled pauses from L2 speakers and 24.3% from N1 speakers (@rates). The difference was −0.3 points (95% interval −7.0 to 6.4; 90% interval −5.9 to 5.2). All three conditions for the margin hold, so an average difference larger than 10 points can be ruled out for this system. This leans towards explanation B. It does not show that the two rates are equal: gaps of 5 points in either direction remain possible.

#figure(
  table(
    columns: 5, align: (left, right, right, right, left),
    rule,
    [], [N1], [N2], [L2], [Reading of H1],
    table.hline(stroke: 0.3pt),
    [*S2, primary*], [24.3], [27.6], [24.0], [below 10 points],
    [S1], [87.7], [90.9], [93.6], [inconclusive],
    [S3], [13.6], [15.3], [12.3], [inconclusive],
    [S4], [31.1], [28.4], [26.7], [inconclusive],
    rule,
  ),
  caption: [Filled pauses missed, in %, as the mean of the weighted rates for “um” and “uh”.],
) <rates>

*Why L2 speakers still lose more.* L2 speakers produced 4.1 filled pauses per 100 words and N1 speakers 2.0. S2 lost 0.99 per 100 words for L2 and 0.44 for N1 (@losses). The excess of 0.55 (95% interval 0.22 to 0.88) splits into 0.63 from producing more filled pauses and −0.08 (−0.28 to 0.13) from the miss rate.

#place(bottom + center, scope: "parent", float: true)[
  #figure(image("figures/losses.pdf", width: 88%), caption: [Filled pauses lost by the primary system (S2), with 95% intervals. Left: losses per 100 words. Right: the L2 excess over N1, split into its two parts.]) <losses>
]

*Other systems.* S3 and S4 also showed no clear difference, but neither met the conditions for the margin (@gaps). S1 is different. It missed most filled pauses in every group, and somewhat more from L2 speakers: +5.9 points (−0.1 to 11.8). The main estimate just includes zero, but three of its eight robustness checks do not: pooling “um” and “uh”, the log-odds scale and a mixed model. Under the protocol S1 is inconclusive. It is a reason to test default Whisper on new data, not a finding.

*Secondary tests.* For S2, the L2 to N1 gap was smaller for “um” and “uh” than for “a” and “the”, by 0.51 on the log-odds scale (95% interval 0.04 to 0.98), but this did not pass the adjustment for two tests (p = 0.074). The N2 to N1 difference was +3.3 points (−6.7 to 13.3), which is inconclusive. It does not mean that the two groups are the same.

*Robustness.* For S2, all eight checks of H1 kept zero inside the 95% interval. The largest change came from ignoring the um/uh distinction, which gave +4.5 points (−1.1 to 10.1). In the eight conversations between an L2 and an N1 speaker, the mean gap was +0.9 points.

*Exploratory.* In S2, L2 speakers whose accent was labelled US or British (10) were missed at about the same rate as other L2 speakers (24.6% and 23.8%). The rate was 26.7% for the 8 Vietnamese speakers and 23.6% for other L2 speakers. Women were missed less often than men in N1 (19.7% and 27.5%) and L2 (22.9% and 25.0%). All these intervals are wide and include zero.

= 4. What limits the result

*It is about one system.* The protocol allows a statement about recognisers in general only if S2 and S4 agree on a clear difference. They do not. The main result concerns Whisper with one particular prompt, and a prompt is not the default.

*Default Whisper leans the other way.* S1 was not the primary system because it kept 9.6% of filled pauses in the pilot, 0.4 points below the threshold. A reader who cares about Whisper as shipped should give weight to the S1 estimate, while noting that it is not conclusive.

*It depends on the transcripts.* I listened to 102 short clips without seeing the transcript or the group. I found no sign that filled pauses were left out more often for one group, but I also heard one in only 28 of the 60 clips whose transcript has one. The check is therefore weak. If the transcripts lacked as many filled pauses as it cannot exclude, all of them missed by S2, the gap could be as low as −29 points or as high as +22. These are extreme cases, but they show how much rests on the reference.

*Other limits.* The study is observational: recording quality, topic and speaking style also differ between speakers. S2 sometimes repeats a phrase many times, and it invented more filled pauses for L2 speakers (2.4 per 100 words) than for N1 (0.8). Some of these could match a real filled pause by chance. After seeing the results, I counted matches with no matching word on either side as missed. The raw miss rate rose from 22.6% to 25.0% for N1 and from 24.5% to 27.9% for L2, which does not suggest that chance matches hide a large gap. A planned test of vowel quality (H2) was made optional before the main run and was not done, so the paper says nothing about pronunciation as a mechanism.

= 5. Conclusion

With a prompted Whisper, L2 speakers lost about twice as many filled pauses per 100 words as speakers of UK, US, Irish and South African English. In this data the excess came with producing more of them, not with a higher miss rate. A fairness audit that counts only missing filled pauses would see a gap here and could look for its source in recognition accuracy. Reporting the miss rate and the rate of use separately avoids this. The next step is a test of default Whisper on new speakers, with transcripts checked by more than one trained listener.

#set text(size: 8.8pt)
*Code and data.* The repository holds the code, tests, locked protocol, deviations and aggregate results. It contains no audio or segment-level transcripts. EdAcc is licensed under CC BY-SA. CrisperWhisper 2.0 is licensed for non-commercial research.

*Use of AI tools.* The wording of the question came from a suggestion by an AI tool. The author chose the question, set the speaker groups, did the listening check and approved the protocol. Claude (Anthropic) proposed H2 to H4 and the 10-point margin, made the remaining design choices at the author’s request, wrote the code, ran the models and the analysis, and drafted this paper. Gemini (Google) gave comments on the design before the protocol was locked.

#set par(justify: false)
#bibliography("references.bib", title: text(size: 10.5pt)[References], style: "apa")
