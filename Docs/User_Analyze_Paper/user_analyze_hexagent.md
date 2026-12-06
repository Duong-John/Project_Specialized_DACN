Điểm thiếu:
- Không khảo sát "Information Sufficiency" hay Ablation từng Feature: HEXAGENT đóng gói sẵn một công thức duy nhất mà không thực hiện cắt tỉa từng thành phần thông tin.
- Bỏ qua tái sử dụng KV-cache giữa các bước (Prefix Reuse) và độ trễ Tool biến thiên mạnh

Trích dẫn:
- Trích dẫn trực tiếp Section 4.1 & Figure 1 làm định nghĩa chuẩn cho cơ chế tiết lộ đồ thị trực tuyến (G_w(t) và runnable frontier), nó có thể giống với biến G_obs(t) trong tài liệu thiết kế của mình. (Check kỹ lại cái biến này trong Thesis, nếu chưa có thì coi như đây là cái mới).

Bằng chứng: (QUAN TRỌNG)
- Kết quả ở Section 7.5 (Table 4) chứng minh ngay cả trên cụm đồng nhất (các cụm gồm các GPU giống nhau), lập lịch nhận thức workflow vẫn giảm được 23%–37% độ trễ đuôi. 
==> Luận cứ thép để bảo vệ phạm vi Đồ án: không cần P-D disaggregation hay cụm GPU không đồng nhất vẫn khai thác được giá trị cốt lõi của thông tin workflow.

Baselines: 
- Table 1 và Section 7.2 cung cấp cơ sở trích dẫn trực tiếp cho hai baseline rất mạnh của ta là Per-call FCFS và Workflow-FCFS, cộng thêm Workflow-LLF

Phương pháp kiểm thử sai số (cho feature R): KHÔNG QUAN TRỌNG
- Có thể áp dụng chính kỹ thuật tiêm sai số nhân 10%–30% từ Section 7.6 (Table 5) để đánh giá độ nhạy của feature Remaining Work (R) trong bài thí nghiệm của ta.

Nguồn Workload Traces:
- 3 họ workload thực tế có cấu trúc khác biệt rõ rệt mà HEXAGENT sử dụng (ShareGPT — chuỗi tuần tự, BFCL-v3 — gọi tool/function-calling, LATS trên HotpotQA — cây tìm kiếm phân nhánh song song mạnh, Section 7.1) là gợi ý rất tốt để đối chiếu khi chọn Dataset.

Các Feature:
- Dependency / Readiness: 
Section 4.1 , Figure 1. HEXAGENT biểu diễn mỗi workflow dưới dạng một DAG trực tuyến G = (V, E), trong đó một node con chỉ đủ điều kiện lập lịch (schedulable / runnable) sau khi tất cả các node cha phụ thuộc của nó đã hoàn thành. Tại bất kỳ thời điểm t nào, scheduler chỉ duy trì đồ thị con đã lộ G_w(t) và chỉ xét tập các request nằm trên biên khả thi hiện tại (runnable frontier).

- W (Waiting):
Trong công thức tính độ khẩn cấp (Projected Ratio). Least-Slack-Time-First / Least-Laxity-First (LLF) (Davis et al., 1993; Stankovic et al., 1998) — là cơ sở toán học kinh điển cho việc dùng thời gian chờ/độ trễ cho phép để chống bỏ đói (starvation).


- R (Remaining):
Độ dài sinh token được ước lượng bằng mô hình proxy (Giải thích sơ một chút nữa), kết hợp mô hình chi phí kiểu Roofline.
=> Roofline: (Xem kỹ lại) Phương trình ước lượng thời gian chạy của GPU, để xác định bottleneck.
=> Proxy Mode: https://github.com/James-QiuHaoran/LLM-serving-with-proxy-models

Update: Cách mà ta có thể dùng Roofline và Proxy Model trong bài toán
- Phía Dataset / Simulator (Sự thật — Ground Truth): Cặp (L_in, L_out) thật nên lấy trực tiếp từ các bộ trace có sẵn (như ShareGPT, BFCL-v3, LATS, SWE-bench — nơi LLM thật đã chạy và ghi lại số token đầu vào/đầu ra thật) hoặc sinh từ phân phối thống kê thực nghiệm. Sau đó, đưa (L_in, L_out) thật này vào Roofline model (hoặc Simulator) để tính thời gian chạy GPU thật.

- Phía Scheduler (Ước lượng — Estimator): Lúc này Proxy Model mới phát huy tác dụng — hoặc đơn giản hơn trong Tầng 1 Simulator, ta giả lập Proxy Model bằng cách lấy L_out hật cộng thêm sai số nhân 10%–30% (đúng kỹ thuật của HexAGenT §7.6), rồi đưa L_out_mũ vào Roofline để ra thời gian ước lượng cho Scheduler ra quyết định