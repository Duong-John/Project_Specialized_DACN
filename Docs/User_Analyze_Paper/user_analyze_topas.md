Feature:
C (Criticality): Định nghĩa tường minh là độ giảm kỳ vọng của đường dịch vụ còn lại dài nhất (longest remaining LLM-service path) của tác vụ khi hoàn thành request r. Tính theo thứ tự tô-pô ngược. Đáng chú ý: đặt kỳ vọng bên ngoài hàm LP giúp đường găng có thể đổi nhánh động trong đồ thị Fork/Join. Công thức trong Paper.

D (Downstream Impact): Đếm số lượng stage con na(t) thuộc tác nhân a mà tiền nhiệm duy nhất chưa xong của nó đang chạy (mỗi nhánh con của fork được tính riêng, còn nút join chỉ được tính khi mọi nhánh cha khác đã xong). Dùng để tính giá trị tái sử dụng ngắn hạn. Công thức V_reusetrong Paper.

R (Remaining Work): Mô hình hóa công việc LLM còn lại của một stage đang chạy dưới dạng phân phối phần dư có điều kiện (residual distribution). Công thức Z_i,v(t) trong Paper.

W (Waiting Time / Aging): Tích hợp trực tiếp cơ chế Task-Level Aging dạng logarit để nhân trọng số cho tiến độ thu nhận, ngăn các tác vụ mới đến liên tục vượt mặt các tác vụ cũ. Công thức g_i(t) trong Paper.

Method:
Có Ablation Study. 

Cũng cố: 
TOPAS đạt hiệu năng cao nhờ biết trước toàn bộ DAG tĩnh (Section III) và tối ưu sâu vào prefix residency trên 1 GPU. 
