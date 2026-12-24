// Vietnamese translation of ../paper.typ. The English version is the reference. Build: typst compile --root . paper/vi/paper_vi.typ
#set document(title: "Tiếng “um” của ai biến mất?", author: "Truong Manh Nguyen")
#set page(paper: "a4", margin: (x: 1.9cm, top: 1.9cm, bottom: 1.8cm), columns: 2, numbering: "1")
#set text(font: "Libertinus Serif", size: 10pt, lang: "vi")
#set par(justify: true, leading: 0.56em, spacing: 0.75em)
#show heading.where(level: 1): it => block(above: 1.1em, below: 0.55em, text(size: 11pt, weight: "bold", it.body))
#show figure.caption: set text(size: 8.8pt)
#show figure.caption: set align(left)
#show link: set text(fill: rgb("#1f5fae"))
#set table(stroke: none, inset: (x: 4pt, y: 2.6pt))
#show table: set par(justify: false)
#let rule = table.hline(stroke: 0.6pt)

#let main = json("../../results/main.json").systems
#let extra = json("../../results/exploratory.json")
#let regrouped = json("../../results/groupings.json").systems
#let counts = json("../../results/data_counts.json").main.groups
#let num(x, digits: 1, sign: false) = {
  let s = str(calc.round(calc.abs(x), digits: digits))
  if digits > 0 {
    if not s.contains(".") { s += "." }
    while s.split(".").at(1).len() < digits { s += "0" }
  }
  s = s.replace(".", ",")
  if x < 0 { "−" + s } else if sign { "+" + s } else { s }
}
#let pct(x) = num(100 * x)
#let thousands(n) = if n < 1000 { str(n) } else { str(calc.quo(n, 1000)) + "." + ("00" + str(calc.rem(n, 1000))).slice(-3) }
#let points(d) = [#num(100 * d.estimate, sign: true) (#num(100 * d.low95)\; #num(100 * d.high95))]
#let odds(d) = [#num(d.estimate, digits: 2, sign: true) (#num(d.low95, digits: 2)\; #num(d.high95, digits: 2))]
#let systems = ("S1", "S2", "S3", "S4")

#place(top + center, scope: "parent", float: true, clearance: 1.2em)[
  #align(center)[
    #text(size: 17pt, weight: "bold")[Tiếng “um” của ai biến mất?] \
    #v(0.1em)
    #text(size: 12pt)[Tiếng ngập ngừng, tiếng Anh như ngôn ngữ thứ hai và bốn hệ thống nhận dạng tiếng nói] \
    #v(0.3em)
    Truong Manh Nguyen \
    #text(size: 9pt, fill: rgb("#a33"))[Bản dịch tiếng Việt. Bản tiếng Anh ngày 24/12/2026 là bản chính. Chưa qua bình duyệt.]
  ]
  #v(0.4em)
  #pad(x: 1.2cm)[
    #set text(size: 9.5pt)
    *Tóm tắt.* Các hệ thống nhận dạng tiếng nói thường bỏ mất “um” và “uh”, những tiếng có thể cho thấy người nói đang ngập ngừng. Nếu chúng bỏ mất nhiều hơn ở một số người, hệ thống nào dựa vào sự ngập ngừng có thể phục vụ những người đó kém hơn. Tôi so sánh mức bỏ sót “um” và “uh” của bốn hệ thống đã công bố, giữa người có tiếng mẹ đẻ không phải tiếng Anh và người nói các biến thể tiếng Anh của Anh, Mỹ, Ireland và Nam Phi. Tập chính gồm 51 cuộc gọi video trong kho ngữ liệu EdAcc với 102 người nói; bản chép lời chuẩn đánh dấu 8.323 tiếng ngập ngừng. Protocol được khóa trước khi chạy bất kỳ hệ thống nào trên các cuộc gọi này. Hệ thống chính là Whisper large-v3 với một câu mồi (prompt) có “um” và “uh”. Nó bỏ sót 24,0% tiếng ngập ngừng của người nói tiếng Anh như ngôn ngữ thứ hai (L2) và 24,3% của nhóm kia. Khi cho hai từ trọng số bằng nhau, mức chênh trung bình gần bằng 0 (−0,3 điểm, khoảng tin cậy 95% từ −7,0 đến 6,4, L2 trừ nhóm kia) và đạt tiêu chí đặt trước cho mức chênh nhỏ hơn 10 điểm. Vẫn có thể có mức chênh vài điểm. Người L2 vẫn mất nhiều tiếng ngập ngừng hơn trên 100 từ, 0,99 so với 0,44, chủ yếu vì họ nói “uh” nhiều gấp khoảng ba lần, và hệ thống bỏ sót “uh” nhiều gấp khoảng hai lần “um”. Ba hệ thống còn lại không đạt tiêu chí nào, cả tiêu chí có chênh lệch lẫn tiêu chí chênh lệch nhỏ. Bảng số công bố kèm một nghiên cứu khác cho thấy, trong các cuộc họp được ghi âm, chính những mô hình này giữ được ít tiếng ngập ngừng cùng loại hơn ở người nói không bản ngữ. Vì vậy, kết quả của tôi chỉ mô tả một hệ thống có prompt trên một kho ngữ liệu, so với bản chép lời mà tôi chỉ kiểm tra được ở mức yếu.
  ]
]

= 1. Câu hỏi

Tiếng ngập ngừng như “um” hay “uh” thường bị coi là nhiễu. Với một hệ thống hội thoại, chúng có thể là thông tin: người nói có thể đang phân vân, hoặc đang tìm từ, có khi bằng ngôn ngữ thứ hai. Trong một nghiên cứu gần đây, việc bỏ “um”, “uh” và “erm” khỏi bản chép lời làm cho việc phân loại hành động hội thoại (dialogue act) khó hơn ở một kho ngữ liệu cuộc họp, nhưng gần như không ảnh hưởng ở một kho ngữ liệu tổng đài @onyekwelu2026.

Whisper, một hệ thống nhận dạng được dùng rộng rãi, bỏ phần lớn tiếng ngập ngừng. Trong một nghiên cứu về người nói không bản ngữ, số “um” và “uh” mà nó viết ra chỉ bằng 2,5% số đã nói, và 40,8% khi có prompt @mcguire2025. Trong một nghiên cứu khác, với người nói từ Ấn Độ, Indonesia và Mỹ Latinh, nó giữ được 1,6% đến 7,1% của một tập có cả “ah” @husain2026. Cả hai nghiên cứu đều không so sánh những người này với người bản ngữ về tiếng ngập ngừng. So sánh như vậy là cần thiết, vì đã có bằng chứng cho thấy các hệ thống nhận dạng phục vụ các nhóm không đều nhau. Ở Mỹ, tỷ lệ lỗi của các hệ thống thương mại với người da đen cao gần gấp đôi so với người da trắng @koenecke2020, và chênh lệch theo giới đổi chiều tùy ngôn ngữ và mô hình @attanasio2024. Có một nghiên cứu so sánh người bản ngữ và không bản ngữ về tiếng ngập ngừng, công bố bảng kết quả một tháng trước bài này @dang2026. Tôi tìm thấy nó sau khi đã phân tích xong và bàn về nó ở Mục 4.

Bài này đặt một câu hỏi. *Với cùng một tiếng ngập ngừng, “um” hoặc “uh”, các hệ thống nhận dạng tiếng nói có bỏ sót nhiều hơn khi người nói không phải người bản ngữ tiếng Anh không?* Trước khi thấy bất kỳ kết quả nào, tôi nêu hai lý do khiến người L2 có thể mất nhiều hơn.

- *A.* Tiếng ngập ngừng mang âm của tiếng mẹ đẻ, nên các hệ thống bỏ sót chúng với tỷ lệ khác nhau.
- *B.* Các hệ thống bỏ sót tiếng ngập ngừng của mọi người với cùng tỷ lệ. Người L2 mất nhiều hơn chỉ vì họ nói ra nhiều hơn.

Trên thực tế, tỷ lệ bỏ sót khác nhau và mức sử dụng khác nhau có thể cùng góp phần. Nghiên cứu này tách được hai phần đó, nhưng nếu tỷ lệ bỏ sót khác nhau thì nó không cho biết vì sao. Tôi không dự đoán trước chiều nào, nên các kiểm định về chênh lệch đều là hai phía.

= 2. Dữ liệu và phương pháp

*Người nói.* EdAcc có gần 40 giờ gọi video giữa bạn bè, với người nói thuộc nhiều biến thể tiếng Anh @sanabria2023. Người chép lời chuyên nghiệp đã ghi lại lời nói, kể cả những chỗ ngập ngừng. Kho ngữ liệu ghi một tiếng mẹ đẻ hoặc một biến thể cho mỗi người. Trước hết, tôi tách những người nói một biến thể của tiếng Anh khỏi tất cả những người còn lại (*L2*). Sau đó, tôi chia nhóm thứ nhất: *N1*, từ Anh, Mỹ, Ireland và Nam Phi, và *N2*, từ Jamaica, Nigeria, Ấn Độ, Kenya và Ghana. So sánh chính là L2 với N1. N2 được so với N1 riêng, để vẫn thấy được chênh lệch giữa các biến thể bản ngữ. Mười trong 61 cuộc trò chuyện, chọn ngẫu nhiên, được dùng để chạy thử. 51 cuộc còn lại là tập chính, với 25 người N1, 15 người N2 và 62 người L2. Các tiếng mẹ đẻ phổ biến nhất của nhóm L2 là tiếng Việt (8), tiếng Tây Ban Nha (8) và tiếng Bulgaria (5).

#place(top + center, scope: "parent", float: true)[
  #set text(size: 9.2pt)
  #figure(
  table(
    columns: (auto, 1.15fr, 1.25fr, 1.45fr), align: left,
    rule,
    [], [Mô hình], [Kiểu mô hình], [Vì sao được chọn],
    table.hline(stroke: 0.3pt),
    [S1], [Whisper large-v3 @radford2023], [Transformer mã hóa–giải mã, viết ra từng mẩu chữ], [Được dùng rộng rãi; thường bỏ tiếng ngập ngừng],
    [*S2, chính*], [Whisper large-v3 có prompt], [Cùng mô hình và trọng số với S1], [Prompt có “um” và “uh”, nên mô hình viết ra nhiều hơn],
    [S3], [CrisperWhisper 2.0 large, chế độ nguyên văn @wagner2026], [Mô hình kiểu Whisper được huấn luyện thêm], [Làm ra để chép đúng từng từ đã nói, kể cả tiếng đệm],
    [S4], [wav2vec 2.0 large, bản Switchboard @hsu2021], [Transformer mã hóa với lớp ra CTC, viết ra từng chữ cái], [Thiết kế khác; được tinh chỉnh trên 300 giờ gọi điện thoại],
    rule,
  ),
  caption: [Bốn hệ thống nhận dạng. Tất cả là mô hình đã công bố và được dùng nguyên trạng.],
) <models>
]

*Các hệ thống.* Tôi chạy bốn hệ thống đã công bố trên cùng dữ liệu âm thanh rồi so sánh những gì chúng viết ra (@models). Không hệ thống nào được huấn luyện hay điều chỉnh cho nghiên cứu này. S2 dùng prompt “Um, so, uh, I was, um, thinking about it, and, uh, I’m not sure.” Việc lặp lại prompt ở mỗi cửa sổ 30 giây cũng khiến mô hình dựa vào chính đầu ra trước đó của nó, nên S2 khác S1 ở hai điểm. S1, S2 và S4 giải mã theo kiểu luôn chọn phương án có điểm cao nhất ở mỗi bước (greedy), S3 dùng cài đặt mặc định của phần mềm đi kèm, và S1 đến S3 được báo trước rằng ngôn ngữ là tiếng Anh.

*Hệ thống chính.* Cả bốn hệ thống đều được báo cáo. Một hệ thống được chọn từ trước để trả lời câu hỏi, để tôi không thể chọn hệ thống sau khi đã thấy kết quả của nó. Quy tắc là lấy hệ thống đầu tiên theo thứ tự S1, S2, S4, S3 giữ được từ 10% đến 90% tiếng ngập ngừng trong tập chạy thử. Hệ thống nào bỏ hoặc giữ gần hết thì khó cho thấy chênh lệch. S1 giữ được 107 trên 1.109 tiếng (9,6%), thiếu bốn tiếng, nên S2 trở thành hệ thống chính. Nếu S1 đạt 10%, kết quả chính của bài này sẽ là chưa kết luận được.

*Cách chấm.* Bản chép lời chuyên nghiệp được coi là đáp án đúng. Các hệ thống chép từng đoạn của kho ngữ liệu một cách riêng rẽ. Mỗi đầu ra được căn khớp từng từ với bản chép lời, sao cho số chỗ phải sửa là ít nhất. Một tiếng ngập ngừng được tính là _giữ_ nếu nó khớp với “um” hoặc “uh” bất kỳ, và là _bỏ sót_ nếu nó bị xóa hoặc khớp với một từ khác. Các cách viết như “umm”, “erm” và “er” được tính; “mm” và “hmm” thì không. @measures định nghĩa các chỉ số. Câu hỏi là về tiếng ngập ngừng, nên tỷ lệ bỏ sót là chỉ số chính. Tỷ lệ lỗi từ thông thường sẽ che mất chúng, vì cứ một trăm từ chỉ có vài tiếng như vậy.

#figure(
  table(
    columns: (auto, 1fr), align: left,
    rule,
    [Chỉ số], [Cách tính],
    table.hline(stroke: 0.3pt),
    [*Tỷ lệ bỏ sót* (chính)], [số bị bỏ sót ÷ số tiếng ngập ngừng trong bản chép lời, tức 1 − recall],
    [Precision], [số khớp ÷ số tiếng ngập ngừng trong đầu ra],
    [Viết thừa], [số tiếng ngập ngừng không khớp trong đầu ra, trên 100 từ],
    [Tỷ lệ lỗi từ (WER)], [số từ sai, thiếu và thừa ÷ số từ trong bản chép lời, sau khi bỏ tiếng ngập ngừng],
    rule,
  ),
  caption: [Cách chấm đầu ra. Càng thấp càng tốt, trừ precision.],
) <measures>

*Kiểm định chính (H1).* Người L2 dùng “uh” với tỷ trọng cao hơn, và các hệ thống có thể xử lý hai từ này khác nhau. Vì vậy, tôi tính chênh lệch L2 trừ N1 về tỷ lệ bỏ sót trung bình cho từng từ, rồi lấy trung bình cộng của hai mức chênh. Một người có _n_ tiếng ngập ngừng nhận trọng số _n_ / (1 + 0,15 (_n_ − 1)), để người nói nhiều có ảnh hưởng lớn hơn, nhưng không theo tỷ lệ thuận. Sai số chuẩn lấy từ 2.000 lần lấy mẫu lại (bootstrap) theo nguyên cuộc trò chuyện. Khoảng tin cậy dùng phân phối t với 16 bậc tự do, vì người N1 chỉ nằm trong 17 cuộc trò chuyện. Phụ lục B ghi chi tiết. Hai kiểm định phụ, được hiệu chỉnh cùng nhau bằng phương pháp Holm, hỏi liệu mức chênh này có khác mức chênh ở “a” và “the” không (H3), và N2 có khác N1 không (H4). Kiểm định về chất lượng nguyên âm (H2) là tùy chọn và đã không chạy.

*Cách đọc kết quả.* Nếu khoảng tin cậy 95% của H1 nằm hẳn trên hoặc hẳn dưới 0, một nhóm bị bỏ sót nhiều hơn. Được nói mức chênh nhỏ hơn 10 điểm nếu đủ ba điều kiện: khoảng tin cậy 90% nằm trong ±10, tương ứng với hai kiểm định một phía ở mức 5%; tỷ lệ bỏ sót của cả hai nhóm nằm giữa 20% và 80%; và ước lượng cho “um” và “uh” đều nằm trong ±10. Mọi trường hợp khác là chưa kết luận được.

*Protocol đã khóa.* Các nhóm, kiểm định, hệ thống chính, biên và cách viết được phép cho từng kết quả đều được chốt trước khi chạy bất kỳ hệ thống nào trên tập chính. Biên 10 điểm là một phán đoán, không lấy từ một ứng dụng cụ thể. Nó rộng: một nhóm nằm ngay ở mép biên sẽ mất khoảng 34 thay vì 24 trên mỗi 100 tiếng ngập ngừng. Mức đó có chấp nhận được hay không tùy vào ứng dụng.

= 3. Kết quả

#place(top + center, scope: "parent", float: true)[
  #figure(image("figures/gaps.pdf", width: 82%), caption: [Chênh lệch tỷ lệ bỏ sót giữa người L2 và N1. Điểm nằm bên phải số 0 nghĩa là tiếng ngập ngừng của L2 bị bỏ sót nhiều hơn. Dải xám là biên ±10 điểm. Biên chỉ áp dụng nếu tỷ lệ bỏ sót của cả hai nhóm nằm giữa 20% và 80%, nên không áp dụng cho S1 và S3.]) <gaps>
]

*Kết quả chính.* S2 bỏ sót 24,0% tiếng ngập ngừng của người L2 và 24,3% của người N1 (@rates). Mức chênh là −0,3 điểm (khoảng tin cậy 95% từ −7,0 đến 6,4; khoảng 90% từ −5,9 đến 5,2; p = 0,92). Mức chênh là +2,2 điểm với “um” và −2,9 với “uh”. Cả ba điều kiện đều đạt, nên so với bản chép lời này, có thể nói mức chênh trung bình nhỏ hơn 10 điểm. Theo protocol, kết quả này nghiêng về cách giải thích B. Nó không cho thấy hai tỷ lệ bằng nhau, vì vẫn có thể có mức chênh 6 điểm theo cả hai chiều. Nó cũng chưa trả lời được cho từng từ riêng: chỉ xét “uh”, với khoảng tin cậy 90% xuống tới −11,0, thì chưa loại trừ được mức chênh 10 điểm.

#figure(
  table(
    columns: 5, align: (left, right, right, right, left),
    rule,
    [], [N1], [N2], [L2], [Cách đọc H1],
    table.hline(stroke: 0.3pt),
    [*S2, chính*], [24,3], [27,6], [24,0], [dưới 10 điểm],
    [chỉ “um”], [15,0], [16,9], [17,2], [],
    [chỉ “uh”], [33,6], [38,4], [30,7], [],
    [S1], [87,7], [90,9], [93,6], [chưa kết luận được],
    [S3], [13,6], [15,3], [12,3], [chưa kết luận được],
    [S4], [31,1], [28,4], [26,7], [chưa kết luận được],
    rule,
  ),
  caption: [Tỷ lệ tiếng ngập ngừng bị bỏ sót, tính bằng %. Dòng của mỗi hệ thống là trung bình của tỷ lệ có trọng số cho “um” và “uh”.],
) <rates>

*Vì sao người L2 vẫn mất nhiều hơn.* Trên 100 từ, S2 làm mất 0,99 tiếng ngập ngừng của L2 và 0,44 của N1 (@losses), tức nhiều hơn 0,55 (khoảng tin cậy 95% từ 0,22 đến 0,88). Với từng từ, tôi tách phần chênh thành hai nguồn rồi cộng lại: 0,63 do dùng nhiều tiếng ngập ngừng hơn và −0,08 (−0,28 đến 0,13) do tỷ lệ bỏ sót. Sau khi thấy kết quả, tôi xem riêng từng từ. Mức dùng “um” gần như nhau: 1,2 lần trên 100 từ ở L2 và 1,1 ở N1. Mức dùng “uh” thì khác: 2,8 so với 0,9. Số “uh” bị mất chiếm 0,54 trong 0,55, và riêng việc dùng “uh” nhiều hơn chiếm 0,61 trong 0,63. Vậy người L2 mất nhiều hơn một phần vì họ nói ra nhiều hơn, và một phần vì thứ họ nói ra nhiều hơn chính là từ mà S2 hay bỏ sót hơn.

#place(bottom + center, scope: "parent", float: true)[
  #figure(image("figures/losses.pdf", width: 82%), caption: [Tiếng ngập ngừng bị hệ thống chính (S2) làm mất, với khoảng tin cậy 95%. Trái: số bị mất trên 100 từ. Phải: phần L2 mất nhiều hơn N1, tách thành các thành phần. Việc tách “uh” và “um” được thêm vào sau khi đã thấy kết quả.]) <losses>
]

Đây cũng là lý do mức chênh thay đổi theo cách gộp hai từ. Khi cho trọng số bằng nhau, mức chênh là −0,3 điểm. Nếu gộp “um” và “uh” trước rồi mới gán trọng số cho người nói, mức chênh là +4,5 điểm (−1,1 đến 10,1). Nếu mỗi tiếng ngập ngừng được tính như nhau, mức chênh là +1,8. Hai con số sau trộn tỷ lệ bỏ sót với việc người nói chọn từ nào.

*Tiếng ngập ngừng không có trong bản chép lời.* Trên 100 từ, S2 viết ra 2,4 tiếng ngập ngừng không có trong bản chép lời ở người L2 và 0,8 ở N1. Như vậy, precision của nó là 56% và 65%. Nhiều tiếng thừa đến từ những đoạn mà S2 lặp đi lặp lại một cụm từ. Nếu bỏ những đoạn đó, các con số là 0,8 và 0,4. Một số có thể là tiếng ngập ngừng thật mà người chép lời đã bỏ qua. Với người L2, S2 viết thừa nhiều hơn làm mất. Vì vậy, nếu chỉ đếm “um” và “uh” trong đầu ra của nó, con số sẽ quá cao, dù một phần tư số tiếng được đánh dấu bị thiếu.

*Các hệ thống khác.* S3 và S4 cũng không cho thấy chênh lệch rõ ràng, nhưng theo protocol không được gọi mức chênh của chúng là nhỏ. Khoảng tin cậy của S3 nằm gọn trong ±10, nhưng S3 bỏ sót dưới 20% ở cả hai nhóm, nên chênh lệch có ít chỗ để lộ ra. Khoảng tin cậy của S4 thì quá rộng (@gaps). S1 bỏ sót phần lớn tiếng ngập ngừng ở mọi nhóm, và mức chênh là +5,9 điểm (−0,1 đến 11,8; p = 0,053). Khi đã gần chạm trần như vậy, một mức chênh nhỏ tính bằng điểm lại là lớn xét tương đối: S1 giữ được 6,4% tiếng ngập ngừng của L2 và 12,3% của N1. Ba trong tám phép kiểm độ vững của nó loại trừ số 0: gộp “um” và “uh”, thang log-odds và mô hình hỗn hợp. Theo protocol, kết quả này vẫn là chưa kết luận được.

*Các từ khác và kiểm định phụ.* S2 nhận dạng các từ khác của người L2 kém hơn: tỷ lệ lỗi từ, không tính tiếng ngập ngừng, là 22,5% ở L2, 18,2% ở N1 và 26,3% ở N2. Cả bốn hệ thống cũng bỏ sót “a” và “the” của người L2 nhiều hơn của N1. Ở S2, mức chênh của “um” và “uh” nhỏ hơn mức này 0,51 trên thang log-odds (khoảng tin cậy 95% từ 0,04 đến 0,98), nhưng khác biệt đó không còn đạt sau khi hiệu chỉnh cho hai kiểm định (p = 0,074). Ở S4, không phải hệ thống chính, thì đạt: 0,72 (0,18 đến 1,25; p = 0,023). Chênh lệch N2 trừ N1 ở S2 là +3,3 điểm (−6,7 đến 13,3), chưa kết luận được.

*Độ vững.* Với S2, cả tám phép kiểm của H1 đều có số 0 nằm trong khoảng tin cậy 95%, và khoảng 90% nằm trong ±10 điểm ở cả sáu phép kiểm tính bằng điểm. Phần còn lại ở Phụ lục A.

= 4. Một kho ngữ liệu khác cho kết quả theo chiều khác

Một nghiên cứu có đăng ký trước của #cite(<dang2026>, form: "prose") chạy cùng bốn mô hình này trên AMI, một kho ngữ liệu ghi âm cuộc họp, với 84 người bản ngữ và 106 người không bản ngữ. Bài báo chưa công khai. Những gì sau đây lấy từ các bảng đã công bố, trong đó so sánh này được ghi là thăm dò. Với tiếng ngập ngừng cùng loại, Whisper large-v3 với một prompt khác giữ được ít hơn 7,5 điểm ở người không bản ngữ (khoảng tin cậy 95% từ 2,4 đến 12,2). Mức chênh là 6,1 điểm (1,4 đến 10,9) với CrisperWhisper 2.0 và 7,7 (2,1 đến 13,1) với mô hình Switchboard. Whisper không có prompt chỉ giữ được 3% tổng số tiếng ngập ngừng, và mức chênh là 2,0 (1,0 đến 3,0). Khi bỏ các đoạn nói chồng, ba mức chênh đầu giảm còn 5,2 (0,2 đến 9,6), 1,8 (−0,8 đến 4,6) và 4,4 (0,7 đến 8,2).

Hai nghiên cứu đếm khác nhau. Ở nghiên cứu kia, “um” bị viết thành “uh” là bị mất, và “mm” và “mhm” được tính là tiếng ngập ngừng. Bản ghi âm, nhóm người bản ngữ và prompt cũng khác. Các khoảng tin cậy chồng lên nhau, nên hai kết quả không mâu thuẫn hẳn, nhưng kết quả của họ nghiêng về việc có chênh lệch, còn kết quả của tôi gần bằng 0. Không nên cho rằng mức chênh gần 0 của Whisper có prompt trên EdAcc cũng đúng ở nơi khác.

= 5. Những gì giới hạn kết quả

*Kết quả phụ thuộc vào bản chép lời.* Tôi nghe 102 đoạn ngắn mà không thấy bản chép lời hay nhóm. Trong 42 đoạn không được đánh dấu có tiếng ngập ngừng, tôi nghe thấy ở 2 đoạn, nên không có dấu hiệu khác biệt giữa các nhóm. Nhưng tôi cũng chỉ nghe thấy ở 28 trong 60 đoạn mà bản chép lời có ghi. Trong tập chạy thử, ít nhất một trong ba hệ thống S2, S3 và S4 cũng viết ra 90% số tiếng được đánh dấu. Điều này ủng hộ bản chép lời ở một mức nào đó, nhưng các hệ thống có thể mắc cùng một lỗi, và tôi không biết người nghe hay bản chép lời sai ở 32 đoạn còn lại. Giả sử bản chép lời thiếu nhiều tiếng ngập ngừng tới mức tối đa mà phép kiểm chưa loại trừ được, S2 bỏ sót hết và tất cả nằm ở một nhóm, thì mức chênh có thể thấp tới −29 điểm hoặc cao tới +22. Hai cực này nằm xa ngoài biên. Cách ghi cũng quan trọng: một âm được viết là “um” hay “uh” có thể phần nào tùy người chép, và ước lượng chính dựa vào sự phân biệt đó.

*Kết quả chỉ nói về một hệ thống.* Protocol chỉ cho phép phát biểu về các hệ thống nhận dạng nói chung nếu S2 và S4 cùng cho thấy một chênh lệch rõ ràng theo cùng chiều. Điều đó không xảy ra. Kết quả chính là về Whisper với một prompt cụ thể, không phải cách nó thường được chạy. Với Whisper nguyên bản, ước lượng cần xem là của S1, và nó nghiêng về phía bỏ sót nhiều hơn ở người L2.

*Cách chia nhóm là một lựa chọn.* Tôi đặt các nhóm trước khi có kết quả, nhưng vẫn có thể chia khác, và tiếng mẹ đẻ không cho biết một người nói tiếng Anh giỏi tới đâu. Sau khi thấy kết quả, tôi làm lại kiểm định chính khi bỏ hai người Nam Phi, và khi gộp N1 với N2 thành một nhóm bản ngữ. Với S2, mức chênh vẫn nhỏ: −1,1 điểm (−8,1 đến 6,0) và −1,6 (−7,0 đến 3,8). Với S1, cả hai khoảng tin cậy đều không chứa số không: +6,8 điểm (0,6 đến 13,1) và +4,6 (0,5 đến 8,7). Hai phép kiểm này được thêm sau, nên theo protocol S1 vẫn là chưa kết luận được.

*Khớp do tình cờ.* Một số tiếng viết thừa có thể tình cờ khớp với một tiếng thật. Sau khi thấy kết quả, tôi thử tính một tiếng đã giữ là bỏ sót nếu cả hai từ bên cạnh đều không khớp. Tỷ lệ bỏ sót thô tăng từ 22,6% lên 25,0% ở N1 và từ 24,5% lên 27,9% ở L2. Mức chênh thô vì thế rộng thêm một điểm. Phép kiểm này không phát hiện được tiếng viết thừa nằm cạnh một từ đúng.

*Dữ liệu quan sát.* Chất lượng ghi âm, chủ đề và phong cách nói cũng khác nhau giữa những người nói. Nghiên cứu này mô tả những gì hệ thống viết ra so với một bản chép lời. Nó không đo tác hại đối với người dùng. Trong tám cuộc trò chuyện giữa một người L2 và một người N1, mức chênh trung bình là +0,9 điểm.

= 6. Kết luận

So với bản chép lời của EdAcc, trên 100 từ, Whisper có prompt làm mất số tiếng ngập ngừng của người L2 nhiều gấp khoảng hai lần của người nói các biến thể tiếng Anh của Anh, Mỹ, Ireland và Nam Phi. Mức chênh trung bình về tỷ lệ bỏ sót, với hai từ có trọng số bằng nhau, gần bằng 0 và đạt tiêu chí cho mức chênh nhỏ hơn 10 điểm. Phần mất nhiều hơn chủ yếu đến từ việc dùng “uh” nhiều hơn, từ mà hệ thống này bỏ sót nhiều hơn “um”. Trên một kho ngữ liệu khác, chính những mô hình này lại bỏ sót nhiều tiếng ngập ngừng cùng loại hơn ở người không bản ngữ. Vì vậy, ai kiểm tra một hệ thống nhận dạng về kiểu bất công này nên báo cáo ba điều cho mỗi nhóm và mỗi từ: từ đó được dùng bao nhiêu, bị bỏ sót bao nhiêu, và được viết ra bao nhiêu lần khi bản chép lời không có. Bước tiếp theo là lặp lại nghiên cứu với Whisper không có prompt, trên những người nói mới, với bản chép lời được nhiều hơn một người nghe có đào tạo kiểm lại.

#set text(size: 8.8pt)
*Mã nguồn và dữ liệu.* Kho mã có mã nguồn, test, protocol đã khóa và mã băm của nó, các thay đổi sau khi khóa và kết quả tổng hợp. Kho không chứa âm thanh hay bản chép lời theo từng đoạn. EdAcc có giấy phép CC BY-SA. CrisperWhisper 2.0 có giấy phép cho nghiên cứu phi thương mại.

*Việc dùng công cụ AI.* Tác giả đề xuất hướng nghiên cứu, chọn câu hỏi, đặt các nhóm người nói và duyệt protocol. Tác giả cũng tự nghe 102 đoạn ghi âm, không thấy bản chép lời hay nhóm, để kiểm tra bản chép lời chuẩn. H2 đến H4, biên 10 điểm và cách diễn đạt câu hỏi là gợi ý của các công cụ AI, được tác giả chấp nhận. Theo yêu cầu của tác giả, Claude (Anthropic) đưa ra các lựa chọn thiết kế còn lại, viết mã, chạy các mô hình và phân tích, rồi soạn và sửa bài này. Các công cụ AI khác được dùng để góp ý về thiết kế và các bản nháp.

#[
  #set par(justify: false, leading: 0.48em, spacing: 0.55em)
  #set text(size: 8pt)
  #bibliography("../references.bib", title: text(size: 10.5pt)[Tài liệu tham khảo], style: "apa")
]

#pagebreak()
#set page(columns: 1)
#set text(size: 9.5pt)
#set par(justify: false)
#show figure: set block(breakable: false)
#show table: set text(size: 8.6pt)

= Phụ lục A. Toàn bộ kết quả theo kế hoạch

Protocol yêu cầu báo cáo các kết quả này dù chúng cho thấy điều gì. Các dòng ghi “thêm sau” không có trong kế hoạch. Các bảng được sinh từ tệp kết quả. Khoảng tin cậy là 95%, và chênh lệch được tính trước khi làm tròn.

#let checks = (
  ("um_and_uh_pooled", [Gộp “um” và “uh”]),
  ("segments_under_30_s", [Chỉ đoạn dưới 30 giây]),
  ("without_overlap", [Chỉ đoạn không có nói chồng]),
  ("without_repetition_loops", [Bỏ các đoạn bị lặp cụm từ]),
  ("loops_counted_as_missed", [Coi mọi tiếng trong các đoạn đó là bỏ sót]),
  ("speakers_with_5_of_each", [Chỉ người có ít nhất 5 lần mỗi từ]),
)
#figure(
  table(
    columns: (2fr, 1fr, 1fr, 1fr, 1fr), align: (left, right, right, right, right),
    rule, [], ..systems.map(s => [#s]), table.hline(stroke: 0.3pt),
    [*H1, ước lượng chính (điểm)*], ..systems.map(s => points(main.at(s).tests.H1)),
    [chỉ “um”], ..systems.map(s => points(main.at(s).h1_by_type.um)),
    [chỉ “uh”], ..systems.map(s => points(main.at(s).h1_by_type.uh)),
    ..checks.map(((key, name)) => (name, ..systems.map(s => points(main.at(s).robustness_H1.at(key))))).flatten(),
    [Trung bình 8 cuộc giữa L2 và N1], ..systems.map(s => num(100 * main.at(s).within_mixed_conversations.mean_gap, sign: true)),
    [Thêm sau: bỏ người Nam Phi (điểm)], ..systems.map(s => points(regrouped.at(s).without_south_african.gap)),
    [Thêm sau: L2 trừ mọi người bản ngữ (điểm)], ..systems.map(s => points(regrouped.at(s).all_native_together.gap)),
    table.hline(stroke: 0.3pt),
    [Thang log-odds], ..systems.map(s => odds(main.at(s).robustness_H1.log_odds_scale)),
    [Mô hình hỗn hợp, log tỷ số odds (p)], ..systems.map(s => {
      let m = main.at(s).robustness_H1.mixed_model.groupL2
      [#num(m.log_odds_ratio, digits: 2, sign: true) (#num(m.p, digits: 3))]
    }),
    table.hline(stroke: 0.3pt),
    [*H3, thang log-odds*], ..systems.map(s => odds(main.at(s).tests.H3)),
    [p sau hiệu chỉnh Holm], ..systems.map(s => num(main.at(s).holm_p.H3, digits: 3)),
    [Mức chênh của “a” / “the”, thang log-odds], ..systems.map(s => {
      let g = main.at(s).gap_by_word_log_odds
      [#num(g.a, digits: 2, sign: true) / #num(g.the, digits: 2, sign: true)]
    }),
    [*H4, N2 trừ N1 (điểm)*], ..systems.map(s => points(main.at(s).tests.H4)),
    [p sau hiệu chỉnh Holm], ..systems.map(s => num(main.at(s).holm_p.H4, digits: 3)),
    rule,
  ),
  caption: [Các kiểm định và phép kiểm độ vững. Chênh lệch là L2 trừ N1 trừ khi ghi khác. Hiệu chỉnh Holm được áp dụng trong từng hệ thống.],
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
    [“um” bị bỏ sót, %], ..three(g => pct(g.miss_rate.um.estimate)),
    [“uh” bị bỏ sót, %], ..three(g => pct(g.miss_rate.uh.estimate)),
    ..("um", "uh").map(k => ("swapped", "replaced", "deleted").map(w => (
      [“#k” #if w == "swapped" [bị viết thành “#(if k == "um" { "uh" } else { "um" })”] else if w == "replaced" [bị thay bằng từ khác] else [bị xóa], % tổng số],
      ..three(g => share(g.outcomes, k, w))))).flatten(),
    [Tiếng ngập ngừng viết thừa trên 100 từ], ..three(g => num(g.invented_per_100_words, digits: 2)),
    [Precision của tiếng ngập ngừng, %], ..three(g => num(100 * g.output_pauses_matched, digits: 0)),
    [Số đoạn bị lặp cụm từ], ..three(g => str(g.segments_with_loops)),
    [Tỷ lệ lỗi từ, không tính tiếng ngập ngừng, %], ..three(g => pct(g.wer_without_filled_pauses)),
    rule,
  ),
  caption: [Kết quả của từng hệ thống theo nhóm. Hai dòng đầu là trung bình có trọng số theo người nói. Các dòng khác được gộp trên mọi từ của nhóm.],
)

#let e = extra.planned
#let row(key, first, second) = {
  let r = e.at(key)
  (first, second, [#pct(r.miss_rate.at(0)) / #pct(r.miss_rate.at(1))], points(r.gap))
}
#figure(
  table(
    columns: 4, align: (left, left, right, right), column-gutter: 1em,
    rule, [Nhóm thứ nhất (số người)], [Nhóm thứ hai], [Bỏ sót, %], [Chênh lệch, điểm], table.hline(stroke: 0.3pt),
    ..row("L2_with_US_or_British_accent_label_vs_other_L2", [L2, giọng được ghi là Mỹ hoặc Anh (10)], [L2 còn lại (52)]),
    ..row("L2_without_that_label_vs_N1", [L2 không có nhãn đó (52)], [N1 (25)]),
    ..row("Vietnamese_vs_other_L2", [L2, tiếng mẹ đẻ là tiếng Việt (8)], [L2 còn lại (54)]),
    ..row("women_vs_men_in_N1", [N1, nữ (11)], [N1, nam (13)]),
    ..row("women_vs_men_in_L2", [L2, nữ (29)], [L2, nam (33)]),
    rule,
  ),
  caption: [Các so sánh thăm dò cho S2. Mọi khoảng tin cậy đều chứa 0 và không rút ra kết luận nào. Một người N1 có mục giới tính khác không nằm trong so sánh nữ và nam.],
)

= Phụ lục B. Chi tiết phương pháp

#figure(
  table(
    columns: 6, align: (left, right, right, right, right, right), column-gutter: 1em,
    rule, [Tập chính], [Số người], [Số từ], [“um”], [“uh”], [Số người có từ 5 “um” / “uh” trở lên], table.hline(stroke: 0.3pt),
    ..groups.map(g => {
      let c = counts.at(g)
      (g, str(c.speakers), thousands(c.words), thousands(c.um), thousands(c.uh), str(c.speakers_5_um) + " / " + str(c.speakers_5_uh))
    }).flatten(),
    rule,
  ),
  caption: [Nội dung bản chép lời chuẩn của tập chính, không gồm tập chạy thử.],
)

*Trọng số người nói.* _n_ là số lần người đó dùng từ đang xét, nên “um” và “uh” có trọng số riêng, và người không bao giờ dùng một từ thì không nằm trong trung bình của từ đó. Hằng số 0,15 được chốt trong protocol. Nó thể hiện mức giống nhau giả định giữa các tiếng ngập ngừng của cùng một người: nếu bằng 0, mỗi tiếng ngập ngừng được tính như nhau; nếu bằng 1, mỗi người được tính như nhau.

*Mức sử dụng và tỷ lệ bỏ sót.* Với mỗi từ, gọi _u_ là số lần dùng trên 100 từ và _m_ là tỷ lệ bị bỏ sót, gộp trong cả nhóm. Số bị mất là _u_ · _m_. Phần chênh do mức sử dụng là hiệu của hai _u_ nhân với trung bình của hai _m_, còn phần do tỷ lệ bỏ sót là hiệu của hai _m_ nhân với trung bình của hai _u_. Các phần được cộng lại cho “um” và “uh”, và không còn phần dư. Khoảng tin cậy dùng cùng cách bootstrap như H1.

*Căn khớp.* Cả hai văn bản được đổi thành chữ thường, bỏ dấu câu, và đưa số cùng dạng rút gọn về một cách viết. Chèn, xóa và thay thế có chi phí bằng nhau. Trong các cách căn khớp có cùng chi phí, tôi dùng cách ghép được nhiều tiếng ngập ngừng với tiếng ngập ngừng nhất. Vì vậy, “um” được viết thành “uh”, hoặc ngược lại, vẫn tính là giữ được.

*Đoạn bị lặp.* Một đoạn bị coi là lặp nếu trong đầu ra có một cụm tối đa tám từ xuất hiện ít nhất sáu lần liên tiếp mà bản chép lời không có. Quy tắc này và cả hai cách xử lý những đoạn đó đều nằm trong kế hoạch.

*Phép kiểm nghe.* Các đoạn dài 1 đến 10 giây, mỗi nhóm 34 đoạn: 20 đoạn có tiếng ngập ngừng trong bản chép lời và 14 đoạn không có. Người nghe, cũng là tác giả, nghe thấy ở 9 (N1), 11 (N2) và 8 (L2) trong 20 đoạn, và ở 0, 1 và 1 trong 14 đoạn. Người nghe vẫn nghe được giọng, nên việc giấu nhóm không trọn vẹn.

*Trường hợp cực đoan.* Lấy cận trên 95% của tỷ lệ đoạn có tiếng ngập ngừng chưa được đánh dấu, nhân lên cho mọi đoạn dài 1 đến 10 giây, rồi chia cho tỷ lệ tiếng đã đánh dấu mà người nghe nhận ra (28 trên 60). Kết quả cho phép tối đa 0,62 tiếng chưa đánh dấu trên mỗi tiếng đã đánh dấu ở N1 và 0,42 ở L2. H1 được tính lại khi coi tất cả các tiếng này là bị bỏ sót, một lần chỉ ở N1 (−29 điểm) và một lần chỉ ở L2 (+22 điểm).

*Protocol và phiên bản.* Protocol được khóa ngày 23 tháng 12 năm 2026. Kho mã có protocol cùng mã băm SHA-256, phiên bản chính xác của các mô hình và dữ liệu, phiên bản các gói phần mềm, và danh sách mọi thay đổi sau khi khóa.
