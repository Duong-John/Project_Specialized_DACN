# Phân tích & Xác minh Paper: Continuum (`arXiv:2511.02230v7` / PVLDB 2027)

- **Tên bài báo:** *Continuum: Efficient and Robust Multi-Turn LLM Agent Scheduling with KV Cache Time-to-Live*
- **Tác giả:** Hanchen Li*, Runyuan He*, Qiuyang Mang*, Qizheng Zhang, Huanzhi Mao, Xiaokun Chen, Hangrui Zhou, Huanchen Zhang, Alvin Cheung, Joseph Gonzalez, Ion Stoica (UC Berkeley, Stanford University, Tsinghua University)
- **Nơi công bố:** *Proceedings of the VLDB Endowment (PVLDB)*, Vol. 20, No. 1, 2027 (`arXiv:2511.02230v7 [cs.OS] 8 Sep 2026`; mã nguồn: `https://github.com/Hanchenli/vllm-continuum`)
- **Nguồn gốc Local:** [2511.02230v7_continuum.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2511.02230v7_continuum.pdf) (14 trang)
- **Ghi chú đối chiếu của người dùng:** [user_analyze_continuum.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_continuum.md)
- **Tài liệu lõi của Đồ án:** [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md)

---

## 1. Tổng quan cơ chế ra quyết định của Continuum

Continuum nhắm vào các **agent đa lượt tuần tự kiểu ReAct** (*multi-turn tool-interleaving agents* như SWE-Agent, OpenHands, BFCL) nơi **không biết trước cấu trúc đồ thị tĩnh** và độ trễ gọi công cụ biến thiên cực mạnh (*long-tailed*, Fig. 5).

Bài báo chỉ ra hai lỗi nghiêm trọng của các engine hiện tại (§1 & §3.2, Fig. 1, tr. 2 & 4):
1. **End-of-turn KV eviction:** Đẩy KV-cache ngay khi kết thúc lượt LLM trước lúc gọi tool, buộc phải prefill lại hoặc nạp lại từ CPU.
2. **Per-turn queueing delay (Độ trễ xếp hàng tích lũy theo lượt):** Ngay cả khi có CPU offloading siêu nhanh (LMCache), mỗi lần bị đẩy khỏi GPU rồi quay lại sau khi tool xong, request vẫn phải xếp hàng đợi giải phóng VRAM, phá vỡ tính liên tục của chương trình và tích lũy độ trễ qua hàng chục lượt (Fig. 4 & Fig. 14).

Để giải quyết, Continuum triển khai trên vLLM (~1K dòng Python, §5.3) với 3 cơ chế (Algorithm 1, §4, tr. 5–7):
1. **Mô hình chi phí–lợi ích cho KV Cache TTL (§4.1–4.2, Eq. 1–2, tr. 6–7):**
   - Chi phí cơ hội khi ghim KV trong thời gian $\tau$: $\text{Cost}(\tau, r) = \frac{\text{MemUsage}(r)}{\mathcal{M}} \times \tau$.
   - Lợi ích khi tool trả về kịp trong cửa sổ $\tau$: $\text{Benefit}(r) = \text{CacheMissCost}(r) + \text{OutofOrderCost}(r) = \frac{\text{MemUsage}(r)}{\mathcal{M}}\left(\text{Prefill-Reload}(r) + \mathcal{T}\cdot\eta\right)$.
   - Tối ưu giá trị TTL $\tau^*$ theo kỳ vọng lợi ích ròng (rút gọn thừa số chung $\frac{\text{MemUsage}(r)}{\mathcal{M}}$):
     $$\tau^* = \arg\max_{\tau}\; \mathcal{P}(\tau, f) \times \left(\mathcal{T}\cdot \eta + \text{Prefill-Reload}(r)\right) - \tau$$
     trong đó $\mathcal{P}(\tau, f) = \frac{1}{|S[f]|}\sum_{t \in S[f]} \mathbf{1}[t \le \tau]$ là **Empirical CDF** (hàm phân phối tích lũy thực nghiệm không tham số) của thời gian chạy tool $f$, $\mathcal{T}$ là độ trễ xếp hàng trung bình trượt của các request từng bị đẩy cache, và $\eta = -\text{Corr}(k, N - k)$ là **hệ số có nhớ (*memoryfulness factor*)**.
   - **Xử lý Cold-start 3 tầng (§4.2, tr. 7):** Khi $|S| \le K$ ($K=100$), dùng ngưỡng cố định $T_{\text{default}}$ (giả định $\text{Exp}(1), \eta=1$); khi $|S[f]| \le K$, dùng CDF toàn cục của mọi tool; khi đủ mẫu, dùng CDF riêng của từng loại tool $f$.
2. **Ưu tiên lập lịch 3 khóa (§4.3, tr. 7):** Xếp hạng hàng đợi $Q$ theo thứ tự ưu tiên từ điển: `(1) Preempted status > (2) Đang được ghim trong cửa sổ TTL > (3) Program-level arrival order (FCFS theo chương trình)`.
3. **Chống deadlock khi ghim KV (§5.2, tr. 8):** Nếu hết VRAM không nhận được request mới, lần lượt bỏ ghim (*unpin*) các chương trình có **thời điểm đến muộn nhất** trước để nhường chỗ cho chương trình cũ hơn.

---

## 2. Đối chiếu 8 Features của Thesis trong Continuum

| # | Feature trong Thesis | Mức độ xuất hiện trong Continuum | Cách mô hình hóa / Công thức trong Continuum | Vai trò trong quyết định của Continuum | Đánh giá cơ sở (Grounding) cho Thesis |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | **Dependency / readiness** | **Cơ bản (chỉ chuỗi tuần tự ReAct)** | Chỉ theo dõi quan hệ nối tiếp `reason → tool → reason` qua `program_id` (§5.1). Không mô hình hóa DAG đa nhánh hay đồng bộ nhiều cha. | Tính thời gian chạy tool bằng hiệu mốc thời gian $t_{\text{arrive}}^{p,i+1} - t_{\text{finish}}^{p,i}$ (§5.1, tr. 8). | **Cơ sở cho chuỗi tuần tự không biết DAG trước**, nhưng thừa nhận chưa hỗ trợ DAG phi tuyến (§7, tr. 12). |
| 2 | **Criticality** (Đường găng) | **Không có** | Vì luồng tuyến tính 1 nhánh nên mọi bước đều nằm trên cùng một chuỗi; không có khái niệm đường găng trên DAG phân nhánh. | Không tham gia quyết định. | **Không có cơ sở từ Continuum.** |
| 3 | **Downstream impact** | **Không có** | Không có cấu trúc nhánh fan-out / mở khóa nhiều nút con. | Không tham gia quyết định. | **Không có cơ sở từ Continuum.** |
| 4 | **Workflow progress** | **RẤT MẠNH & SÂU SẮC (Lý thuyết $\eta$)** | **§3.1 (Fig. 3, tr. 4) & §4.1 (tr. 6):** Định nghĩa **Memoryfulness factor** $\eta = -\text{Corr}(k, N - k)$ (với $k$ là số lượt đã phục vụ, $N - k$ là số lượt còn lại). Chứng minh thực nghiệm trên SWE-Bench & BFCL: $k$ tăng $\Rightarrow$ future tokens giảm ($\eta > 0$). | Trực tiếp nhân vào $\text{OutofOrderCost} = \frac{\mathcal{T}}{\mathcal{M}}\cdot\text{MemUsage}(r)\cdot\eta$ và biện minh vì sao ưu tiên chương trình đi xa hơn / đến sớm hơn (Program-level FCFS) xấp xỉ **SRTF** tối ưu! | **Cơ sở TOÁN HỌC CỰC MẠNH** cho `Progress (P)` dưới *Partial Information*: giải thích tường minh khi nào nên ưu tiên `P` cao ($\eta > 0$) và khi nào ưu tiên `P` thấp ($\eta < 0$ như Autellix LAS)! |
| 5 | **Remaining work** | **Gián tiếp (qua tương quan $\eta$ với $k$)** | Không ước lượng trực tiếp thời gian còn lại của toàn chương trình; chỉ dựa vào tính *memoryful* ($\eta > 0$) để suy ra chương trình chạy lâu hơn có ít token tương lai hơn (Fig. 3). | Không dùng làm khóa xếp hạng trực tiếp trong hàng đợi (chỉ dùng cho $\text{OutofOrderCost}$ của TTL). | **Cơ sở gián tiếp rất hay:** Cho thấy khi không biết trước $N$ (*Partial Information*), `Progress (k)` + $\eta$ có thể đóng vai trò **proxy ước lượng cho `Remaining work`**! |
| 6 | **Waiting time** (chống starvation) | **CÓ (2 tầng: $\mathcal{T}$ toàn cục & Program-FCFS)** | (1) **§4.1–4.2:** $\mathcal{T}$ là độ trễ xếp hàng trung bình trượt toàn hệ thống của các request từng bị đẩy cache.<br>(2) **§4.3 & §5.2:** Khóa ưu tiên tầng 3 theo *Program-level arrival order* và xả deadlock bằng cách loại chương trình đến **muộn nhất** trước. | $\mathcal{T}$ đi vào công thức tính TTL (Eq. 2); *Program-level FCFS* ngăn chương trình mới cắt ngang bỏ đói chương trình cũ. | **Cơ sở TỐT** về chống bỏ đói cấp chương trình. *(Lưu ý: $\mathcal{T}$ là trung bình toàn hệ thống cho TTL, không phải waiting time riêng của từng request).* |
| 7 | **Uncertainty** | **RẤT MẠNH (Empirical CDF không tham số)** | **§4.2 (tr. 7):** $\mathcal{P}(\tau, f) = \frac{1}{|S[f]|}\sum_{t \in S[f]} \mathbf{1}[t \le \tau]$ kết hợp *cold-start* 3 tầng ($K=100$). **Fig. 5 & Table 2 (tr. 4):** Đo trực tiếp đuôi nặng của tool thật (top 10% chiếm 52.5%–94.1% tổng trễ). | Dùng để tính ngưỡng TTL $\tau^*$ tối ưu chịu lỗi tốt trước tool chậm đột biến; **chưa đưa trực tiếp vào hàm điểm xếp hạng hàng đợi**. | **Cơ sở CỰC MẠNH:** Cách dùng **Empirical CDF không tham số** vượt trội hơn giả định cứng Log-normal của SAGA (vốn bị lệch ở đuôi nặng P99)! |
| 8 | **Cache / KV state** | **TRỌNG TÂM SỐ 1** | **§4–5:** Cơ chế ghim KV-cache có thời hạn TTL ($\tau^*$), đo `Prefill-Reload(r)` bằng đường cong bậc 2 offline (< 10 phút, §5.2), tích hợp LMCache CPU/SSD offloading. | Quyết định giữ/xả KV-cache và nâng ưu tiên request đang trong cửa sổ TTL (§4.3). | **Cơ sở MẠNH** cho phân tích chi phí `Per-Turn Queueing Delay` khi KV bị đẩy ra khỏi GPU. |

---

## 3. Xác minh & Phản biện ghi chú của người dùng (`user_analyze_continuum.md`)

Toàn bộ các điểm trong [user_analyze_continuum.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_continuum.md) đều **CHÍNH XÁC** khi đối chiếu với bản PDF gốc:

1. **Về `Memoryfulness factor` $\eta$, Figure 3 và phản biện Autellix (PLAS/LAS):**
   - **Xác minh:** **CHÍNH XÁC 100%!** (§3.1 Fig. 3 tr. 4, §4.1 tr. 6, §6.2 Fig. 8 & 10 tr. 9–10). Trên SWE-Bench, Autellix đặt giả định *anti-memoryful* (chạy càng lâu thì còn càng lâu) nên đẩy các chương trình sắp xong xuống cuối hàng đợi — kết quả thua cả vanilla vLLM!
2. **Về Ablation Study (Figure 16, §6.4, tr. 11–12):**
   - **Xác minh:** **CHÍNH XÁC 100%!** Thứ tự `vLLM → Program-Level FCFS → Static TTL → Full Continuum` rất giống tinh thần kiểm chứng tăng dần của Đồ án ta. Điểm tinh tế bổ sung từ Fig. 16: trên SWE-Bench thì *Static TTL* đã tiệm cận *Full Continuum*, còn trên *BFCL* (có nhiều loại tool khác nhau), *Dynamic TTL* mới tạo thêm bước cải thiện rõ nét → ủng hộ mạnh giả thuyết **H4** (*lợi ích của cơ chế thích nghi rõ hơn khi độ đa dạng/bất định cao*).
3. **Về 3 hạn chế của Continuum:**
   - **Xác minh:** **CHÍNH XÁC 100%!** Chính tác giả tự xác nhận tại **Section 7 (*Generality Beyond ReAct-Style Agents*, tr. 12)** rằng Continuum chỉ tối ưu cho luồng tuần tự `reason → tool → reason`, chưa xử lý được *speculative branches*, *asynchronous multi-agent coordination* hay DAG phi tuyến.
4. **Một điểm phân biệt tinh tế cho `W (Waiting Time)` (để diễn đạt chặt trước Hội đồng):**
   - Trong ghi chú của bạn, bạn ghép $\mathcal{T}$ chung vào `W (Waiting Time / Aging)`. Cần nói rõ với Hội đồng: $\mathcal{T}$ trong Eq. (2) là **độ trễ xếp hàng trung bình trượt toàn cục** dùng để định giá *Out-of-Order Cost* khi tính TTL giữ KV-cache, chứ không phải thời gian chờ cá nhân $W(r, t)$ của từng request trong hàng đợi. Ở tầng hàng đợi (§4.3), Continuum chỉ dùng thứ tự cứng `Program-level FCFS` (chống bỏ đói bằng thứ tự đến).

---

## 4. Ta có thể tham khảo đưa vào bài toán của mình như thế nào?

1. **Áp dụng Hệ số có nhớ $\eta = -\text{Corr}(k, N - k)$ làm Quy tắc Thích nghi (Adaptive Rule) cho `Workflow Progress (P)`:**
   - Đây là đóng góp lý thuyết cực sáng cho **Phase C & D (Partial Information + Adaptive Scheduling)**:
     - Khi DAG chưa lộ hết ($N$ chưa biết), hệ thống thống kê trực tuyến $\eta$ từ các workflow đã hoàn thành.
     - Nếu $\eta > 0$ (*memoryful* như SWE-Bench/BFCL): tự động đặt trọng số **dương** cho `Progress` (ưu tiên workflow đã đi xa hơn để xấp xỉ SRPT tối ưu Mean WCT).
     - Nếu $\eta < 0$ (*anti-memoryful* — ví dụ workload có các nhánh retry/vòng lặp cực dài kiểu đuôi nặng): tự động giảm hoặc đảo chiều trọng số `Progress` (giống LAS/Autellix) để tránh một workflow bị kẹt vòng lặp vô hạn chặn toàn bộ hệ thống!
2. **Dùng Số liệu thực đo PVLDB 2027 (Table 2 & Fig. 5, tr. 4) cho tham số $T_{\text{tool}}$ trong Simulator:**
   - Khác với Table 1 của SAGA (bị lỗi trích nhầm BurstGPT và đang là preprint), **Table 2 của Continuum** là **số liệu thực đo đáng tin cậy cao (PVLDB 2027, nhóm UC Berkeley / Ion Stoica)** từ 100 trace SWE-Bench (`10.9 ± 2.1` lượt, `Tool Time = 925 ± 3,550 ms`, CV $\approx 3.84$) và 100 trace BFCL v4 (`6.3 ± 2.3` lượt, `Tool Time = 1,923 ± 2,133 ms`, CV $\approx 1.11$), kèm kho traces mở tại `https://github.com/Hanchenli/vllm-continuum`!
3. **Dùng Empirical CDF không tham số + Cold-start 3 tầng (§4.2) cho mô hình hóa Uncertainty `U`:**
   - Thay vì ép giả định phân phối Log-normal (dễ sai lệch ở đuôi nặng như ta đã chứng minh ở SAGA), việc dùng **Empirical CDF** không tham số để ước lượng phân vị/xác suất rủi ro độ trễ tool vừa gọn nhẹ (overhead ~0.01–0.96 ms, Table 4), vừa chịu đựng cực tốt các phân phối đuôi nặng (như top 10% chiếm 94.1% trễ ở Fig. 5b).
4. **Kế thừa cơ chế mô phỏng mở rộng số lượt (Fig. 14, §6.3) & đường cong bậc 2 ước lượng Prefill (§5.2):**
   - Cách Continuum đo chi phí prefill bằng khớp đường cong bậc 2 (*quadratic curve*) trên vài mức độ dài ngữ cảnh (`1000, 2000, 4000...`, chỉ mất < 10 phút) là một phương pháp ước lượng $T_{\text{prefill}}$ cực kỳ thực tế và tường minh (minh bạch hơn hẳn phần profiling hộp đen của SAGA!).
