# Phân tích & Xác minh Paper: HexAGenT (`arXiv:2605.16637v1`)

- **Tên bài báo:** *HEXAGENT: Efficient Agentic LLM Serving via Workflow- and Heterogeneity-Aware Scheduling*
- **Tác giả:** You Peng*, Youhe Jiang*, Wenshuang Li, Xu Xu, Ke Zhou, Jiawei Jiang, Chen Wang, Binhang Yuan (HKUST / Relaxed System Lab, Webank, Wuhan University, Tsinghua University)
- **Nguồn gốc Local:** [2605.16637v1_hexagent.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2605.16637v1_hexagent.pdf) (20 trang, `arXiv:2605.16637v1 [cs.DC] 15 May 2026`)
- **Ghi chú đối chiếu của người dùng:** [user_analyze_hexagent.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_hexagent.md)
- **Tài liệu lõi của Đồ án:** [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md)

---

## 1. Tổng quan cơ chế ra quyết định của HexAGenT

HexAGenT giải quyết bài toán lập lịch các agentic workflow trực tuyến trên cụm phục vụ LLM **tách pha Prefill–Decode (P-D disaggregation)** gồm nhiều dòng GPU không đồng nhất (A100, H100, H200), với mục tiêu đạt hạn hoàn thành ở cấp độ workflow (*workflow-level scaled-SLO*).

Kiến trúc gồm 4 khối chính (§4.2, Figure 2, trang 6–7): **Workflow Front-End** (tiết lộ đồ thị trực tuyến), **Global Scheduler** (gồm *State Collector*, *Estimator*, *Joint Planner*, *Plan Dispatcher*), **Disaggregated P-D Serving Cluster** (xây trên SGLang v0.5.9), và **External Services**.

Cơ chế ra quyết định cốt lõi xoay quanh 3 công thức (Section 5, trang 8–10):

1. **Đường chân trời trực tuyến $H_w(t)$ (*Online Workflow Horizon*, §5.1):**
   - Tại thời điểm $t$, bộ lập lịch chỉ nhìn thấy đồ thị con đã lộ diện $G_w(t)$ của workflow $w$.
   - $H_w(t)$ là **thời gian hoàn thành độc lập** (*standalone completion time / isolated makespan*) của $G_w(t)$ nếu workflow đó chạy một mình trên cụm. Mỗi khi nút con mới được tiết lộ làm kéo dài đường dài nhất của $G_w(t)$, hoặc khi có thời gian thực thi thật, $H_w(t)$ được cập nhật lại.
2. **Mục tiêu Scaled-SLO (Eq. 1, §5.1, trang 8):**
   $$\min_{\pi} \alpha \quad \text{s.t.} \quad \frac{1}{|\mathcal{W}|} \sum_{w \in \mathcal{W}} \mathbf{1}\left[C_w^{\pi} \le \alpha H_w\right] \ge \tau$$
   - Trong đó $C_w^{\pi}$ là thời gian hoàn thành thực tế của workflow $w$ dưới chính sách $\pi$, còn $\tau \in \{0.95, 0.99\}$. Hai chỉ số đánh giá chính là **Req95** và **Req99** — hệ số giãn SLO $\alpha$ nhỏ nhất cần thiết để 95% (hoặc 99%) workflow kịp hoàn thành trong hạn $\alpha H_w$ (càng nhỏ càng tốt).
3. **Tỷ số dự phóng rủi ro $R_s(c, t)$ (*Projected Ratio*, Eq. 2, §5.1, trang 9):**
   $$R_s(c, t) = \frac{(t - a_w) + \Delta_s(c, t)}{H_w(t)}$$
   - Trong đó:
     - $a_w$: thời điểm workflow $w$ bắt đầu đến hệ thống (*arrival time*).
     - $(t - a_w)$: **thời gian đã trôi qua** của workflow tính tới hiện tại (*elapsed time*).
     - $\Delta_s(c, t)$: **thời gian dự kiến từ bây giờ đến khi lời gọi $c$ hoàn thành pha $s \in \{\text{Prefill}, \text{Decode}\}$** trên cặp máy ứng viên tốt nhất (bao gồm cả thời gian chờ hàng đợi, thời gian thực thi và độ trễ truyền KV).
   - **Thuật toán lập lịch (Algorithm 1, trang 10):** Chạy theo sự kiện (*event-driven*) và bất đồng bộ (*asynchronous*). Ở mỗi lượt, chọn call $c^{\star} = \arg\max_{c \in Q_s} R_s(c, t)$ (nguy cơ trễ SLO cao nhất), gán nó vào cặp máy (Prefill, Decode) cho thời điểm hoàn thành sớm nhất thỏa mãn ràng buộc dung lượng KV pha Decode (Eq. 3–4), cập nhật trạng thái giả lập $\hat{\mathcal{S}}$, rồi **tính lại điểm $R_s$ cho các call còn lại** (với hàng đợi nhỏ; hàng đợi lớn thì chạy một lượt *one-pass* để giữ chi phí thấp).

---

## 2. Làm rõ 2 mô hình ước lượng trong HexAGenT (theo yêu cầu trong ghi chú)

Trong mục *Estimator* (§4.2, §5.4, §6), HexAGenT kết hợp hai kỹ thuật nền tảng để tính $\Delta_s(c, t)$ và kiểm tra bộ nhớ KV:

### 2.1. Proxy Model-based Sequence Length Prediction (Mô hình đại diện dự đoán độ dài đầu ra)
- **Nguồn gốc:** Trích dẫn trực tiếp **SSJF** — Qiu et al., *Efficient Interactive LLM Serving with Proxy Model-Based Sequence Length Prediction*, AIOps @ ASPLOS 2024 (Ref. `[35]` / `[36]` trong HexAGenT; lưu ý hai ref này trong bài bị lặp nhau).
- **Giải quyết vấn đề gì?** Khi một LLM request mới tới, hệ thống biết chính xác độ dài đầu vào $L_{\text{in}}(c)$ (số token của prompt), nhưng **không biết trước LLM sẽ sinh ra bao nhiêu token đầu ra $L_{\text{out}}(c)$** cho tới khi chạy xong.
- **Cách hoạt động:** Người ta dùng một **mô hình học máy nhỏ gọn gọi là Proxy Model** (chẳng hạn một mô hình nhẹ dựa trên encoder nhỏ/embedding, tốn rất ít tài nguyên và chạy chỉ vài mili-giây) nhận đầu vào là *prompt + định danh mô hình đích*, để dự đoán số token đầu ra kỳ vọng $\hat{L}_{\text{out}}(c)$.
- **Vai trò trong HexAGenT (Eq. 3–4, §5.4, trang 10):** Dùng $\hat{L}_{\text{out}}(c)$ để tính nhu cầu bộ nhớ KV pha Decode:
  $$m(c) = L_{\text{in}}(c) + \hat{L}_{\text{out}}(c) \le \text{Cap}(d)$$
  và làm đầu vào cho mô hình Roofline nhằm ước lượng thời gian thực thi pha Decode.

### 2.2. Roofline-Style Latency Model (Mô hình độ trễ kiểu "Mái nhà")
- **Nguồn gốc:** Trích dẫn mô hình Roofline kinh điển của Williams, Waterman & Patterson (CACM 2009, Ref. `[44]`) và bản áp dụng cho LLM/MoE của MoE-Lightning (ASPLOS 2025, Ref. `[4]`).
- **Bản chất là gì?** Mô hình Roofline phân tích hiệu năng GPU dựa trên việc xác định **nút thắt cổ chai (bottleneck)** giữa hai giới hạn vật lý của phần cứng:
  1. **Giới hạn năng lực tính toán (*Compute-bound*):** Tổng số phép toán dấu phẩy động cần làm chia cho tốc độ tính đỉnh của GPU (FLOP/s).
  2. **Giới hạn băng thông bộ nhớ (*Memory-bandwidth-bound*):** Tổng lượng dữ liệu (trọng số model + KV-cache) phải đọc/ghi từ bộ nhớ HBM chia cho băng thông bộ nhớ của GPU (GB/s).
- **Công thức tư duy gốc (Williams et al., 2009):**
  $$T_{\text{exec}} \approx \max\left(\frac{\text{FLOPs}}{\text{Peak Compute}}, \; \frac{\text{Bytes Transferred}}{\text{Memory Bandwidth}}\right)$$
- **Áp dụng vào LLM trong HexAGenT:**
  - Pha **Prefill** xử lý toàn bộ prompt song song → mật độ tính toán cao → thường bị **Compute-bound** (thời gian phụ thuộc mạnh vào $L_{\text{in}}$ và sức mạnh tính toán FLOP/s của GPU A100/H100/H200).
  - Pha **Decode** sinh từng token một nhưng mỗi bước đều phải nạp lại toàn bộ trọng số mô hình và KV-cache từ HBM → bị **Memory-bandwidth-bound** (phụ thuộc vào $L_{\text{in}} + \hat{L}_{\text{out}}$, kích thước batch và băng thông HBM).
  - Nhờ mô hình Roofline, bộ mô phỏng sự kiện rời rạc (*standalone event-driven simulator*, 4.6K dòng Python — §6, tr. 11) của HexAGenT ước lượng được nhanh thời gian chạy trên từng dòng GPU mà không cần chạy thử GPU thật.

---

## 3. Đối chiếu 8 Features của Thesis trong HexAGenT

| # | Feature trong Thesis | Mức độ xuất hiện trong HexAGenT | Cách mô hình hóa / Công thức trong HexAGenT | Vai trò trong quyết định của HexAGenT | Đánh giá cơ sở (Grounding) cho Thesis |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | **Dependency / readiness** | **RẤT RÕ RÀNG & CHUẨN MỰC** | **§4.1 (Figure 1, tr. 6) & §5.1 (tr. 8):** Mô hình *online-revealed DAG* $G = (V, E)$, đồ thị con đã lộ $G_w(t)$. Nút con chỉ *runnable* khi tất cả nút cha đã xong, tạo thành **runnable frontier**. | Chỉ các lời gọi trong *runnable frontier* ($Q_s$) mới được đưa vào Algorithm 1 để lập lịch; kết thúc Decode sẽ mở khóa các nút con mới (§4.3, §5.2). | **Cơ sở CỰC MẠNH.** Hỗ trợ đầy đủ cả chuỗi tuần tự (ShareGPT), gọi tool (BFCL-v3) và nhánh song song (LATS). |
| 2 | **Criticality** (Đường găng) | **Gián tiếp / Giới hạn ở phần đã lộ** | **§5.1 (tr. 8):** $H_w(t)$ là *isolated makespan* (độ dài đường găng) của phần đồ thị **đã lộ** $G_w(t)$. | Dùng $H_w(t)$ làm mẫu số trong Eq. 2. **KHÔNG tính đường găng còn lại phía sau nút $c$** vì giả định chưa thấy tương lai. Do đó hai nhánh song song cùng ở frontier chia sẻ chung $a_w$ và $H_w(t)$, không phân biệt được nhánh nào có đường găng tương lai dài hơn. | **Cơ sở MỘT PHẦN.** Chứng minh giới hạn cố hữu của *Criticality* dưới chế độ *Frontier-only*: chỉ tính được đường găng đã lộ, không biết đường găng còn lại. |
| 3 | **Downstream impact** | **Không có trong thuật toán** | Không định nghĩa fan-out hay số nút downstream bị chặn vì tuân thủ nghiêm ngặt chế độ *online reveal* ("never plans the full workflow graph upfront", §4.1). | Không tham gia vào Eq. 2 hay Algorithm 1. | **Chưa có cơ sở từ HexAGenT.** Tương tự SAGA, cần khảo sát tiếp ở các bài báo biết cấu trúc DAG sâu hơn (như TOPAS, FATE, Helium). |
| 4 | **Workflow progress** | **Gián tiếp (dạng tiến độ theo thời gian SLO)** | **Eq. 2 (§5.1, tr. 9):** Tỷ số $\frac{t - a_w}{H_w(t)}$ phản ánh tỷ lệ thời gian đã trôi qua so với đường chân trời hiện tại. Ngoài ra so sánh với *attained service* của Autellix-ATLAS (§7.2, §7.4). | Đẩy độ ưu tiên tăng lên khi workflow đã tiêu tốn nhiều thời gian so với $H_w(t)$. Tác giả nhấn mạnh (§7.4): chỉ đo *attained service* (lượng việc đã làm) không đủ bằng đo *nguy cơ vượt mục tiêu hoàn thành*. | **Cơ sở KHÁ TỐT** về mặt định hướng: cho thấy *Progress* nên được nhìn tương đối so với mục tiêu hoàn thành ($H_w$), không nên chỉ là số bước đã chạy tuyệt đối. |
| 5 | **Remaining work** | **CÓ (mức call hiện tại $\Delta_s$, KHÔNG cộng phần chưa lộ)** | **§4.2, §5.1, §5.4:** Ước lượng cho từng call sẵn sàng bằng **Proxy Model** ($\hat{L}_{\text{out}}$) + **Roofline model** → cho ra $\Delta_s(c, t)$. | Tham gia trực tiếp vào tử số của Eq. 2 và bước chọn cặp máy Prefill–Decode hoàn thành sớm nhất trong Algorithm 1. Không ước lượng tổng phần việc chưa lộ của workflow. | **Cơ sở MẠNH** cho cách ước lượng thời gian call đơn lẻ dưới *Partial Information*, kèm bằng chứng chịu lỗi tốt (Table 5: sai số 30% vẫn ổn định). |
| 6 | **Waiting time** (chống starvation) | **RẤT RÕ RÀNG** | **Eq. 2 (§5.1, tr. 9):** Nằm trong cả $(t - a_w)$ (thời gian đã trôi qua cấp workflow) lẫn $\Delta_s(c, t)$ (thời gian chờ hàng đợi Prefill/Decode). Trích dẫn nền tảng **LLF** (Davis et al. 1993 `[6]`, Stankovic et al. 1998 `[40]`). | Khi workflow phải chờ lâu, $(t - a_w)$ tăng tuyến tính làm $R_s(c, t)$ tăng dần → tự động chống bỏ đói (*anti-starvation*) ở cấp workflow và kéo giảm mạnh độ trễ đuôi Req99. | **Cơ sở MẠNH.** Có nguồn toán học kinh điển (LLF) và minh chứng thực nghiệm rõ ràng (Table 3: Workflow-LLF là baseline mạnh nhất). |
| 7 | **Uncertainty** | **Chỉ ở bối cảnh (KHÔNG có biến $U$ trong hàm điểm)** | Thừa nhận bất định từ *online DAG revelation* (§1) và sai số ước lượng thời gian (§7.6). | **Không đưa biến Uncertainty $U(r,t)$ vào hàm xếp hạng.** Xử lý hoàn toàn theo kiểu phản ứng thụ động (*reactive*): đợi nút mới lộ mới tính lại $H_w(t)$. | **Cơ sở TỐT cho Research Gap:** HexAGenT chưa khai thác chủ động tín hiệu bất định hay học thích nghi trọng số khi độ bất định thay đổi. |
| 8 | **Cache / KV state** | **CHỈ xét dung lượng & truyền KV (bỏ qua Prefix Reuse)** | **Eq. 3–4 (§5.4, tr. 10):** $m(c) = L_{\text{in}}(c) + \hat{L}_{\text{out}}(c) \le \text{Cap}(d)$ và độ trễ truyền KV theo băng thông giữa các loại GPU (§4.2). | Dùng làm điều kiện ràng buộc khả thi (*admission/capacity check*) và chi phí chuyển pha P→D khi chọn cặp máy; **không tối ưu tái sử dụng tiền tố (prefix reuse)** giữa các bước trong workflow. | **Cơ sở TỐT** giúp tách bạch rõ hai khía cạnh của KV state: *memory capacity/transfer* (HexAGenT) vs. *prefix reuse* (SAGA). |

---

## 4. Xác minh & Phản biện ghi chú của người dùng (`user_analyze_hexagent.md`)

Đối chiếu toàn bộ các mục trong [user_analyze_hexagent.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_hexagent.md) với bản PDF gốc:

1. **Điểm thiếu của HexAGenT (Information Sufficiency / Ablation từng feature; bỏ qua Prefix Reuse & Tool Latency biến thiên):**
   - **Xác minh:** **Hoàn toàn chính xác!** Đặc biệt khi kiểm tra **Section 6 (trang 11)**, simulator của HexAGenT chỉ mô phỏng vòng đời của lời gọi LLM (`waiting prefill → prefill → KV transfer → waiting decode → decode → completion`), **hoàn toàn bỏ qua thời gian chờ thực thi công cụ ($T_{\text{tool}}$)** vốn là đặc trưng lớn của agent ngoài thực tế (như SAGA chỉ ra).
2. **Về ký hiệu `G_w(t)` và `runnable frontier` (so với `Plan110.md`):**
   - **Xác minh trích dẫn:** Khái niệm *online-revealed DAG* và *runnable frontier* nằm ở **Section 4.1 & Figure 1 (tr. 6)**; ký hiệu toán học **`G_w(t)`** nằm ở **Section 5.1 (tr. 8)**. Cần dẫn đủ cả hai mục.
   - **Kiểm tra đối chiếu với [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md):** Trong `Plan110.md` hiện mới có ký hiệu trạng thái tổng quát $S_t$ (Mục 4.2) và mô tả bằng lời *partial DAG / frontier-only* (Mục 7.3), **chưa có ký hiệu hình thức $G_{\text{obs}}(t)$ hay $G_w(t)$**. Việc bổ sung định nghĩa $G_w(t)$ (hoặc $G_{\text{obs}}(t)$) và *runnable frontier* vào tài liệu thiết kế của mình là bước chuẩn hóa toán học rất cần thiết.
3. **Bằng chứng ở Section 7.5 (Table 4 — Cụm đồng nhất) — CẦN LƯU Ý PHẢN BIỆN CHẶT CHẼ:**
   - **Xác minh số liệu:** Table 4 (tr. 15) đúng là chứng minh trên cụm đồng nhất 4P+4D, HexAGenT vẫn giảm **24.8% Req95 / 36.8% Req99** (Llama trên H200) và **23.1% Req95 / 33.9% Req99** (Qwen trên A100).
   - **Phản biện xây dựng (tránh hớ trước Hội đồng):** Bạn kết luận *"không cần P-D disaggregation hay cụm GPU không đồng nhất vẫn khai thác được giá trị cốt lõi"*. Thực tế, **Table 4 vẫn là cụm tách pha 4P+4D (có P-D disaggregation)**, nó chỉ bỏ yếu tố *GPU không đồng nhất*! Do đó, để lập luận thép không bị bắt bẻ, cần trích dẫn **song song 2 bằng chứng**:
     - **Table 1 (§3, tr. 5):** Chỉ cần thay đổi duy nhất thứ tự hàng đợi từ *Per-call FCFS* sang *Workflow-FCFS* (không cần tối ưu đặt máy P-D) đã giảm trung bình **31.4% Req95 và 23.3% Req99**.
     - **Table 4 (§7.5, tr. 15):** Ngay cả khi tất cả GPU giống hệt nhau (homogeneous), lập lịch nhận thức workflow vẫn giảm **23.1%–36.8%** độ trễ đuôi.
4. **Về `W (Waiting)` và `R (Remaining)` trong ghi chú:**
   - **Phản biện tinh tế cho `W`:** Trong Eq. 2, đại lượng $(t - a_w)$ là **thời gian đã trôi qua ở cấp workflow** (*workflow elapsed time*), không phải *per-call queue waiting time* (thời gian nằm chờ trong hàng đợi của riêng một request lẻ). Khi đưa vào Thesis, ta nên ghi rõ phân biệt hai khái niệm này vì chúng có tác động rất khác nhau: *workflow elapsed time* bảo vệ các workflow dài có nhiều bước, còn *call waiting time* bảo vệ từng request đơn lẻ bị kẹt hàng đợi.
   - **Góp ý về Section 7.6 (Table 5 — tiêm sai số 10%–30%):** Dù bạn đánh dấu là "KHÔNG QUAN TRỌNG", phương pháp *deterministic multiplicative error* này rất dễ cài đặt trong simulator và cực kỳ đắt giá để bảo vệ tính thực tiễn của feature **Remaining Work** trước câu hỏi phản biện: *"Ngoài thực tế không biết chính xác thời gian chạy thì thuật toán có hỏng không?"*
5. **Lưu ý nhỏ về tính nhất quán số liệu trong bài HexAGenT:**
   - Abstract/Section 1 báo cáo mức giảm trung bình **20.1% / 33.0%**, còn Table 2 (§7.4, riêng cụm dị chủng) báo cáo trung bình **13.0% / 24.5%**. Khi trích dẫn số liệu của HexAGenT vào báo cáo đồ án, nên dẫn **đích danh từng bảng (Table 1, 2, 3, 4)** để tránh mâu thuẫn số liệu.

---

## 5. Ta có thể tham khảo đưa vào bài toán của mình như thế nào?

1. **Chuẩn hóa mô hình hóa *Partial Information* (Giai đoạn 1):**
   - Kế thừa trực tiếp định nghĩa **Online-revealed DAG** $G_w(t)$ và **Runnable Frontier** (§4.1, §5.1) làm định nghĩa chuẩn cho kịch bản *Frontier-only* trong Phase C của [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L131-L133).
   - Kế thừa chỉ số đánh giá **Scaled-SLO (`Req95`, `Req99`)** (Eq. 1, §7.3) bên cạnh *Mean WCT* và *P95/P99 WCT*, vì *Scaled-SLO* chuẩn hóa theo độ dài gốc $H_w$ của từng workflow — cực kỳ công bằng khi trộn nhiều workflow ngắn/dài khác nhau (Linear, Fork-Join, Diamond, Dynamic)!
2. **Bổ sung bộ Baseline mạnh & chuẩn học thuật (Giai đoạn 2):**
   - Từ Table 1 & §7.2 của HexAGenT, ngoài FIFO/SJF, ta có cơ sở trích dẫn trực tiếp để đưa **Workflow-FCFS** và **Workflow-LLF** (Least-Laxity-First) vào bộ baseline, giúp phần thực nghiệm thuyết phục hơn hẳn các baseline request-level đơn giản.
3. **Thiết kế mô hình chi phí & Workload thực tế cho Simulator:**
   - Có thể áp dụng **cách tiếp cận mô phỏng sự kiện rời rạc kết hợp công thức ước lượng độ trễ kiểu Roofline** (§6) + **kiểm thử độ nhạy bằng sai số ước lượng nhân 10%–30%** (§7.6) cho feature `Remaining Work`.
   - Tham khảo 3 họ cấu trúc workload đại diện của HexAGenT (**ShareGPT** — chuỗi tuần tự, **BFCL-v3** — gọi tool, **LATS** — cây phân nhánh song song mạnh, §7.1) để đối chiếu và làm giàu các dạng đồ thị Linear / Fork-Join / Dynamic trong Mục 2.4 của `Plan110.md`, **đồng thời bổ sung thêm độ trễ công cụ ($T_{\text{tool}}$)** mà HexAGenT đang bỏ sót!
4. **Định vị Research Gap sắc bén giữa SAGA và HexAGenT:**
   - **SAGA:** Mạnh về KV-cache + Tool latency + Uncertainty ở tầng cache, nhưng yếu khi mất explicit hints và chỉ xét chuỗi ReAct đơn giản.
   - **HexAGenT:** Mạnh về Online-revealed DAG + Heterogeneous P-D + Scaled-SLO, nhưng đóng gói cứng một công thức duy nhất (không khảo sát *Information Sufficiency / Feature Ablation*), không mô hình hóa *Tool latency* biến thiên, và xử lý *Uncertainty* hoàn toàn thụ động (không có feature `U` hay thích nghi trọng số).
   - **Đồ án của ta:** Đứng chính giữa khoảng trống đó — trả lời câu hỏi **Information Sufficiency** (tập feature nhỏ nhất nào là đủ cho queue scheduling trên DAG đa nhánh?) và **Adaptive Scheduling dưới Partial Information & Uncertainty** (có cả biến thiên độ trễ tool lẫn tiết lộ nhánh động).
