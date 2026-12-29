# Phần 5: Định Hướng Future Work cho Đồ Án Tốt Nghiệp (ĐATN)

## Nhắc lại từ các phần trước

Ở **[Phần 3](./03_Quy_Trinh_Thi_Nghiem_Va_He_Thong.md)** và **[Phần 4](./04_Ket_Qua_Thuc_Nghiem.md)**, ta đã khép lại toàn bộ phạm vi thực nghiệm của Đồ án Chuyên ngành (ĐACN) tại Bước 4.1 trên một GPU mô phỏng (`1× NVIDIA A100 80GB`, `Meta-Llama-3-8B`):
- **Kiến trúc hiện thực sạch**: Phần mở rộng `Simulator/vidur_agentic/` vận hành qua 3 điểm can thiệp tách rời hoàn toàn khỏi lõi `Simulator/vidur/` gốc (quản lý workflow và tường lửa chống rò rỉ dữ liệu, sự kiện trễ công cụ theo cạnh `ToolCallCompleteEvent`, và sắp xếp lại hàng đợi trước khi giao cho Sarathi-Serve).
- **Những kết luận vững chắc đã đạt được**: Lập lịch mức workflow Họ 2 vượt trội các chính sách mức yêu cầu và đối chứng cũ ($\mathcal{L} = 1.7040$ so với `2.0000` của FIFO, $p = 3.52 \times 10^{-13}$), chỉ $1$ đến $2$ đặc trưng (`{P}`, `{W}`, `{P, W}`, `{R, W}`) đã thu hồi trên $99\%$ lợi ích ở chi phí thấp hơn nhiều, đặc trưng $D$ gây nhiễu cần bị loại bỏ, và trên nền sạch `{C, P, R, W}` ở Bước 4.1, hai cơ chế $U$ và $\rho_t$ đạt cải thiện có ý nghĩa thống kê ở `Partial-H1` (`+0.35%`, $p = 0.015$) và tăng lên `+1.54%` đến `+2.37%` ở Tầng 2 tải cao $\rho = 0.9$.
- **Bốn khoảng trống thực nghiệm và 11 giới hạn L1–L11**: Mọi kết quả ĐACN đều chạy trên mô phỏng một GPU (L4), mỗi cấu hình tối ưu đúng 1 seed trên 18/44 kịch bản hiệu chuẩn (L6, L7), bộ nhớ KV-cache chỉ bị chiếm tối đa **`9.5%` với `0` lần thu hồi bộ nhớ** (L8), và môi trường mô phỏng vẫn dùng dữ liệu công cụ tổng hợp, nhiễu độ dài đầu ra giả lập, cửa sổ nhìn trước giả lập và chưa có tái sử dụng tiền tố KV-cache (L2, L3, L5, L10).

Phần 5 này trình bày lộ trình phát triển ở mức định hướng chiến lược cho giai đoạn **Đồ án Tốt nghiệp (ĐATN)** theo đúng `Docs/Latex/chapters/c7_ke_hoach.tex`, `Docs/Latex/chapters/c8_ket_luan.tex` (§8.3) và `Docs/Thesis/Plan110.md` (§7.5, §9).

---

## 1. Bốn Khoảng Cách Giữa Hiện Trạng ĐACN và Mục Tiêu ĐATN

Theo phân tích tại `Docs/Latex/chapters/c7_ke_hoach.tex:10-17`, cả 4 mục tiêu đề ra ở Chương 1 (`Docs/Latex/chapters/c1_gioi_thieu.tex:44-50`) đều đã có bằng chứng định lượng ban đầu trong mô phỏng một GPU. Tuy nhiên, để tiến tới một giải pháp hoàn chỉnh cho hạ tầng tính toán hiệu năng cao thực thụ ở bậc ĐATN, nhóm xác định chính xác **4 khoảng cách** cần lấp đầy:

1. **Khoảng cách 1 (Áp lực bộ nhớ KV-cache chưa từng bị đẩy tới giới hạn, Giới hạn L8)**: Dù Bước 4.1 chứng minh cơ chế $U$ và $\rho_t$ đi đúng hướng kỳ vọng, mức cải thiện toàn cục vẫn nhỏ (dưới `0.45%`) một phần lớn vì mức chiếm bộ nhớ KV-cache chưa bao giờ vượt quá `9.5%` và chưa từng xảy ra thu hồi bộ nhớ. Vì vậy, thành phần áp lực bộ nhớ $\rho_t^{\text{KV}}$ (tỷ số khối KV-cache đang cấp phát trên tổng số khối VRAM, đã thiết lập ở [Phần 2](./02_Xay_Dung_Cong_Thuc.md)) và giả thuyết rằng chiết khấu theo $U$ giúp giảm tình trạng nhiều workflow dở dang ôm giữ KV-cache khi bộ nhớ khan hiếm vẫn chưa được kiểm chứng trong điều kiện khắc nghiệt.
2. **Khoảng cách 2 (Giới hạn một GPU mô phỏng, Giới hạn L4)**: Toàn bộ kết quả ĐACN mới dừng ở `1× A100 80GB`. Khi chuyển sang cụm nhiều GPU (`2×` hoặc `4×` GPU), bài toán xuất hiện thêm bộ định tuyến toàn cục (*Global Scheduler*) phân phối yêu cầu giữa các bản sao GPU, đòi hỏi kiểm chứng xem lợi thế của Họ 2 và tập trạng thái tối thiểu có giữ vững khi tải phân tán song song hay không.
3. **Khoảng cách 3 (Độ bất ổn từ việc tối ưu đơn seed, Giới hạn L6)**: Các cấu hình sát nhau trên đường biên Pareto ở Bước 2 và Bước 4 (như `{R, W}`, `{P, W}`, `{C, P, R, W}`) chỉ chênh lệch nhau khoảng `0.08%` đến `0.6%`. Do mỗi cấu hình mới chạy Optuna TPE với 1 seed duy nhất, ĐATN cần lặp lại nhiều seed để tách biệt đâu là chênh lệch thật sự, đâu là nhiễu ngẫu nhiên của bộ tối ưu.
4. **Khoảng cách 4 (Khoảng cách từ mô phỏng giả lập tới động cơ phục vụ thật, Giới hạn L2, L3, L5, L10)**: Các giả định về $T_{\text{tool}}$ tổng hợp, nhiễu $\hat{L}_{\text{out}}$ nhân nhân tạo, cửa sổ nhìn trước giả lập và việc Vidur thiếu cơ chế tái sử dụng tiền tố KV-cache (*Automatic Prefix Caching*) không thể khắc phục triệt để chỉ bằng mô phỏng, mà đòi hỏi phải triển khai một tầng định tuyến thực tế đứng trước động cơ phục vụ LLM thật.

---

## 2. Năm Cột Mốc Triển Khai cho Giai Đoạn ĐATN (M1–M5)

Tại Bảng 7.1 của `Docs/Latex/chapters/c7_ke_hoach.tex:19-45`, các hạng mục còn lại được sắp xếp thành **5 cột mốc (M1 đến M5)** theo đúng quan hệ phụ thuộc: ưu tiên hoàn tất các thí nghiệm mở rộng trong bộ mô phỏng trước (vốn sẵn sàng máy chủ ngay), sau đó mới chuyển sang xây dựng tầng định tuyến trên GPU vật lý thực tế.

| Cột mốc | Tên hạng mục & Nội dung cốt lõi | Giới hạn khắc phục | Điều kiện đầu ra & Kiểm tra | Phụ thuộc | Thời gian dự kiến |
| :--- | :--- | :---: | :--- | :--- | :---: |
| **M1** | **Đánh giá nhiều GPU và lặp nhiều seed** | L4, L6 | Có kết quả so sánh trên `1×`, `2×`, `4×` A100 trong bộ mô phỏng, đồng thời đo độ lệch chuẩn của bộ tối ưu qua nhiều seed để kiểm chứng chênh lệch dưới `1%` trên biên Pareto. | Kết quả Bước 4.1 từ ĐACN | 1 đến 2 tuần |
| **M2** | **Cấu hình có áp lực bộ nhớ KV-cache cao** | L8 | Thử nghiệm dùng mô hình LLM lớn hơn hoặc nâng trần kích thước mẻ (`batch_size_cap`) để đẩy KV-cache gần bão hòa và gây thu hồi bộ nhớ, kết luận đầy đủ vai trò của $\rho_t^{\text{KV}}$ và $U$. | Kết quả Bước 4.1 từ ĐACN | 1 đến 2 tuần |
| **M3** | **Tầng định tuyến trước vLLM hoặc SGLang** | L10 | Đóng gói Thuật toán 1 (`alg:family2_scheduler`) thành tầng định tuyến bên ngoài (*external HTTP queue router* theo lộ trình Giai đoạn E trong `Docs/Thesis/Plan110.md:157-159`), đọc thông tin luồng qua giao thức HTTP (`Client Tracking` kiểu KVFlow, tức theo dõi định danh phiên và bước tác nhân từ phía ứng dụng gửi yêu cầu) và nhận gợi ý cấu trúc thật từ khung chạy tác nhân (như cơ chế callback của LangChain mà SAGA sử dụng), đối chứng trực tiếp với FIFO trên cùng luồng yêu cầu. | Hoàn thành M1, M2 | 3 đến 5 tuần |
| **M4** | **Ước lượng độ dài đầu ra thực và vết công cụ thực** | L2, L3, L5 | Thay thế nhiễu giả lập bằng mô hình dự đoán độ dài đầu ra thật (hoặc thống kê theo vai trò tác nhân), đo thời gian công cụ thật từ khung tác nhân, và đánh giá hiệu năng khi động cơ bật tái sử dụng tiền tố KV-cache. | Hoàn thành M3 | 2 đến 4 tuần |
| **M5** | **Hoàn thiện báo cáo Đồ án Tốt nghiệp** | L1–L11 | Cập nhật toàn bộ kết luận, phạm vi bằng chứng và bảng giới hạn L1–L11 theo kết quả mới. | Hoàn thành M1–M4 | 4 đến 6 tuần |

---

## 3. Năm Nhóm Hướng Phát Triển và Mở Rộng Hệ Thống Dài Hạn

Song song với 5 cột mốc chính, `Docs/Latex/chapters/c8_ket_luan.tex:84-92` và `Docs/Latex/chapters/c7_ke_hoach.tex:46` hệ thống hóa toàn bộ không gian phát triển tương lai thành **5 nhóm công việc rõ ràng**:

1. **Nhóm 1 (Mở rộng hạ tầng mô phỏng: Nhiều GPU, Nhiều seed, Áp lực bộ nhớ)**: Giải quyết bộ ba giới hạn L4, L6 và L8 (ứng với cột mốc M1 và M2). Đây là bước đệm ít tốn kém nhất để kiểm chứng sức bền của tập tối giản và cơ chế thích nghi trước khi chạm vào phần cứng thật.
2. **Nhóm 2 (Tầng định tuyến ngoài không xâm lấn trước vLLM hoặc SGLang)**: Thay vì sửa sâu mã nguồn nội bộ của động cơ phục vụ như Continuum đã làm với vLLM (vốn gây khó khăn khi nâng cấp phiên bản và dễ phát sinh lỗi đồng bộ bộ nhớ), nhóm chọn hướng đóng gói bộ lập lịch thành một lớp định tuyến bên ngoài (*external router*, cột mốc M3). Nhờ đó, bộ lập lịch giữ được tính độc lập cao và dễ triển khai thực tế.
3. **Nhóm 3 (Thay thế thành phần giả lập bằng tín hiệu vận hành thực tế)**: Giải quyết L3 và L5 (cột mốc M4) bằng cách kết nối bộ dự đoán độ dài đầu ra thực nghiệm dựa trên nội dung hoặc vai trò tác nhân (như hướng của **SSJF**), kết hợp ghi nhận nhật ký gọi công cụ thực tế thay cho phân phối log-chuẩn tổng hợp.
4. **Nhóm 4 (Mở rộng dạng mô hình hàm ưu tiên)**: Giải quyết L1 và khám phá Họ 3 (`Docs/Latex/chapters/c5_giai_phap.tex:14`, `c7_ke_hoach.tex:46`):
   - So sánh trực tiếp giữa biến thể chiết khấu **không chuẩn hóa** (*Risk-Averse Discounting*) hiện tại với biến thể **có chuẩn hóa tổng trọng số** trong điều kiện thiếu thông tin và áp lực bộ nhớ cao.
   - Thử nghiệm tối ưu hóa hàm ưu tiên bằng học tăng cường (*Reinforcement Learning*) hoặc mạng nơ-ron gọn nhẹ (lấy cảm hứng từ **Decima**) để xem liệu cấu trúc phi tuyến tính có khai thác được thêm thông tin mà Họ 2 bỏ sót hay không.
5. **Nhóm 5 (Ba hướng mở rộng kiến trúc hệ thống sâu, dự phòng sau M1–M5)**: Các hướng này đòi hỏi công sức kỹ thuật lớn (như lập trình nhân **CUDA**, viết tắt của *Compute Unified Device Architecture*, nền tảng lập trình song song trực tiếp trên GPU NVIDIA, hoặc can thiệp sâu vào động cơ phục vụ, phụ thuộc chặt chẽ vào trình điều khiển và kiến trúc phần cứng GPU), nên không xếp thành cột mốc bắt buộc mà chỉ thực hiện nếu M1–M5 hoàn tất thuận lợi (`c7_ke_hoach.tex:46`, `c8_ket_luan.tex:92`):
   - *Hướng 5a (Tách pha tiền nạp và giải mã ra các GPU riêng biệt, *Prefill–Decode Disaggregation* theo **Splitwise** và **HexAGenT**)*: Giúp các yêu cầu tiền nạp nặng không làm giật độ trễ sinh token của pha giải mã khi chạy chung một GPU.
   - *Hướng 5b (Bộ lập lịch đồng thời xét bộ nhớ đệm, cấu trúc workflow và độ dài, kết hợp **KVFlow**)*: Phối hợp trực tiếp giữa thứ tự hàng đợi và chiến lược giữ hoặc nạp trước KV-cache theo đồ thị tác nhân, giải quyết triệt để giới hạn L2.
   - *Hướng 5c (Kết hợp mô hình dự đoán độ dài với mô hình **Roofline** theo **GenZ**, tức mô hình phân tích trần hiệu năng tính toán và băng thông bộ nhớ)*: Ước lượng thời gian thực thi trước khi chạy chính xác hơn cho các phần cứng mới và đánh giá độ nhạy của bộ lập lịch trước sai số dự đoán.

---

## 4. Năm Rủi Ro Kỹ Thuật và Phương Án Dự Phòng (*Fallbacks*)

Để bảo đảm Đồ án Tốt nghiệp luôn tạo ra giá trị khoa học vững chắc kể cả khi kết quả thực nghiệm không diễn ra như kỳ vọng lạc quan nhất, `Docs/Latex/chapters/c7_ke_hoach.tex:48-59` chuẩn bị sẵn **5 phương án dự phòng** tương ứng với 5 rủi ro lớn:

1. **Rủi ro 1 (Cơ chế thích nghi $U$ và $\rho_t$ vẫn chỉ mang lại lợi ích biên nhỏ $< 0.45\%$ ngay cả khi bộ nhớ căng hoặc chạy nhiều GPU)**:
   - *Phương án dự phòng*: Không cố ép triển khai bộ 12 tham số thích nghi phức tạp lên hệ thống thật. Thay vào đó, nhóm giữ nguyên **bản trọng số cố định trên tập đặc trưng rút gọn** (`{P, W}` hoặc `{R, W}`) làm bộ định tuyến cực nhẹ và ổn định cho vLLM/SGLang, đồng thời đặt trọng tâm đóng góp khoa học của ĐATN vào phát hiện nhất quán về **Tập trạng thái tối giản đủ dùng** (ủng hộ H2 và H5).
2. **Rủi ro 2 (Không tiếp cận được cụm GPU vật lý đủ lớn để tạo nghẽn KV-cache trên hệ thống thật)**:
   - *Phương án dự phòng*: Tiếp tục tạo kịch bản áp lực bộ nhớ bằng cách giả lập mô hình LLM lớn hơn hoặc tăng trần kích thước mẻ ngay trong Vidur, đồng thời ghi chú minh bạch phạm vi giới hạn chỉ có giá trị trong mô phỏng (L4, L8).
3. **Rủi ro 3 (Biến thiên giữa các seed tối ưu RART lớn hơn mức chênh lệch $< 1\%$ trên đường biên Pareto)**:
   - *Phương án dự phòng*: Tránh đưa ra bảng xếp hạng tuyệt đối giữa các tập con có điểm số sát nhau trên biên Pareto (ví dụ giữa `{R, W}` và `{P, W}`). Chỉ giữ và khẳng định các kết luận có biên độ vượt xa nhiễu tối ưu, chẳng hạn như ưu thế áp đảo so với FIFO/SJF và tác động tích cực của việc loại bỏ đặc trưng nhiễu $D$.
4. **Rủi ro 4 (Độ trễ công cụ và độ dài đầu ra trên tác nhân thật lệch xa phân phối tổng hợp)**:
   - *Phương án dự phòng*: Thu hẹp rõ ràng diễn giải của các kết quả mô phỏng trước đó về đúng điều kiện giả lập (L3, L5), và tiến hành hiệu chuẩn lại các hằng số kinh nghiệm (như $H_{\text{age}}$, $\kappa_{\text{ref}}$, ngưỡng vùng chết $-0.05$) trên vết chạy thật.
5. **Rủi ro 5 (Tích hợp sâu vào bên trong bộ lập lịch của động cơ phục vụ đòi hỏi sửa mã nguồn C++/CUDA, tức lập trình trực tiếp nhân tính toán GPU)**:
   - *Phương án dự phòng*: Kiên định với kiến trúc **tầng định tuyến đứng bên ngoài (*external router*)** giao tiếp qua API tiêu chuẩn, chấp nhận giới hạn rằng tầng định tuyến chỉ quan sát được những tín hiệu trạng thái mà động cơ công bố ra ngoài (như số lượng yêu cầu đang chạy, độ dài hàng đợi và tỷ lệ chiếm dụng khối KV-cache hiện hành).

---

## Lời kết cho chuỗi 5 tài liệu tổng hợp

Qua năm phần nối tiếp từ **[Phần 1](./01_Khao_Sat_Va_Tiep_Can.md)** đến **[Phần 5](./05_Future_Work_DATN.md)**, toàn bộ công trình nghiên cứu đã được liên kết thành một mạch logic khép kín: xuất phát từ sự đứt gãy giữa hàng đợi GPU mức yêu cầu và trải nghiệm WCT của workflow AI agent, đi qua quá trình khảo sát đối chiếu 11 công trình để định vị 4 xung đột và 3 khoảng trống, thiết kế nên bộ công thức Họ 2 kèm cơ chế $(U, \rho_t)$ và các bản vá chống rò rỉ dữ liệu tương lai, kiểm chứng qua giao thức RART trên 116 kịch bản 3 tầng và bộ mô phỏng Vidur 3 điểm can thiệp, giải mã chuẩn xác các kết quả từ Bước 1 đến Bước 4.1 (nghịch lý Simpson trên $P$, nhiễu $D$, biên Pareto gọn nhẹ, tác dụng bảo vệ của $U$ khi thiếu thông tin), và cuối cùng vạch rõ ranh giới minh bạch qua 11 giới hạn cùng lộ trình chuyển tiếp sang Đồ án Tốt nghiệp.

Bộ tài liệu này hoàn tất **Nhiệm vụ 5.2** trong `.agent/rules/PLAN.md`, làm nền tảng tri thức vững chắc phục vụ cho việc hoàn thiện Slide bảo vệ (Mục 5.1) và chuẩn bị cho phiên phản biện kiểm tra kiến thức (**Nhiệm vụ 5.3: Grill me**).
