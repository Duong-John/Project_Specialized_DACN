# Những công việc sẽ thực hiện

0. [BẮT BUỘC - QUAN TRỌNG] Đọc kỹ lại Thesis tại [Thesis Core](../../Docs/Thesis/Plan110.pdf) để nắm rõ bài toán nghiên cứu chúng ta sẽ làm, sau đó chuyển đổi nội dung thành file "Plan110.md" (nếu chưa có phiên bản Mardown tương ứng trong [Thesis Markfdown](../../Docs/Thesis/)) và lấy đó làm Core để ta có thể dễ dàng điều chỉnh sau này.

1. Survey:
    + Làm rõ cơ sở khoa học của các Features được định nghĩa trong Thesis, bằng cách Survey những bài toán liên quan được người dùng chỉ định hoặc người dùng đề xuất tìm kiếm trên Internet để xem chúng trong những Paper đó được mô hình hóa, được định nghĩa tường minh như thế nào ?
    + Vì phải làm rõ các Features đó "được tính" như thế nào, nên phải càng đào sâu hơn là họ có dùng những framework, công thức, mô hình nào được trích dẫn trong Paper đó không, tập hợp chúng lại và trả lời.
    + Ngoài việc phân tích Paper, thì cũng đọc phân tích của người dùng về Paper đó, cụ thể là phần folder tiếp theo.
    + Folder làm việc chính:
        - Thư mục chưa Paper: [Những Paper Flag](../../Docs/Paper/). Đây là những Paper chính ta sẽ xoay quanh. Tên của các file PDF là mã số kèm với tên bài báo. Sau này nếu có tìm thêm Paper thì sẽ đặt ở đây.
        - Nhận xét người dùng: [User tự phân tích Paper](../../Docs/User_Analyze_Paper/). Tên của các File Markdown là "user_analyze_*" mà đi kèm với tên Paper phân tích tương ứng
        - Kết quả xác minh, phân tích của bạn khi làm rõ Paper, và User Analyze: [Agent phân tích](../../Docs/Agent_Analyze_Paper/). Tên của file sẽ là "agent_analyze_*" kèm với tên paper như PDF Paper. 

2. Phương pháp luận:
    2.1. Tổng hợp Survey - So sánh chéo:  trên các file Markdown mà Agent đã khảo sát tại [Agent phân tích](../../Docs/Agent_Analyze_Paper/), để tổng hợp lại các State ở từng bài được mô hình hóa như thế nào và so sánh các bài báo, cụ thể như sau. Kết quả của phần này sẽ được đặt trong [Kết quả phân tích - so sánh](../../Docs/Methodology/Cross_Analogy_Results/)
        a) Tạo một ma trận với các hàng là từng bài báo, các cột là 8 State, và liệt kê các State trong các bài được định nghĩa như thế nào để trực quan hóa. (Vẫn viết bằng Markdow hoặc vẽ trên Markdown). Đặt tên file "Discrete_Analogy.md"
        b) Tạo một ma trận vuông, với các hàng, các cột là các bài báo. Hàng x cột y, ứng với bài báo x định nghĩa State đó khác như thế nào với bài báo y. (QUAN TRỌNG). Đặt tên file "Cross_Analogy.md"
        c) Tạo một ma trận vuông như phần b), nhưng là để liệt kê các loại đồ thị DAG mà bài báo dùng là gì: tĩnh/động, loại (ReAct,...), và các Benchmark, Dataset, code tự viết,... (QUAN TRỌNG) => Dataset là quan trọng. Đặt tên file là "Data_Benchmark.md"
        d) Cũng như phần c) và phần b), nhưng là để xem có những bài báo nào đã nhắc đến bài báo nào trong nội bộ tập những Paper chúng ta đã Survey. Đặt tên file là "Cross_Cited.md"
        e) Tạo một bản với hàng là các Paper, và 1 cột là các mô hình Simulator hay công thức quan trọng có dùng (Ý ở đây là liệt kê những mô hình như Roofline hay Proxy Model, mô phòng T_Tool kiểu vậy, không phải quá trực tiếp là công thức mô hình hóa State nhé), và 1 cột là những bài học từ Paper có thể áp dụng. Đặt tên file là "Other_Methods.md"
    2.2. Vẫn lấy [Thesis Markfdown](../../Docs/Thesis/) làm chủ đạo, chúng ta sẽ cần thảo luận về một số vấn đề để tiến tới tìm những State nào là "Minimal" một cách khoa học, và thuyết phục, kết quả đặt trong [Thảo luận làm rõ](../../Docs/Methodology/Resolution/)
        a) Từ ma trận ở phần "Tổng hợp Survey - So sánh chéo", vấn đề là: Các State hiện tại ở những bài toán đang được mô hình hóa một cách khác nhau, vậy cần thảo luận cực kỳ kỹ với người dùng, một cách phản biện và khoa học, tiền lệ, về việc làm sao để bài toán ta mô hình, hoặc mượn các cách mô hình sao cho đại diện thống nhất chung giữa các bài báo đã Survey. Hoặc là chúng ta lại tự định nghĩa các State tùy ý nhưng có cơ sở từ những bài báo trên. Bởi vì định nghĩa State là một chuyện, và ráp chúng lại thành Scheduler (như thế nào) là 1 chuyện ? (QUAN TRỌNG). Đặt tên file là "Methodology_Resolution.md"
        b) Về vấn đề Dataset nói chung từ phần c) của 2.1: Nếu Dataset chưa có sẵn có thông số các State thì nên formalize như thế nào ? Trường hợp dùng những bộ sinh thì cũng phân tích. Phần b) này có ý trong Giai đoạn 1 theo Thesis. Phần này bạn có thể ra Internet và khảo sát, và nếu ra Internet, chỉ cần trả về đường dẫn hợp lệ, ví dụ mặt mũi đại điện Dataset như thế nào, còn lại nếu chốt tui sẽ tự tải về sau. Đặt tên file là "Dataset_Benchmark_Resolution.md"
        c) Về vấn đề Simulator, phần này chúng ta cần xây dựng, hoặc dùng những Simulator sẵn để profilling hay chạy Abalation. Tui có suggestion là LLMServingSim. Hoặc chúng ta có thể thử tìm các bài khác ? Vì chúng ta sẽ chưa chạy trên phần cứng thật trong giai đoạn này. Phần này cũng sẽ cần xem xét phần e) của 2.1 nên ta có thể tham khảo với 1 số công cụ mà bài báo trước đã dùng. Phần c) này là Giai đoạn 1 theo Thesis. Đặt tên file là "Simulator_Resolution.md"
        d) Từ "Methodology_Resolution.md", "Dataset_Benchmark_Resolution.md" và "Simulator_Resolution.md", chúng ta sẽ đối sánh lại với Thesis để rà soát xem 3 file Markdown Resolution này của chúng ta đã bao phủ xong Thesis chưa, có những điểm nào cần bổ sung, có những điểm nào cần lưu ý, có những điểm nào cần điều chỉnh trong 3 file Resolution hay trong chính file Thesis, lưu ý là rà soát từ đầu tới cuối nhé. Remind là chuyên đề gốc mà Thesis hướng tới một cách chung nhất, là "Nghiên cứu và phát triển giải thuật lập lịch dựa trên đặc điểm thực thi của workflow AI agent trên hạ tầng tính toán hiệu năng cao" nhé. Chỉ ghi thành file "Self_Review.md" khi người dùng yêu cầu.

3. Hiện thực:
    Phần hiện thực sẽ bao gồm 2 công việc chính: Hiện thực kiểm tra sơ và viết tài liệu sơ về hiện thực. Thư mục bạn ghi tài Document đặt tại [Technical Document](../../Docs/Techincal_Docs/)
    Khi hiện thực, phải tạo môi trường venv và requirements.txt
    3.1. Hiện thực chuẩn bị cho Dataset và các thông số cần thiết cho Simulator, bám sát [Data Benchmark Resolution](../../Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md) và [Simulator Resolution](../../Docs/Methodology/Resolution/Simulator_Resolution.md). Lưu ý: bạn không thủ công đọc và ghi từ một Dataset sang cái của chúng ta, mà bạn phải code ra file tường minh. Không cần thiết kế testcase mà chỉ đọc logic code để kiểm tra nếu cần. Song song với hiện thực, chúng ta sẽ cần Document cho cách hiện thực đó:
        + Về những thư mục liên quan đã tải: [WfInstances](../../Dataset/WfInstances/) là repo đã tải từ Github và [BurstGPT](../../Dataset/BurstGPT/) trong đó hiện tại có "BurstGPT_3.csv" đã tải từ tag 2.0 từ Github. Source code sẽ nằm đặt tại [Source code](../../Dataset/) luôn ngang cấp với WfInstances và BurstGPT.
        + Về BurstGPT, dạng bảng nó là CSV cụ thể các dòng đầu: 
        ```
            Timestamp,Session ID,Elapsed time,Model,Request tokens,Response tokens,Total tokens,Log Type
            19440110.0,1722ac82-0a46-4bf0-aa08-89794e7a2b3f,43,GPT-4,906,446,1352,Conversation log
            19440161.0,d5983bf9-4b48-497b-892b-a58995247443,2,ChatGPT,36,29,65,Conversation log
        ```
        + Với WfInstances. bạn hãy đọc qua thư mục để rõ về cấu trúc thành phần.
        + Sau khi rõ WfInstances vả BurstGPT thì mới tiến hành code/hiện thực theo kế hoạch
        + Sau khi hiện thực, bạn không được tự ý chạy mà phải nói với người dùng để người dùng chạy thủ công. Phải tạo venv nhé: data_venv
        + Document thiết kế cần ghi lại sẽ đặt tại [Technical Document](../../Docs/Techincal_Docs/Dataset/) với tên là "Dataset_Implementation.md"
    3.2. Hiện thực chỉnh sửa cho Simulator để hiện thực Scheduler đã định nghĩa trong [Methodology Resolution](../../Docs/Methodology/Resolution/Methodology_Resolution.md), bám sát [Data Benchmark Resolution](../../Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md) và [Simulator Resolution](../../Docs/Methodology/Resolution/Simulator_Resolution.md).ong song với hiện thực, chúng ta sẽ cần Document cho cách hiện thực đó. Không ghi testcase mà chỉ cần check logic code.
        + Về những thư mục đã tải: mã nguồn Vidur tại [Vidur](../../Simulator/vidur/)
        + Với Vidur, bạn hãy đọc qua thư mục để nắm rõ thư mục của Vidur và các thành phần, sau mới mới tiến hành code/hiện thực
        + Sau khi hiện thực, bạn không được tự ý chạy mà phải nói với người dùng để người dùng chạy thủ công. Phải tạo venv nhé: vidur_venv
        + Document thiết kế cần ghi lại sẽ đặt tại [Vidur Technical Document](../../Docs/Techincal_Docs/Simulator/vidur/) với tên là "Vidur_Implementation.md"
        + Bám theo Resolution ta đã đề ra, thì tôi lưu kết, kết quả chạy được thì sẽ được đặt tại [Results Vidur Simulator](../../Results/vidur/), trong đây ta sẽ tách ra thành nhiều folder là "Full_DAG" và folder "Partial_DAG"
    3.3. Với kết quả thí nghiệm tại [Results Vidur Simulator](../../Results/vidur/), nếu ta cần thực hiện bước phân tích số liệu, trực quan hóa, vân vân,... thì mã nguồn sẽ được đặt tại đó ngang cấp với thư mục "vidur" luôn.

4. Viết tài liệu:
    Thư mục tài liệu được viết được đặt tại [Tài liệu Latex Báo cáo](../../Docs/Latex/). Trong đó [Báo cáo các chương](../../Docs/Latex/chapters/) là nơi chứa nội dung latex các chương và các mục nhỏ, còn [Thư mục hình ảnh](../../Docs/Latex/figures/) là nơi chứa các hình ảnh có thể được dán vào Latex.
    4.1. Nội dung hiện thực theo priority:
        - Hiện thực theo yêu cầu trực tiếp từ người dùng cung cấp, nếu không rõ thì phải hỏi lại.
        - Hiện thực theo các phần được chú thích trong các file Latex mà có cú pháp bắt đầu với "% [UPDATE] <nội dung>"
    4.2. Văn phong, phong cách viết:
        - KHÔNG ĐƯỢC dùng những từ ngữ tiếng Việt mang tính gộp từ, hoặc từ hiếm, từ lạ, hoặc quá văn chương.
        - VẪN ĐƯỢC PHÉP dùng các thuật ngữ, tuy nhiên, những cái nào mà mang tính học thuật của riêng 1 paper nào, hay quá chuyên sâu thì PHẢI có 1 câu giải thích gọn nhẹ dễ hiểu về nó ngay kế bên.
        - PHẢI TUÂN THEO cấu trúc có sẵn trong file Latex, không thêm các mục lớn, mục nhỏ, chỉ thay đổi nội dung trong mục lớn, mục nhỏ hoặc tên của mục lớn, mục nhỏ đó.
        - Không được dùng cách dấu như ";" chấm phẩy hay "-" gạch ngang
        - Sau khi điều chỉnh, bạn hãy để lại một chú thích tại phần đó với cú pháp "[FIX] <nội dung>" để tôi kiểm tra.
    4.3. Độ xác thực:
        - Với những phần mà có nhắc đến tài liệu tham khảo mà nằm trong phạm vi bạn cần chỉnh, phải kết hợp với [Thư mục phân Paper](../../Docs/Paper/) và [Thư mục phân tích Survey các Paper](../../Docs/Agent_Analyze_Paper/) để nắm dược ngữ cảnh và làm rõ, ghi tiếp, điều chỉnh nội dung để tránh lỗi
        - Với những nhiệm vụ liên quan đến bổ sung số liệu, hình ảnh minh họa số liệu, dạng bảng thì:
            + Với hình ảnh, khi cần dán hình ảnh, thì lấy hình ảnh từ: [Thư mục hình ảnh đã chốt cho Latex](../../Docs/Latex/figures/), và từ các hình ảnh nó mới tiến hành nhận xét, hoặc ghi nội dung nếu cần.
            + Với những tác vụ liên quan đến bổ sung bảng, số liệu, thì lấy tại: [Thư mục CSV](../../Results/analysis_outputs/tables/) và từ những số liệu này mới tiến hành nhận xét, hoặc ghi nội dung nếu cần.
    4.4. Phạm vị làm việc:
        - KHÔNG ĐƯỢC ĐỌC HOẶC MỞ các file biên dịch của Latex vì nó sẽ tốn token, tốn thời gian vì không cần thiết, các file đó sẽ có đuôi như .aux, .bbl, .blg, .fdb_latexmk, .fls, .lof, .log, .lot, .out, .synctex.gz, .toc
>Lưu ý: Hiện tại chỉ có 2 nhiệm vụ là 0., 1., 2. và 3. và những nhiệm vụ khác sẽ được cập nhật sau khi người dùng tuyên bố đi tiếp