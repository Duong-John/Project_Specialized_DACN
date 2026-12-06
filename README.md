# Minimal Sufficient Workflow State + Adaptive Scheduling for LLM Agents under Partial Information

> **Luận văn Tốt nghiệp Đại học Khoa học Máy tính**  
> **Căn cứ Học thuật:** Đề cương `Plan110.pdf` & Hệ tài liệu đặc tả tại [`Docs/`](Docs/Thesis/Plan110.pdf)  
> **Tác giả:** Hồ Thị Minh Thu / Nguyễn Ánh Dương
> **Thời gian:** 2026

---

## Giới Thiệu & Động Lực Nghiên Cứu

Các hệ thống AI Agent hiện đại (như AutoGPT, SWE-bench, ReAct, AutoGen) khi giải quyết các nhiệm vụ phức tạp của người dùng thường tạo ra chuỗi tương tác đa bước gồm nhiều lần gọi LLM đan xen với các công cụ bên ngoài (Tool/API calls, Code Execution, Web Search). Các yêu cầu suy luận này có quan hệ phụ thuộc chặt chẽ và tạo thành **Đồ thị có hướng không chu trình (Workflow/DAG)**.

> Lưu ý: File này sẽ được cập nhật thêm trong quá trình làm Đồ án chuyên ngành