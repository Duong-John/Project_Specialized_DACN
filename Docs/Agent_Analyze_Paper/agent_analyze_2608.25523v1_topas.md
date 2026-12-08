# Phân tích & Xác minh Paper: TOPAS (`arXiv:2608.25523v1`)

- **Tên bài báo:** *TOPAS: Workflow-Aware Prefix-State Scheduling for Multi-Agent LLM Serving*
- **Tác giả:** Hongqiu Ni*, Han Tian*, Chi Zhang†, Guopeng Li*, Haisheng Tan* (University of Science and Technology of China & Hefei University of Technology)
- **Nguồn gốc Local:** [2608.25523v1_topas.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2608.25523v1_topas.pdf) (8 trang, `arXiv:2608.25523v1 [cs.CL] 26 Aug 2026`)
- **Ghi chú đối chiếu của người dùng:** [user_analyze_topas.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_topas.md)
- **Tài liệu lõi của Đồ án:** [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md)

---

## 1. Tổng quan cơ chế ra quyết định của TOPAS

TOPAS giải quyết xung đột cốt lõi trong phục vụ hệ thống đa tác nhân (*multi-agent LLM serving*) trên **1 GPU** dưới ngân sách bộ nhớ KV-cache hữu hạn $B_t$:
- **Ưu tiên cục bộ tiền tố (*locality-first*, ví dụ LPM):** gom request cùng agent để tái sử dụng system-prompt KV-cache và tăng kích thước batch, nhưng làm tắc nghẽn các bước phía sau (*downstream starvation*).
- **Ưu tiên tiến độ workflow (*progress-first*, ví dụ SRPT):** đẩy nhanh tác vụ sắp xong, nhưng liên tục chuyển đổi giữa các agent gây đẩy/nạp lại prefix cache tốn kém.

Thay vì chọn từng request lẻ, TOPAS định nghĩa bài toán **Online Prefix-State Scheduling** (§III–IV): tại mỗi thời điểm lập lịch $t$, chọn đồng thời tập trạng thái sau quyết định $S' = (R', Q')$ gồm tập **agent prefix được giữ trong GPU ($R'$)** và tập **request được nhận vào chạy ($Q'$)** sao cho thỏa mãn ràng buộc dung lượng KV chung (Eq. 2, §III, tr. 3):
$$\sum_{a \in R'} \ell_a + \sum_{r \in Q'} d_r(t) \le B_t$$
(trong đó $\ell_a$ là độ dài prefix tĩnh của agent $a$ chỉ phải trả bộ nhớ 1 lần cho nhiều request cùng agent, $d_r(t)$ là bộ nhớ KV cho phần đuôi động và decode của request $r$).

TOPAS dùng thuật toán **Tìm kiếm trạng thái phân cấp** (*Hierarchical State Search*, Algorithm 1, §IV-E, tr. 5) để sinh các trạng thái khả thi và chọn trạng thái tối đa hóa **hàm điểm tiện ích theo đơn vị giây** (Eq. 13, §IV-D, tr. 5):
$$\text{Score}(S' \mid S_t) = J_{\text{admit}}^{\text{age}} - J_{\text{move}} - J_{\text{redo}} - J_{\text{revoke}} + V_{\text{reuse}}$$
Trong đó:
- $J_{\text{admit}}^{\text{age}}$: tổng mức giảm kỳ vọng đường găng còn lại của các request mới nhận, đã nhân trọng số lão hóa (*aging*) theo tuổi tác vụ.
- $J_{\text{move}}$ (Eq. 8): tổng chi phí thời gian di chuyển prefix KV-cache giữa GPU và CPU.
- $J_{\text{redo}}$ (Eq. 9) & $J_{\text{revoke}}$ (Eq. 10): chi phí tính toán lại và thu hồi điểm tiến độ của các request bị chiếm chỗ (*preempted*).
- $V_{\text{reuse}}$ (Eq. 11): giá trị tái sử dụng prefix trong tương lai gần (*1-hop downstream lookahead*).

---

## 2. Đối chiếu 8 Features của Thesis trong TOPAS

TOPAS là bài báo **cung cấp cơ sở toán học tường minh và đầy đủ nhất** trong 3 bài đã khảo sát (SAGA, HexAGenT, TOPAS), đặc biệt lấp đầy hoàn toàn khoảng trống cơ sở cho **Criticality (`C`)** và **Downstream Impact (`D`)**!

| # | Feature trong Thesis | Mức độ xuất hiện trong TOPAS | Cách mô hình hóa / Công thức tường minh trong TOPAS | Vai trò trong quyết định của TOPAS | Đánh giá cơ sở (Grounding) cho Thesis |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | **Dependency / readiness** | **RÕ RÀNG (DAG tĩnh)** | **§III (tr. 3):** Mọi tác vụ dùng chung một DAG tĩnh đã biết trước $G = (V, E)$; mỗi stage $v \in V$ chỉ sẵn sàng (*ready*) sau khi mọi tiền nhiệm hoàn thành. | Xác định tập request sẵn sàng $W_t$ và tính độ dài đường dài nhất theo thứ tự tô-pô ngược (Eq. 5). | **Cơ sở TỐT** cho chế độ **Full DAG (DAG tĩnh)** ở Phase B, nhưng hạn chế vì giả định biết toàn bộ DAG cố định từ đầu. |
| 2 | **Criticality** (Đường găng) | **RẤT MẠNH & TƯỜNG MINH** | **Eq. 5–6 (§IV-B, tr. 4):**<br>$\widehat{L}_i(\mathcal{H}, t) = \mathbb{E}_{\mathbf{Z}_i(\mathcal{H}, t)}[\text{LP}(G, \mathbf{Z}_i(\mathcal{H}, t))]$<br>$\Delta_{\text{task}}(r \mid \mathcal{H}, t) = \widehat{L}_i(\mathcal{H}, t) - \widehat{L}_i(\mathcal{H} \cup \{r\}, t)$<br>Tính $\text{LP}$ (*Longest remaining LLM-service Path*) theo thứ tự tô-pô ngược. | Là thành phần cốt lõi trong $J_{\text{admit}}$ (Eq. 7) và `GreedyPack` (§IV-E): chỉ những request làm **giảm đường găng kỳ vọng** mới mang lại điểm tiến độ thực sự; nhánh không phải nút thắt sẽ có mức giảm gần bằng 0. | **Cơ sở CỰC MẠNH.** Giải quyết trọn vẹn câu hỏi định nghĩa toán học cho `C(r, t)` trên đồ thị Fork/Join (đặt $\mathbb{E}$ ngoài `LP` cho phép đường găng đổi nhánh động!). |
| 3 | **Downstream impact** | **RÕ RÀNG (1-hop lookahead)** | **Eq. 11 (§IV-C, tr. 4):** Đếm $n_a(t)$ là số stage con thuộc agent $a$ mà **tiền nhiệm duy nhất chưa xong của nó đang chạy** (mỗi nhánh fork tính riêng; nút join chỉ tính khi mọi nhánh cha khác đã xong).<br>$V_{\text{reuse}} = \beta \sum_{a \in R'} n_a(t)\frac{\mu \ell_a}{B_{\text{swap}}}$ | Định giá lợi ích giữ lại prefix của agent $a$ cho bước kế tiếp ngay sắp mở khóa. Ablation (Fig. 5) cho thấy bỏ $V_{\text{reuse}}$ làm mean/p99 JCT tệ hơn tới ~45%–51%. | **Cơ sở MẠNH** cho cách đếm số lượng công việc sắp mở khóa (*fork vs. join*). **Lưu ý:** TOPAS dùng nó để đánh giá *prefix reuse*, còn ta khảo sát giá trị của nó ở tầng *queue scheduling*. |
| 4 | **Workflow progress** | **RÕ RÀNG (2 dạng)** | (1) Dịch vụ tích lũy của stage $e_{i,v}(t)$ dùng để cắt đuôi phân phối phần dư (Eq. 4).<br>(2) Tiến độ có điều kiện $\Delta_{\text{task}}(r \mid \mathcal{H}, t)$ (Eq. 6) đo bước tiến thực sự về đích của toàn workflow. | Trực tiếp quyết định giá trị nhận request $J_{\text{admit}}$ và dùng để đối chiếu với baseline *Autellix-LAS* (dịch vụ tích lũy toàn cục). | **Cơ sở MẠNH.** Làm rõ một tư duy rất sâu sắc (§IV-B, tr. 3): *"A request's service time is not itself task progress"* — thời gian chạy 1 request không đồng nghĩa với tiến độ workflow nếu nó không nằm trên đường găng! |
| 5 | **Remaining work** | **RẤT MẠNH (Dạng phân phối)** | **Eq. 4 (§IV-B, tr. 4):** Phân phối phần dư có điều kiện (*conditional residual distribution*):<br>$Z_{i,v}(t) \stackrel{d}{=} X_{i,v} - e_{i,v}(t) \mid X_{i,v} > e_{i,v}(t)$<br>với $X_{i,v} \sim F_{a(v),v}$ là phân phối thực nghiệm tổng LLM service (gồm mọi vòng ReAct, trừ tool wait). Nếu chưa có lịch sử thì fallback về $T_{\text{prefill}}(|\text{input}_r|) + T_{\text{decode}}\cdot \text{max\_new}_r$. | Làm đầu vào trực tiếp $\mathbf{Z}_i(\mathcal{H}, t)$ để tính đường găng còn lại kỳ vọng $\widehat{L}_i$ (Eq. 5). | **Cơ sở CỰC MẠNH.** Vượt trội hơn cách cộng trung bình đơn giản của SAGA vì mô hình hóa được số vòng lặp ReAct không cố định mà không cần giả định trước số vòng! |
| 6 | **Waiting time** (Aging / Chống starvation) | **RẤT MẠNH (Dạng nhân logarit)** | **Eq. 12 (§IV-D, tr. 4):** Cơ chế lão hóa cấp tác vụ (*Task-Level Aging*):<br>$g_i(t) = 1 + \rho \log\left(1 + \frac{t - \tau_i}{H_{\text{age}}}\right)$<br>với $\tau_i$ là thời điểm đến của tác vụ $J_i$, $H_{\text{age}}$ là thang thời gian phục vụ dùng để chuẩn hóa tuổi. | Nhân trực tiếp vào tiến độ thu nhận: $J_{\text{admit}}^{\text{age}} = \sum_{r \in A} g_{\text{task}(r)}(t)\Delta_{\text{task}}$ (Eq. 13). Ablation (Fig. 5) chứng minh bỏ aging làm mean/p99 JCT tệ hơn tới ~44%–51%. | **Cơ sở CỰC MẠNH.** Rất thông minh về toán học: **dạng nhân logarit** giữ nguyên đơn vị giây của hàm điểm và chống bỏ đói mà không làm aging bùng nổ lấn át đường găng. |
| 7 | **Uncertainty** | **CÓ (Ngầm trong phân phối $Z_{i,v}$)** | Bất định về số vòng ReAct và thời lượng sinh token được mô hình hóa bằng phân phối thực nghiệm $F_{a(v),v}$ và lấy kỳ vọng $\mathbb{E}[\text{LP}(\dots)]$ (Eq. 4–5). Tuy nhiên **không mô hình hóa bất định cấu trúc nhánh động** (vì DAG tĩnh) và **loại bỏ tool wait** khỏi $X_{i,v}$. | Giúp đường găng thích nghi theo xác suất giữa các nhánh Fork/Join; đồng thời lý giải vì sao lookahead dừng ở 1 bước (§IV-C). | **Cơ sở TỐT** cho bất định thời lượng LLM, nhưng **vẫn để trống** bất định cấu trúc DAG động (*Partial Information*) và bất định độ trễ tool ($T_{\text{tool}}$). |
| 8 | **Cache / KV state** | **TRỌNG TÂM SỐ 1** | **Eq. 2, 8, 9, 11, 13:** Trạng thái prefix cư trú $R_t$, ngân sách KV $B_t$, chi phí swap GPU–CPU $J_{\text{move}}$, chi phí tái tạo $J_{\text{redo}}$, và tái dùng $V_{\text{reuse}}$. | Quy định toàn bộ kiến trúc lập lịch trạng thái kết hợp (*prefix residency + request admission*) trên 1 GPU. | **Cơ sở MẠNH** cho scope có KV-cache, đồng thời củng cố ranh giới nghiên cứu của đồ án ta (xem Mục 4). |

---

## 3. Xác minh & Phản biện ghi chú của người dùng (`user_analyze_topas.md`)

Đối chiếu toàn bộ các ý trong [user_analyze_topas.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_topas.md) với bài báo gốc:

1. **Về 4 features `C`, `D`, `R`, `W`:**
   - **Xác minh:** **CHÍNH XÁC 100%** ở cả 4 định nghĩa và công thức tương ứng (`Eq. 5–6`, `Eq. 11`, `Eq. 4`, `Eq. 12`)! Đặc biệt nhận xét của bạn về việc đặt $\mathbb{E}$ bên ngoài hàm $\text{LP}$ để đường găng đổi nhánh động là cực kỳ chuẩn xác.
2. **Về `Ablation Study`:**
   - **Xác minh:** **Chính xác** (§V-C, Figure 5, trang 6–7). Trên MetaGPT-TL, bỏ cả *reuse* và *aging* (`TOPAS-base`) làm mean/p99 JCT tệ hơn **60.5% / 53.6%**; bỏ từng thành phần làm mean JCT tệ hơn **44.9%–51.0%** và p99 JCT tệ hơn **44.2%–48.5%**.
   - **Phản biện xây dựng (điểm khác biệt với Ablation của đồ án ta):** Ablation của TOPAS chỉ tắt/bật 2 thành phần phụ (`V_reuse` và `aging`) xung quanh một khung cố định gắn chặt với prefix cache trên 1 GPU. TOPAS **không trả lời câu hỏi *Information Sufficiency* tổng quát**: nếu tách riêng tầng lập lịch hàng đợi (*queue scheduling*) trên nhiều GPU (không sửa sâu prefix residency), thì trong các feature `C, D, R, P, W, U`, tập con nhỏ nhất nào là đủ?
3. **Về điểm củng cố (DAG tĩnh + 1 GPU + Prefix residency):**
   - **Xác minh:** **CHÍNH XÁC 100%!** Section III (tr. 3) đặt giả định *"All tasks follow the same known DAG $G = (V, E)$"* và thực nghiệm chạy trên **1 GPU A100 80GB** (§V-A, tr. 5).
   - **Một điểm phản biện nhỏ cần lưu ý về chi phí (Overhead):** TOPAS chỉ tốn trung bình **1.9 ms/quyết định** (0.31% tổng thời gian chạy trên MetaGPT-SOP, §V-A, tr. 5). Do đó, khi so sánh với TOPAS trước Hội đồng, điểm mạnh phản biện của đồ án ta không nên chỉ nói "TOPAS chậm", mà phải nhấn mạnh: **(1) TOPAS đòi hỏi biết trước toàn bộ DAG tĩnh cố định** (thất bại trong bài toán *Partial Information / Dynamic branch revelation*), **(2) TOPAS bỏ qua độ trễ tool trong ước lượng đường găng** (*"excluding tool waits"*, §IV-B tr. 4), và **(3) TOPAS thiết kế cho 1 GPU với bài toán co-residency prefix**, chưa giải quyết bài toán chọn tập trạng thái tối thiểu + lập lịch thích nghi đa GPU.

---

## 4. Ta có thể tham khảo đưa vào bài toán của mình như thế nào?

1. **Áp dụng trực tiếp công thức `Criticality` (Eq. 5–6) và `Downstream Impact` $n_a(t)$ (Eq. 11) cho Phase B (Full DAG):**
   - Với `C(r, t)` (*Criticality*): Dùng khái niệm **mức giảm đường găng còn lại** $\Delta_{\text{task}}(r)$ tính theo thứ tự tô-pô ngược — đây là định nghĩa toán học chuẩn mực và thuyết phục nhất trước Hội đồng.
   - Với `D(r, t)` (*Downstream Impact*): Áp dụng quy tắc đếm của $n_a(t)$ (mỗi nhánh con của **Fork** được tính riêng; nút **Join** chỉ được tính khi mọi nhánh cha khác đã hoàn thành) để đếm chính xác số lượng tác vụ thực sự được mở khóa ngay khi request $r$ hoàn thành!
2. **Nâng cấp công thức `Waiting Time` trong `Plan110.md` sang dạng *Task-Level Aging* nhân logarit (Eq. 12):**
   - Ở Bước 0, ta từng phản biện rằng công thức cộng tuyến tính $+\varepsilon W(r, t)$ trong [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L100) dễ bị lệch đơn vị và khiến waiting time lấn át các feature khác.
   - Cơ chế nhân logarit $g_i(t) = 1 + \rho \log\left(1 + \frac{t - \tau_i}{H_{\text{age}}}\right)$ của TOPAS là một lời giải toán học cực đẹp, có trích dẫn rõ ràng và đã được kiểm chứng bằng Ablation Study (Figure 5).
3. **Kế thừa cấu trúc Synthetic DAGs & Baselines (§V-A, tr. 5–6):**
   - 3 cấu trúc DAG tổng hợp của TOPAS (**Chain-3**, **DAG-4** kiểu Fork/Join, **DAG-10-Wide**) khớp trực tiếp với Mục 2.4 của `Plan110.md` (Linear, Fork-Join, Diamond).
   - Baseline **SPF/SRPT** (*Shortest-Path-First / Shortest Remaining Processing Time*) và **Parrot-FCFS** là các mốc so sánh rất chuẩn để bổ sung cho Giai đoạn 2.
4. **Bức tranh tổng thể cơ sở khoa học của 8 Features sau 3 bài (SAGA + HexAGenT + TOPAS):**
   - Đến thời điểm này, **toàn bộ 8/8 features** trong [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L73-L86) đều đã có cơ sở khoa học tường minh và công thức trích dẫn rõ ràng từ ít nhất một trong 3 công trình SAGA, HexAGenT và TOPAS!
