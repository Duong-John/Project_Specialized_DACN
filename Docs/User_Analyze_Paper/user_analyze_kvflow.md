Phân tích:
- Thuần túy là tối ưu quản lý KV-Cache, không giải quyết bài toán lập lịch thứ tự Workflow (Section 3.2 & Section 5): Chính tác giả khẳng định trong Section 5 rằng việc lập lịch request ở mức chương trình/workflow (như Autellix, ParrotServe) là trực giao (orthogonal) với KVFlow. Cơ chế Status-Aware Scheduling chỉ đơn giản là bỏ qua request có KV đang tải từ CPU chứ không ưu tiên theo đường găng, không tối ưu WCT cho cấu trúc phân nhánh đa tầng, và không có cơ chế chống bỏ đói (aging/fairness).
=> Khảo sát bài KVFlow vốn thuần về KV-Cache là để bám theo ý đồ ban đầu của Thesis, chúng ta không xem KV Cache như phấn quan trọng, không phủ nhận nó, nhưng ta chuyển sang tối ưu những cái khác ngoài KV-Cache

Luận cứ khoa học để tách biệt bài toán và khoanh vùng KV-Cache:
- Section 5 xác nhận chính thức rằng lập lịch request mức workflow và quản lý prefix KV-cache là hai chiều tối ưu trực giao.
- Section 4.1–4.2 (Figures 5, 7, 8) cung cấp bằng chứng định lượng rằng tối ưu KV-cache mất dần tác dụng khi decode dài, fixed 
prompt không quá lớn, hoặc tải đồng thời bão hòa VRAM

Các vấn đề khác:
- Cơ sở học thuật cho chi tiết kỹ thuật Client Tracking (Section 3.3): KVFlow chỉ ra cụ thể vấn đề xung đột định danh tác nhân khi nhiều workflow chạy song song (hai workflow cùng định nghĩa tác nhân "Planner") và giải quyết bằng cách đính kèm client ID vào mọi request