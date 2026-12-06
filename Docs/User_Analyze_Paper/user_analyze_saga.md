SAGA:
- Section 6.1: R (Remaining), W (Waiting)
- Section 3.2, 4.2, 9.10: U (Uncertainty) xác suất rẽ nhánh và phương sai tool. Lưu ý: U trong SAGA để quyết định giữ/xóa KV-cache, còn ta khảo sát giá trị của U trong quyết định thứ tự lập lịch (scheduling priority).

Limitation: Cần explicit hints để đạt đỉnh, và suy giảm mạnh trên dynamic multi-agent workflows. Điều này chứng minh trực tiếp tại sao hướng Partial Information + Adaptive Scheduling của ta là cần thiết.

SAGA tốn 45.2ms–112.8ms để dựng AEG và phải theo dõi đồng thời cả cụm trạng thái phức tạp (Table 7), nhưng không trả lời câu hỏi: "Nếu chỉ xét tầng lập lịch hàng đợi (queue scheduling) cho các DAG đa nhánh mà không sửa sâu vào tầng KV-cache của engine, ta cần tối thiểu bao nhiêu feature là đủ?" 

Lưu ý cực kì QUAN TRỌNG: Có thể lấy thẳng số liệu đo đạc thực tế từ Table 1 (Section 2.1) (Code execution P50=180ms/P95=2.4s/P99=28s; File ops P50=45ms; Web/API P50=850ms/P99=45s; DB P50=120ms) làm phân phối Log-normal chuẩn có trích dẫn cho tham số Dependency Delay (T_{tool}) trong mô phỏng của ta!  