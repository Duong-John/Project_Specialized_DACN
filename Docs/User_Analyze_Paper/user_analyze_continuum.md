- Phạm vi:
    + Nhắm trực tiếp vào vòng lặp ReAct đa lượt tuần tự không có cấu trúc đồ thị tĩnh biết trước
    + Tối ưu hóa thời gian hoàn thành tác vụ trung bình (Job Completion Time — JCT) đồng thời cải thiện thông lượng

- Các State có thấy:
    + P (Workflow Progress): Có định nghĩa hệ số có nhớ của workload memoryfulness factor.  Chứng minh thực nghiệm trên SWE-Bench và BFCL rằng khi số lượt k tăng lên, lượng token tương lai còn lại giảm dần. Đây là lý do cơ sở để ưu tiên chương trình đã đi xa hơn hay đến sớm hơn.
    + W (Waiting Time / Aging): 1. Dùng độ trễ xếp hàng trung bình trượt T của các request bị xóa cache để định lượng chi phí lệch thứ tự và 2. Program-level arrival order (đến trước chạy trước — chống bỏ đói cho chương trình cũ), và khi giải phóng deadlock sẽ xóa ghim của chương trình đến muộn nhất trước.
    + U (Uncertainty / Risk): Mô hình hóa bất định bằng CDF thực nghiệm

- Một số phát hiện:
    + Autellix dùng chiến lược Least-Attained Service (ưu tiên tác vụ mới chạy được ít thời gian hơn, với giả định tác vụ đã chạy lâu thì còn phải chạy lâu nữa — tức anti-memoryful).Kết quả thực nghiệm cho thấy trên SWE-Bench, Autellix thậm chí tệ hơn cả vanilla vLLM vì giả định đó sai hoàn toàn với thực tế agent: trong SWE-Bench, tác vụ càng chạy nhiều lượt thì càng gần đích (Figure 3)

    + Ablation Study: So sánh từng bước: vLLM ->  Program-Level FCFS -> Static TTL ->Full Continuum (có luồng gió của main idea Abalation của tui)

    + Riêng Program-Level FCFS đã giảm rõ độ trễ so với vLLM; thêm Static TTL tạo ra bước nhảy giảm trễ lớn nhất; và Dynamic TTL tối ưu thêm ở bước cuối (rõ hơn trên BFCL có nhiều loại tool khác nhau).

- Hạn chế:
    + Giới hạn nghiêm ngặt trong luồng tuần tự ReAct, chưa hỗ trợ DAG phi tuyến và Multi-Agent
    + Chiến lược lập lịch hàng đợi rất đơn giản (chỉ dừng ở Program-level FCFS, không nhận thức cấu trúc DAG)
    + Trọng tâm vẫn là tối ưu quản lý KV-Cache bên trong vLLM

