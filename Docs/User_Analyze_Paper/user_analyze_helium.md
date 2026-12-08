Xác minh: 

Cơ sở trích dẫn kinh điển nối sang Lý thuyết Quản lý Dự án cho feature C (Criticality): Helium trích dẫn trực tiếp công trình kinh điển Kelley & Walker (1959) (Critical-path planning and scheduling) để làm nền tảng cho heuristic đường găng khi chọn nhánh trong DAG.

Trong Algorithm 1, vòng đệ quy kiểu DFS (SelectChildren) dùng trực tiếp một critical-path heuristic: ưu tiên chọn cây con có độ sâu phụ thuộc tích lũy lớn nhất (greatest aggregated dependency depth) và thời điểm có thể lập lịch sớm nhất. Độ sâu phụ thuộc của từng toán tử lá được tính bằng sắp xếp tô-pô trong pha khởi tạo. 

Minh chứng hoàn hảo cho Research Gap (Partial Information + Dynamic Tool Calls): Mục Section 9 của Helium thừa nhận thẳng hai điểm mù lớn nhất của cách tiếp cận biết trước toàn bộ DAG tĩnh: (i) không xử lý được dynamic branching/fan-out, và (ii) không xử lý được unpredictable external API/tool latencies. Hai điểm mù này có thể khớp với động lực nghiên cứu Partial Information & Adaptive Scheduling. 

Dùng thống kê đo đạc trước (offline-profiled) về độ dài đầu ra trung bình lenout(l) và trọng số số token prompt (v) để ước lượng chi phí từng lời gọi u(i,j)=i(lenoutup+ud) (với ud=12lenout(lenout+1)) và độ trễ tiền nhiệm d(i,j). 

Cung cấp luận cứ thực nghiệm rằng tỷ lệ trúng KV-cache cao một mình không đủ để giảm độ trễ đầu-cuối nếu thứ tự lập lịch kém.

( Chỉ để tham khảo ) Đo thực tế trên máy cục bộ thấy độ trễ HTTP qua OpenAI API chỉ tốn 3.1 ms và load balancer nhẹ chỉ tốn 89 µs/request (không đáng kể so với thời gian tính toán GPU) — là bằng chứng thực nghiệm cực tốt để bảo vệ kiến trúc External Router gọi OpenAI-compatible HTTP API sang vLLM của nhóm bạn! 

(Dataset) 5 mẫu workflow nguyên thủy của Helium (Section 7.1, Figure 2: Map-Reduce, Multi-Agent Debate, Multi-Agent Reflection, Iterative Refinement, Parallel Chains) là tài liệu tham khảo chuẩn mực để bạn định danh và phân loại các dạng topology DAG (Linear, Fork-Join, Diamond, Iterative) trong bộ workload của Đồ án. 

Update:
- Dùng Helium §9 để chứng minh trình tối ưu DAG tĩnh thất bại trước dynamic branching & unpredictable tool latency; 
- dùng Helium Appendix D (Table 7) & Table 3 để bảo vệ việc tập trung vào Scheduling thay vì chỉ tối ưu KV hit rate; 
- dùng Helium §7.5 để bảo vệ kiến trúc External Scheduler gọi OpenAI API sang vLLM.
