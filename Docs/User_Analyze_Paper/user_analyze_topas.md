Feature:
C (Criticality): Định nghĩa tường minh là độ giảm kỳ vọng của đường dịch vụ còn lại dài nhất (longest remaining LLM-service path) của tác vụ khi hoàn thành request r. Tính theo thứ tự tô-pô ngược. Đáng chú ý: đặt kỳ vọng bên ngoài hàm LP giúp đường găng có thể đổi nhánh động trong đồ thị Fork/Join. Công thức trong Paper.

D (Downstream Impact): Đếm số lượng stage con na(t) thuộc tác nhân a mà tiền nhiệm duy nhất chưa xong của nó đang chạy (mỗi nhánh con của fork được tính riêng, còn nút join chỉ được tính khi mọi nhánh cha khác đã xong). Dùng để tính giá trị tái sử dụng ngắn hạn. Công thức V_reusetrong Paper.

R (Remaining Work): Mô hình hóa công việc LLM còn lại của một stage đang chạy dưới dạng phân phối phần dư có điều kiện (residual distribution). Công thức Z_i,v(t) trong Paper.

W (Waiting Time / Aging): Tích hợp trực tiếp cơ chế Task-Level Aging dạng logarit để nhân trọng số cho tiến độ thu nhận, ngăn các tác vụ mới đến liên tục vượt mặt các tác vụ cũ. Công thức g_i(t) trong Paper.

Method:
Có Ablation Study. 

Cũng cố: 
TOPAS đạt hiệu năng cao nhờ biết trước toàn bộ DAG tĩnh (Section III) và tối ưu sâu vào prefix residency trên 1 GPU. 

Update:
- Trong bài có định nghĩa S'=(R',Q'), đây không phải State trong Thesis, mà là State của GPU
    + R': tập các system prompt (prefix) của những agent nào sẽ được giữ trong bộ nhớ GPU.
    + Q': tập các request cụ thể nào được phép chạy đồng thời trong batch trên GPU (request đang chạy nhưng không thuộc Q'sẽ bị tạm dừng)

Xét một ví dụ DAG hình thoi (Fork–Join) của Task J_i, **A (đã xong) → tách song song ra B và C → gộp lại ở nút D (chưa chạy).**

- R (Remaining Work dưới dạng phân phối phần dư có điều kiện): Công thức trong bài (Eq. 4, tr. 4)
    + **Từ dữ liệu lịch sử**, bước B có 50% khả năng chạy hết 4s (1 vòng ReAct) và 50% chạy hết 10s (2 vòng ReAct). Nếu B đã chạy được  e=3s mà chưa xong, phần dư Z_B là 50% còn 1s và 50% còn 7s. Nếu B đã chạy đến e=5s mà vẫn chưa xong, kịch bản 4s tự động bị loại (X>5), nên chắc chắn 100% nó rơi vào kịch bản 10s → còn lại 5s.

    + Lưu ý là: Từ dữ liệu lịch sử nhé


- C — Criticality là mức giảm kỳ vọng đường găng còn lại (Eq. 5–6, tr. 4)
    + Đường dài nhất còn lại tính ngược từ đích D về là LP=max(Z_B,Z_C) + Z_D. Ví dụ Z_D=5s, Z_C=6s còn Z_B có 50% 2s và 50% là 10s:
        1. Kịch bản 1 (Trường hợp 50% Z_B=2s): thì LP = max(2,6) + 5 = 11s (C là đường găng)
        2. Kịch bản 2 (Trường hợp 50% Z_B=10): LP = max(10,6) + 5 = 15s

        Vậy đường găng kỳ vọng hiện tại là L_i = 0.5*11+0.5*15=13

    Ta tiếp tục giả sử có 1 request nào đó, mà nếu đc hoàn thành, sẽ giúp nhánh B giảm thành Z_B = 2 (còn ở kịch bản 1 là 0s và kịch bản 2 là 8s):

        Vậy L_i mới = 0.5*11+0.5*13=12s

    Vậy C = 13 - 12 = 1s cho các request đã giúp giảm đó. 

    Còn nếu một nhánh chắc chắn không bao giờ là nút thắt, ví dụ Z_C=1 trong khi Z_B = 10 thì tính kiểu gì C = 0.

    + Đặt **E** ra ngoài LP chính là để nắm bắt việc nhánh nào làm nút thắt có thể đổi chỗ theo xác suất.

- D (Downstream Impact) thì tương tự ban đầu: Nò đếm số hậu tố trực tiếp

- W (Waiting Time) phục vụ chống đói:
    + Với H_age = 10s, p=0.5: task mới đến có (t-tao_i=0) có hệ số 1.0, còn task đã tồn tại 10s có hệ số ~1.35 (tức là 35% ưu tiên).


