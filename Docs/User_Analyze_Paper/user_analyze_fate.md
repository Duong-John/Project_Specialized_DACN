Bằng chứng về độ sâu tầm nhìn (Horizon Sensitivity — Appendix D.4, Table 10 — QUAN TRỌNG): 
- Khi khảo sát tầm nhìn $H$ trên 30 DAG (~24 giai đoạn):
    + $H = 0$ (không nhìn tương lai): 0.760 (kém hơn $H=4$ tới +6.3%).   
    + $H = 1$: 0.706 (thậm chí nhỉnh hơn mặc định $H=4$ là 0.715!).   
    + $H = 2$: 0.710, $H = 3$: 0.726.  
=> Ý nghĩa: Nhìn trước ở tầm nhìn rất ngắn ($H=1, 2$) đã thu trọn hiệu quả lập kế hoạch tương lai mà không cần tầm nhìn sâu ($H=4$).   

Phân hóa mạnh theo cấu trúc topology DAG (Appendix D.1, Table 8):
- FATE thắng đậm trên các họ DAG sâu, đa mô hình và họ giàu tính liên tục mô hình/cache.   
- Tuy nhiên, trên các họ rộng, đối xứng (branch-and-merge) như BLAST và BWA, FATE không vượt trội mà thua nhẹ các baseline đơn giản hơn.

Bài học có thể dùng:
- Cơ sở trích dẫn kinh điển nối sang Lý thuyết Hệ phân tán cho feature C (Criticality): FATE dẫn trực tiếp thuật toán kinh điển HEFT (Topcuoglu, Hariri, & Wu, IEEE TPDS 2002) với cơ chế upward-rank DAG priority (Section 5, Table 7)

- chứng minh cắt bỏ thành phần prefix/KV chỉ làm suy giảm +1.41% makespan và lợi ích đầu-cuối không đến từ riêng prefix reuse — có thể đưa vào củng cố quyết định khoanh KV ra ngoài đóng góp chính của Đồ án.

- Table 8 (Appendix D.1) chứng minh hiệu quả lập lịch phụ thuộc mạnh vào topology DAG (sâu vs. rộng) — làm tiền đề lý thuyết cực thuyết phục cho Adaptive Scheduling

- QUAN TRỌNG: Phương pháp luận Dataset chuẩn mực & minh bạch cho Bước 3: Thay vì tự bịa đồ thị hoặc lo AI "xào nấu" dữ liệu, Appendix C.1 cung cấp quy trình đã được cộng đồng học thuật sử dụng: tải các file JSON chuẩn từ kho mã nguồn mở WfCommons / WfInstances (Coleman et al., FGCS 2022) để lấy topology DAG thực tế đa dạng (sâu, rộng, đối xứng, nhánh hợp...), sau đó ánh xạ tất định (deterministic lifting) sang workload LLM bằng mã nguồn và seed cố định. Đồng thời Appendix C.4 (Evaluation Pipeline and Result Provenance) gợi ý cơ chế dùng file manifest cố định để đảm bảo 100% số liệu truy xuất ngược được tới dữ liệu gốc.

- QUAN TRỌNG (vì sau này ta có thể cần so sánh với các bài khác): Công thức trung bình nhân Normalized Makespan (NormMS) và Normalized P95 (NormP95) chuẩn hóa theo baseline cơ sở (Appendix C.2) giúp tổng hợp công bằng kết quả giữa nhiều họ DAG có kích thước và thời gian chạy rất chênh lệch nhau.

> Note: bên Helium ta cũng có cái CPM (Kelley & Walker, 1959)

Hạn chế:
- Không giải quyết bối cảnh trực tuyến động & thông tin không đầy đủ (Section 6, Appendix C.1): Đánh giá theo mô hình lô truy vấn trên mẫu DAG cố định biết trước (batch-query per template), chưa bao phủ kịch bản yêu cầu đến đột biến trực tuyến (bursty online arrivals), rẽ nhánh động lúc chạy, hay trôi hồ sơ chi phí (profile drift).

- Benchmark dựa trên Proxy thay vì Trace LLM thực tế và bộ đếm phần cứng (Section 6, Appendix C.1): Các DAG lấy từ khoa học tính toán (WfCommons) được ánh xạ (lifting) sang các giai đoạn LLM với chi phí chạy, chuyển đổi mô hình, truyền tải và cache đều là biến đại diện (proxies) chứ không phải dấu vết LLM sản xuất thật. Không mô hình hóa phân mảnh bộ nhớ, bố cục KV-cache theo tokenizer, hay băng thông liên thiết bị đo thật.

- Các baseline chỉ là bản phỏng theo (Policy Adaptations) trong khung chung (Section 6, Appendix B): Ngoại trừ Halo, các phương pháp đối chứng như KVFlow, Helix và HEFT được cài đặt phỏng theo ý tưởng chính bên trong cùng một tầng thực thi chứ không phải dựng lại toàn bộ hệ thống gốc. => chưa đáng tin về chỗ so sánh với các baseline khác

- Tập trung vào bài toán phân bổ đa mô hình không đồng nhất (Placement), không giải quyết công bằng/bỏ đói và tối giản trạng thái

Update:
Những đường link tới các repo có sinh DAG tĩnh, tuy không thuần Agent DAG nhưng là DAG Computation Node
https://github.com/frs69wq/daggen
https://github.com/perarnau/ggen
