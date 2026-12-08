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
        a) Từ ma trận ở phần "Tổng hợp Survey - So sánh chéo", vấn đề là: Các State hiện tại ở những bài toán đang được mô hình hóa một cách khác nhau, vậy cần thảo luận cực kỳ kỹ với người dùng, một cách phản biện và khoa học, tiền lệ, về việc làm sao để bài toán ta mô hình, hoặc mượn các cách mô hình sao cho đại diện thống nhất chung giữa các bài báo đã Survey. Hoặc là chúng ta lại tự định nghĩa các State tùy ý nhưng có cơ sở từ những bài báo trên. Bởi vì định nghĩa State là một chuyện, và ráp chúng lại thành Scheduler (như thế nào) là 1 chuyện ? (QUAN TRỌNG). Đặt tên file là "State_Normalized_Resolution.md"
        b) Về vấn đề Dataset nói chung từ phần c) của 2.1: Nếu Dataset chưa có sẵn có thông số các State thì nên formalize như thế nào ? Trường hợp dùng những bộ sinh thì cũng phân tích. Phần b) này có ý trong Giai đoạn 1 theo Thesis. Đặt tên file là "Dataset_Benchmark_Resolution.md"
        c) Về vấn đề Simulator, phần này chúng ta cần xây dựng, hoặc dùng những Simulator sẵn để profilling hay chạy Abalation. Tui có suggestion là LLMServingSim. Hoặc chúng ta có thể thử tìm các bài khác ? Vì chúng ta sẽ chưa chạy trên phần cứng thật trong giai đoạn này. Phần này cũng sẽ cần xem xét phần e) của 2.1 nên ta có thể tham khảo với 1 số công cụ mà bài báo trước đã dùng. Phần c) này là Giai đoạn 1 theo Thesis. Đặt tên file là "Simulator_Resolution.md"
        d) Làm rõ Giai đoạn 2 theo Thesis là ý gì ? (Chỉ thảo luận, ghi file khi người dùng Yêu cầu)
        e) Sau khi mọi thứ đã tường minh thì mới tiến hành giai đoạn 3 theo Thesis là Abalation Study và xác định Minimal State. (Chỉ thảo luận, ghi file khi người dùng yêu cầu)
        
>Lưu ý: Hiện tại chỉ có 2 nhiệm vụ là 0., 1. và 2. và những nhiệm vụ khác sẽ được cập nhật sau khi người dùng tuyên bố đi tiếp