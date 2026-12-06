SAGA:
- Section 6.1: R (Remaining), W (Waiting)
- Section 3.2, 4.2, 9.10: U (Uncertainty) xác suất rẽ nhánh và phương sai tool. Lưu ý: U trong SAGA để quyết định giữ/xóa KV-cache, còn ta khảo sát giá trị của U trong quyết định thứ tự lập lịch (scheduling priority).

Limitation: Cần explicit hints để đạt đỉnh, và suy giảm mạnh trên dynamic multi-agent workflows. Điều này chứng minh trực tiếp tại sao hướng Partial Information + Adaptive Scheduling của ta là cần thiết.

SAGA tốn 45.2ms–112.8ms để dựng AEG và phải theo dõi đồng thời cả cụm trạng thái phức tạp (Table 7), nhưng không trả lời câu hỏi: "Nếu chỉ xét tầng lập lịch hàng đợi (queue scheduling) cho các DAG đa nhánh mà không sửa sâu vào tầng KV-cache của engine, ta cần tối thiểu bao nhiêu feature là đủ?" 

Lưu ý cực kì QUAN TRỌNG: Có thể lấy thẳng số liệu đo đạc thực tế từ Table 1 (Section 2.1) (Code execution P50=180ms/P95=2.4s/P99=28s; File ops P50=45ms; Web/API P50=850ms/P99=45s; DB P50=120ms) làm phân phối Log-normal chuẩn có trích dẫn cho tham số Dependency Delay (T_{tool}) trong mô phỏng của ta!  

Update:
- Nguồn gốc xác suất chuyển nhánh **P(u ->v)**: chúng đến từ việc thống kê dữ liệu lịch sử chạy trước đó (historical traces / online profiling), chứ không phải tự nhiên biết trước
    + Trường hợp có gợi ý từ framework (Explicit hints): Các framework như LangChain hay AutoGen cung cấp cấu trúc luồng chạy ngay khi tác vụ vào hệ thống.
    + Trường hợp không có gợi ý (Implicit traces): SAGA quan sát các chuỗi request đã chạy trong quá khứ, gom nhóm theo loại công cụ (tool-type patterns), rồi đếm tần suất chuyển từ bước này sang bước kia để tính xác suất. Cạnh nào có xác suất vượt ngưỡng tin cậy θ = 0.7 thì được giữ lại trong đồ thị AEG.
    + Trường hợp agent hoàn toàn mới (Cold-start): Chưa có lịch sử thì SAGA tạm chạy như hệ thống bình thường cho đến khi đủ 30 tác vụ hoàn thành để gom đủ mẫu thống kê, sau đó mới bật tính năng suy luận xác suất

- Nguồn gốc Uncertainty của thời gian chạy tool:
Với mỗi loại công cụ t (ví dụ: chạy code, gọi API), SAGA lưu lại lịch sử thời gian chạy thực tế H_t và cập nhật liên tục bằng trung bình trượt hàm mũ (EMA — Exponential Moving Average, tức ưu tiên trọng số cao hơn cho các lần chạy gần đây), rồi khớp vào phân phối Log-normal để ước lượng độ lệch chuẩn và ngưỡng P95.

- T_Prefill và Decode viết sơ sài (không đáng tin):
    + SAGA không nêu công thức hồi quy cụ thể hay cách đo chi tiết, và ở Section 1.5 (Limitation 3, trang 5) họ cũng tự thừa nhận ước lượng này sẽ bị sai lệch nếu gặp loại agent mới chưa từng được đo thử (profiling).
    + Về bản chất kỹ thuật (theo cách của Sarathi-Serve): trên một phần cứng và mô hình cố định (trong SAGA là Llama-3-70B trên 4 GPU A100), người ta chạy đo thử trước (offline profiling) để biết tốc độ xử lý 1 token ở pha đọc prompt (prefill) và pha sinh chữ (decode) mất bao nhiêu mili-giây, rồi nhân với số token ước lượng của từng bước trong workflow để ra số giây GPU. Khi làm simulator cho đồ án, ta hoàn toàn có thể định nghĩa công thức này một cách tường minh (thậm chí thêm nhiễu ước lượng để kiểm tra độ bền của thuật toán).

- Thời gian T_tool gắn với phân phối hàm mũ:
    + Vì thời gian chạy tool ngoài đời luôn dương, phần lớn chạy khá nhanh quanh mức trung vị (P50), nhưng thỉnh thoảng gặp mạng chậm hoặc biên dịch nặng nên bị kéo dài đột biến (gọi là phân phối đuôi nặng — heavy-tailed).
    + AI Cảnh báo: Để hàm sinh số ngẫu nhiên Log-normal chạy được, ta cần tính 2 tham số (μ,σ) từ các mốc P50, P95 trong Table 1 của SAGA. Tuy nhiên, kiểm tra toán học cho thấy cột P99 trong Table 1 (28 giây, 45 giây) nặng đuôi hơn mức Log-normal chuẩn có thể sinh ra nếu chỉ khớp theo P50 và P95. Nên sau này khi viết simulator, ta cần chủ động chọn: hoặc dùng Log-normal chuẩn khớp theo (P50, P95), hoặc cộng thêm một tỷ lệ nhỏ (~1%) các ca chậm đột biến (outlier) để tái hiện đúng mốc P99.

    + Nói rõ với Hội động nếu dùng chỗ này của SAGA