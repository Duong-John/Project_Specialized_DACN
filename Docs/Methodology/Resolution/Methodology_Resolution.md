# Quyết định Phương pháp luận Cốt lõi: Chuẩn hóa State, Kiến trúc Scheduler & Giao thức Thực nghiệm (`Methodology_Resolution`)

- **Vị trí trong lộ trình:** [PLAN.md — Mục 2.2.a](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/PLAN.md#L22) *(Cột mốc nền tảng — Fundamental Milestone)*.
- **Tài liệu đầu vào:** [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md) và bộ 5 tài liệu tổng hợp khảo sát chéo trong `Docs/Methodology/Cross_Analogy_Results/` ([Discrete_Analogy.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Discrete_Analogy.md), [Cross_Analogy.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Cross_Analogy.md), [Data_Benchmark.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Data_Benchmark.md), [Cross_Cited.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Cross_Cited.md), [Other_Methods.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Other_Methods.md)).
- **Trạng thái:** Đã thảo luận phản biện và thống nhất hoàn chỉnh làm **cột mốc chuẩn** cho các bước 2.2.b (`Dataset_Benchmark_Resolution.md`), 2.2.c (`Simulator_Resolution.md`) và toàn bộ các giai đoạn thực nghiệm sau.

---

## 1. Tuyên ngôn Định vị Nghiên cứu & Điều chỉnh Trình tự Kỹ thuật

### 1.1. Bối cảnh và Nhận định Thẳng thắn về Tên Đề tài gốc vs. `Plan110.md`
Tên đề tài chính thức của Đồ án chuyên ngành là:
> **"Nghiên cứu và phát triển giải thuật lập lịch dựa trên đặc điểm thực thi của workflow AI agent trên hạ tầng tính toán hiệu năng cao"**

Trong khi đó, tài liệu định hướng [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md) chốt hướng **Minimal Sufficient Workflow State + Adaptive Scheduling under Partial Information**. Sau khi hoàn tất khảo sát sâu 9 công trình trong Mục 1 & Mục 2.1, ta nhận thấy hai sự thật khoa học quan trọng:
1. **Khoảng trống thuật toán lớn nhất nằm ở lập lịch thích nghi cho DAG động / quan sát một phần:** Trong 7 bài LLM Agent Serving gần đây, đa số (5/7 bài) vẫn giả định DAG tĩnh hoặc chuỗi ReAct tuần tự. Chỉ duy nhất **HexAGenT** xử lý *online-revealed DAG* thực sự, nhưng lại bỏ qua độ trễ công cụ $T_{\text{tool}}$ và chưa có cơ chế thích nghi theo độ bất định `U`. **Chưa có công trình nào trong cả 9 bài** đưa trực tiếp tín hiệu bất định `U` vào hàm ưu tiên hàng đợi thích nghi trên DAG đa nhánh.
2. **Vị trí hợp lý của *Minimal Sufficient State* trong kỹ thuật hệ thống:** Nếu đặt việc "lọc tập State tối giản" tách rời như một bài toán đứng trước cả thiết kế kiến trúc thuật toán, đề tài dễ tạo cảm giác chỉ là thực nghiệm chọn đặc trưng trên một công thức cộng tuyến tính đơn giản. Trong các công trình hệ thống uy tín (như HEFT §6, FATE Tables 3 & 10, TOPAS Fig. 5), phân tích tối giản đặc trưng là **cơ sở thiết kế và bước tối ưu hóa công thức** nhằm chứng minh giải thuật đề xuất đạt hiệu năng sát mốc giàu thông tin nhưng gọn nhẹ và có *overhead* thấp.

### 1.2. Tuyên bố Trình tự Kỹ thuật Thống nhất (Không thay đổi Thesis)
Đồ án **giữ nguyên toàn bộ 6 câu hỏi nghiên cứu (RQ1–RQ6) và 5 giả thuyết (H1–H5)** của [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L118-L136), nhưng tổ chức lại **góc nhìn và trình tự kỹ thuật** sao cho ăn khớp 100% với tên Đồ án gốc:
- **Trái tim thuật toán (*Algorithmic Core*):** Thiết kế và phát triển **Giải thuật Lập lịch Thích nghi theo Độ bất định cho Workflow AI Agent động trên môi trường Quan sát Một phần** (*Uncertainty-Aware Adaptive Workflow Scheduler*).
- **Chân đế khoa học & Tối ưu công thức (*Empirical Justification*):** Sử dụng khung chuẩn hóa State và giao thức *Ablation* công bằng (**RART**) để: *(i)* tối ưu gọn không gian trạng thái của giải thuật về tập **Minimal Sufficient State** ($S_{\min}$), và *(ii)* chứng minh định lượng lợi thế của cơ chế thích nghi theo `U` khi chuyển từ DAG tĩnh sang DAG động có nhiễu và $T_{\text{tool}}$ biến thiên.

### 1.3. Nguyên tắc Một Kiến trúc Duy nhất cho cả Full và Partial (*Unified Scheduler with Graceful Degradation*)
Đồ án **KHÔNG** xây dựng hai bộ lập lịch tách biệt cho chế độ *Full DAG* và *Partial Information*. Toàn hệ thống chỉ sử dụng **một kiến trúc giải thuật duy nhất**, nhận đầu vào là góc nhìn đồ thị quan sát được tại thời điểm $t$, ký hiệu $\mathcal{I}_t$:
- **Vai trò vận hành (*Graceful Degradation*):** Nếu hệ thống AI agent khai báo trước toàn bộ DAG ($\mathcal{I}_t = G_{\text{full}}$), giải thuật tự động khai thác đầy đủ cấu trúc đường găng. Nếu agent chạy động (ReAct / LATS / nhánh điều kiện) chỉ lộ dần biên sẵn sàng ($\mathcal{I}_t = G_{\text{revealed}}(t)$), **chính công thức đó** tự co về phần đã lộ, đồng thời độ bất định $U(r,t)$ tăng lên làm bộ lập lịch tự động giảm phụ thuộc vào ước lượng xa và chuyển trọng tâm sang các tín hiệu quan sát chắc chắn.
- **Vai trò thực nghiệm của chế độ `Full DAG`:** Chế độ `Full DAG` đóng vai trò **Mốc tham chiếu giàu thông tin (*Upper-Information Reference*, khớp `Plan110.md §8.3`, không phải lời giải tối ưu toàn cục *optimal oracle*)** giúp: *(1)* phát hiện các State dư thừa ngay ở điều kiện lý tưởng (ví dụ quan hệ trùng lặp giữa `P` và `R`), và *(2)* làm chuẩn đo mức suy giảm hiệu năng (*Degradation Benchmark*) khi bịt dần thông tin từ `Full → Partial H-hop → Frontier-only`.

---

## 2. Ba Cạm bẫy Phương pháp luận cần Khóa chặt trước Hội đồng

Dựa trên phân tích xung đột trong [Cross_Analogy.md (§2)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Cross_Analogy.md#L26-L64), nếu giữ nguyên cách làm ngây thơ bằng công thức cộng tuyến tính cố định trong [Plan110.md (§4.3)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L110-L114), thực nghiệm *Ablation Study* sẽ gặp **3 lỗ hổng chí mạng**:

1. **Cạm bẫy 1 — Thiên lệch do định nghĩa yếu (*Operationalization Bias*):**
   - Nếu mô hình hóa một State bằng công thức có khuyết điểm cố hữu (ví dụ dùng `Total Float` $\text{TF}=0$ của CPM 1959 khiến nút găng của workflow dài 10s và workflow ngắn 2s có điểm bằng nhau; hoặc dùng *unweighted depth* của Helium bỏ qua trọng số thời gian; hoặc nhầm `W` với $C_{\text{wait}}$ chờ GPU rảnh của FATE), State đó sẽ bị đánh giá thấp một cách oan uổng trong *Ablation Study*.
2. **Cạm bẫy 2 — Lỗi "bỏ State nhưng giữ nguyên trọng số" (*Weight-Coupling Confounding*):**
   - Nếu tìm một bộ trọng số cố định $(\alpha, \beta, \gamma, \delta, \varepsilon, \zeta)$ cho Full-State rồi đơn giản gán $\delta = 0$ để đánh giá tập thiếu `R`, sự sụt giảm hiệu năng bị trộn lẫn giữa *giá trị thông tin thực sự của `R`* và *việc các trọng số còn lại không còn tối ưu*.
   - **Tiền lệ học thuật chứng minh:** Công trình **ROAR — RemOve And Retrain** (Hooker, Erhan, Kindermans, & Kim, *NeurIPS 2019*, [arXiv:1806.10758](https://arxiv.org/abs/1806.10758)) chứng minh việc loại bỏ đặc trưng mà đóng băng trọng số tạo ra nhiễu lệch phân phối; để đo đúng giá trị thông tin của từng tập con đặc trưng, bắt buộc phải **tối ưu/huấn luyện lại mô hình** cho mỗi tập con bị lược bỏ rồi mới kiểm thử trên tập độc lập.
3. **Cạm bẫy 3 — Ép các quan hệ phi tuyến & xung đột dấu vào phép cộng tuyến tính (*Structural Mismatch*):**
   - **Xung đột dấu của `R` và `P`:** Tối ưu Mean WCT (nguyên lý **SRPT** và hệ số có nhớ $\eta > 0$ của **Continuum**) cần ưu tiên việc còn ít (`R` nhỏ / `P` lớn); trong khi tối ưu P99/SLO (**SAGA AFS**, **HexAGenT LLF**) lại đặt `R` hoặc thời gian đã trôi ở tử số theo dạng tỷ số. Ngoài ra, ở *Full DAG*, $P = 1 - R/W_w$ dư thừa toán học, nhưng ở *Partial Info* thì `P` (đã quan sát chắc chắn) tách biệt hoàn toàn với `R` (ước lượng có nhiễu).
   - **Bản chất NHÂN của cơ chế chống bỏ đói (`W`):** **TOPAS (Eq. 12)** chứng minh hàm già hóa logarit dạng nhân bảo vệ đuôi P95/P99 tốt hơn phép cộng tuyến tính thô (vốn dễ bị quá yếu không cứu được đuôi, hoặc quá mạnh biến thành FIFO).
   - **Bản chất ĐIỀU BIẾN (*Meta-state*) của `Uncertainty (U)`:** Thay vì cộng tuyến tính một hằng số $+\zeta U$ tách rời khỏi các ước lượng, vai trò đúng bản chất của `U` là **cổng điều chỉnh độ tin cậy (*confidence modulator / risk-averse discounting*)** tác động trực tiếp lên trọng số của các biến ước lượng tương lai (`C`, `D`, `R`) khi môi trường trở nên bất định.

---

## 3. Chuẩn hóa Định nghĩa 8 Features (Phương án Canonical Grounded + Information-Projection)

### 3.1. Lý do chọn Phương án Lai (*Canonical Grounded + Information-Projection*)
Thay vì *(1) Mượn chắp vá nguyên bản* (gây lệch thứ nguyên giây vs. số nút và gãy khi chuyển sang Partial Info) hoặc *(2) Tự định nghĩa tùy ý* (khó chứng minh tính đại diện cho literature), Đồ án áp dụng **Phương án 3**:
1. Chọn **1 định nghĩa chuẩn tắc (Canonical)** có cơ sở mạnh nhất từ 9 bài báo cho từng State (nêu rõ lý do loại các biến thể có nhược điểm).
2. Định nghĩa tường minh **phép chiếu theo mức thông tin quan sát** $\mathcal{I}_t \in \{\text{Full}, \text{Partial-}H, \text{Frontier-only}\}$ để cùng 1 công thức vận hành mượt ở mọi chế độ.
3. Chuẩn hóa thứ nguyên đồng nhất trong hàng đợi sẵn sàng $\mathcal{R}_t$ về `[0, 1]`.
4. Khóa tính khách quan bằng **Kiểm thử nhạy cảm định nghĩa (Lớp phản biện 1)** ở Mục 5.

### 3.2. Phân tách 4 Vai trò Chức năng của 8 Features

| Nhóm vai trò | Feature (từ `Plan110.md`) | Định nghĩa chuẩn tắc (*Canonical Operationalization*) & Giải thích ký hiệu | Cơ sở trích dẫn chính | Phép chiếu theo mức thông tin $\mathcal{I}_t$ |
| :--- | :--- | :--- | :--- | :--- |
| **Nhóm 1: Ràng buộc khả thi** *(Feasibility Gate — luôn bật)* | **1. Dependency / Readiness** | Tập nút sẵn sàng tại thời điểm $t$: $\mathcal{R}_t = \{v \notin \mathcal{C}_t : \text{Pa}(v) \subseteq \mathcal{C}_t\}$, trong đó $\mathcal{C}_t$ là tập nút đã hoàn tất, $\text{Pa}(v)$ là tập nút cha (hỗ trợ ngữ nghĩa hội tụ AND và rẽ nhánh OR). | **HexAGenT (§4.1)**, **FATE (§2)**, **KVFlow (§3.1)**, **CPM/HEFT**. | Luôn quan sát chính xác tại biên chạy (*runnable frontier*) ở mọi chế độ; mọi scheduler kể cả FIFO đều chỉ chọn nút từ $\mathcal{R}_t$. |
| **Nhóm 2: 5 Biến Trạng thái Ưu tiên** *(Core States — đối tượng chính của RART Ablation)* | **2. Criticality (`C`)** | **Đường găng có trọng số còn lại (*Weighted Remaining Critical Path*):** $C(v, t \mid \mathcal{I}_t) = \hat{w}_v + \max_{u \in \text{Succ}_{\mathcal{I}_t}(v)} \big(\hat{d}_{\text{tool}}(v, u) + C(u, t \mid \mathcal{I}_t)\big)$, với $\hat{w}_v$ là thời lượng LLM ước lượng của nút $v$ (giây), $\hat{d}_{\text{tool}}(v, u)$ là độ trễ công cụ/cạnh giữa $v$ và $u$ (giây), $\text{Succ}_{\mathcal{I}_t}(v)$ là tập nút con nhìn thấy được. | **HEFT (Eq. 8 — `rank_u`)**, **CPM (1959 — `b-level`)**, **TOPAS (Eq. 5–6)**. *(Loại `TF=0` vì không phân biệt được workflow dài–ngắn; loại unweighted depth vì bỏ trọng số).* | • *Full:* Đường găng tới nút đích.<br>• *Partial-$H$:* Cắt cụt tại độ sâu $H$ tầng ($H=1,2$ theo FATE Table 10).<br>• *Frontier-only:* Co về $\hat{w}_v$ (hoặc kết hợp đường găng phần đã lộ $H_w(t)$ kiểu HexAGenT). |
| | **3. Downstream Impact (`D`)** | **Số nút kế tiếp được mở khóa ngay (*Immediate Unlockable Fan-out*):** $D(v, t \mid \mathcal{I}_t) = \sum_{u \in \text{Succ}_{\mathcal{I}_t}(v)} \mathbb{I}\big[\text{Pa}(u) \setminus \{v\} \subseteq \mathcal{C}_t\big]$, trong đó hàm chỉ thị $\mathbb{I}[\cdot] = 1$ nếu hoàn thành $v$ làm nút con $u$ lập tức sẵn sàng (tách đúng ngữ nghĩa *fork* và *join*). | **TOPAS (Eq. 11 — $n_a(t)$)**, **FATE (Table 10: $H=1,2$ đủ thu lợi ích)**. | • *Full & Partial-$H$ ($H \ge 1$):* Tính chính xác trên tầng kề kế tiếp.<br>• *Frontier-only:* Bằng $0$ (chưa lộ nút con). |
| | **4. Workflow Progress (`P`)** | Tiến độ đã hoàn thành của workflow $w$ chứa nút $v$: $P(w, t \mid \mathcal{I}_t) = \frac{S_w(t)}{S_w(t) + \hat{R}(w, t \mid \mathcal{I}_t)}$ dưới *Full DAG*; hoặc dùng chính dịch vụ/số bước đã tích lũy $S_w(t)$ kết hợp dấu hệ số có nhớ $\eta = -\text{Corr}(k, N-k)$ dưới *Partial / Frontier-only*. | **Continuum (§4.1 — hệ số $\eta$)**, **TOPAS (Eq. 4–6)**, **Autellix ([arXiv:2502.13965](https://arxiv.org/abs/2502.13965) — PLAS/ATLAS)**. | **Giữ song song với `R`:** Ở *Full DAG* chứng minh $P \approx 1 - R/W_w$ (dư thừa); ở *Partial / Frontier* chứng minh $S_w(t)$ là tín hiệu chắc chắn không bị nhiễu ước lượng. |
| | **5. Remaining Work (`R`)** | **Tổng khối lượng ước lượng còn lại của workflow $w$:** $R(w, t \mid \mathcal{I}_t) = \sum_{u \in \text{Pending}_{\mathcal{I}_t}(w)} \hat{w}_u$ (tính bằng giây GPU; khi có phân phối phần dư dùng kỳ vọng có điều kiện $\mathbb{E}[Z_{w,u}(t)]$). | **SAGA (Eq. 9 — `work_remain`)**, **TOPAS (Eq. 4 — $Z_{i,v}$)**, **HexAGenT (§4.2)**. | • *Full:* Tổng phần còn lại của cả DAG.<br>• *Partial-$H$:* Tổng nút đang chờ trong cửa sổ $H$ tầng.<br>• *Frontier-only:* Tổng các nút sẵn sàng hiện tại của $w$ *(trên biên đa nhánh song song $R > C$ tách rõ Global/Local; riêng chuỗi đơn 1 nút thì $C, R$ cùng co tự nhiên về $\hat{w}_v$ với hệ số hiệu dụng $w_C - w_R$ và được cổng `U` chiết khấu để nhường quyền cho `P, W`)*. |
| | **6. Waiting Time (`W`)** | **Tuổi chờ cấp Workflow (*Workflow-level Elapsed/Aging*):** $W(w, t) = \frac{t - a_w}{H_{\text{age}}}$, chốt cứng $\tau_w = a_w$ là **thời điểm workflow $w$ đến hệ thống** và $H_{\text{age}} > 0$ là hằng số chuẩn hóa thang thời gian già hóa (giây). | **TOPAS (Eq. 12 & Fig. 5)**, **HexAGenT (Eq. 2)**, **Continuum (§4.3)**. *(Loại $C_{\text{wait}}$ của FATE vì khác nghĩa).* | **Bất biến theo $\mathcal{I}_t$:** Luôn quan sát chính xác 100% ở mọi chế độ Full, Partial hay Frontier-only. |
| **Nhóm 3: Biến điều biến thích nghi** *(Adaptive Meta-State)* | **7. Uncertainty (`U`)** | Đại lượng không thứ nguyên $U(r, t) = \max\big(U_{\text{time}}(r, t),\, U_{\text{struct}}(r, t)\big) \in [0, 1]$ tổng hợp bất định thời gian/tool ($U_{\text{time}}$ từ $\text{CV}_{\text{emp}}$) và bất định cấu trúc nhánh ($U_{\text{struct}}$ từ $H_{\text{branch}}$ hoặc phần chưa lộ) — xem công thức tường minh ở **Mục 3.2.1**. | **Continuum (§4.2 — Empirical CDF)**, **SAGA (§3.2, Table 10 — $P(v\to u)$ & CV)**, **CPM (1959 — §I.2)**. *(Khoảng trống mới: lần đầu đưa trực tiếp vào queue scheduling).* | • *Full tĩnh & nhiễu thấp:* $U \to 0$.<br>• *Partial / DAG động / CV cao:* $U \to 1$, kích hoạt cổng giảm suy $\exp(-\lambda_k U)$. |
| **Nhóm 4: Tầng trực giao** *(Orthogonal Scope — cố định nền)* | **8. Cache / KV State** | Giữ cố định cấu hình KV-cache nền giống nhau cho mọi scheduler trong *Ablation* chính (không trộn thành biến điểm hàng đợi), chỉ mở rộng nếu khảo sát *confounder* ở bước phụ. | **KVFlow (§4–5: trực giao & giới hạn khi decode dài/tải cao)**, **Helium (Table 7)**, **FATE (Table 3: +1.41%)**. | Cố định nhất quán qua mọi mức thông tin để cô lập hiệu ứng thuần túy của lập lịch hàng đợi. |

### 3.2.1. Công thức Tường minh & Cơ chế Tương tác của `Uncertainty U(r, t)`
Để loại bỏ mọi mơ hồ khi hiện thực hóa, `Uncertainty U(r, t)` được định nghĩa tường minh gồm **2 thành phần bất định vật lý độc lập** của workflow AI agent:

1. **Bất định Thời gian thực thi & Độ trễ Công cụ ($U_{\text{time}}$):** Phản ánh độ phân tán đuôi nặng của thời lượng xử lý nút và độ trễ công cụ $T_{\text{tool}}$ tích lũy trực tuyến qua *Empirical CDF* theo từng `tool_type` (kèm ngưỡng *cold-start* $K = 30\text{–}100$ mẫu đầu tiên như SAGA §3.3 & Continuum §4.2). Với nút $v$ có nhiều cạnh ra mang `tool_type` khác nhau, $\text{CV}_{\text{emp}}(r, t)$ lấy theo **$\max$ trên các cạnh ra** (đồng nhất nguyên tắc nút thắt); với nút đích hoặc chế độ `Frontier-only` chưa lộ cạnh ra thì fallback về $\text{CV}_{\text{emp}}$ toàn cục tích lũy online (và bằng $0$ nếu workload thuần LLM không gọi tool). Phép nén đơn điệu không tham số về $[0, 1)$:
   $$U_{\text{time}}(r, t) = \frac{\text{CV}_{\text{emp}}(r, t)}{1 + \text{CV}_{\text{emp}}(r, t)} \in [0, 1)$$
   *(Tính chất: $\text{CV}=0 \Rightarrow U_{\text{time}}=0$; $\text{CV}=1 \Rightarrow U_{\text{time}}=0.5$; $\text{CV}=3.84 \Rightarrow U_{\text{time}}\approx 0.79$; không cần hằng số chuẩn hóa tùy tiện).*
2. **Bất định Cấu trúc Đồ thị & Nhánh động ($U_{\text{struct}}$ — bảo chứng 0% Oracle Leakage & đúng miền Entropy):**
   - **Chế độ `Partial / Dynamic` (biết phân phối nhánh/retry):** Tách riêng entropy chuẩn hóa của nhánh chọn loại trừ **OR** ($\sum_u P_{\text{OR}}(v \to u) = 1$) và entropy nhị phân Bernoulli của vòng lặp retry $H_2(p_{\text{retry}}) = -p\log_2 p - (1-p)\log_2(1-p) \in [0, 1]$, rồi lấy $\max$:
     $$U_{\text{struct}}^{\text{Partial}}(r, t) = \max\!\left(\frac{H_{\text{OR}}(v)}{\log_2\!\big(\max\{2,\, m_{\text{OR}}(v)\}\big)},\; H_2\!\big(p_{\text{retry}}(v)\big)\right) \in [0, 1]$$
     *(Nút **Fork (AND)** song song tất định không có retry có $U_{\text{struct}} = 0$).*
   - **Chế độ `Frontier-only` (không biết tổng số nút $N$ chưa lộ):** Thay vì dùng tỷ lệ đã lộ (vốn vi phạm *Zero Oracle Leakage*), ước lượng hoàn toàn trực tuyến bằng **xác suất sống sót thực nghiệm (*empirical survival probability*)** từ lịch sử các workflow đã hoàn tất, kèm **khóa biên mẫu nhỏ** tránh lỗi chia `0/0`:
     $$U_{\text{struct}}^{\text{Frontier}}(w, t) = \begin{cases} \hat{\mathbb{P}}(N > k \mid N \ge k) & \text{nếu } \text{count}(N \ge k) \ge 5 \\[4pt] 1.0 & \text{nếu } \text{count}(N \ge k) < 5 \text{ (cold-start / vùng đuôi mới)} \end{cases}$$
     trong đó $k$ là số nút đã quan sát/hoàn thành của workflow $w$.
3. **Cách hai thành phần tương tác trong công thức tổng hợp & trong Scheduler:**
   $$U(r, t) = \max\big(U_{\text{time}}(r, t),\; U_{\text{struct}}(r, t)\big) \in [0, 1]$$
   - **Lý do dùng toán tử $\max$ (tương tác kiểu nút thắt — *bottleneck interaction*):** Các biến nhìn xa (`C`, `D`, `R`) chỉ đáng tin khi **đồng thời** cả cấu trúc nhánh phía sau lẫn độ trễ trên cạnh đều ổn định. Toán tử $\max$ đảm bảo bất kỳ nguồn bất định nào vượt trội đều lập tức kích hoạt phản ứng thích nghi mà không bị pha loãng như trung bình cộng.
   - **Tương tác trong Scheduler (Họ 2 — Mục 4.2):** $U(r,t)$ đi vào cổng chiết khấu tránh rủi ro $w_k(U, \rho_t) = w_{k,0}(\rho_t)\exp(-\lambda_k U(r,t))$ cho $k \in \{C, D, R\}$ (không tái chuẩn hóa tổng trọng số — xem cơ sở khoa học & giới hạn tại [Limitation.md — L1](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Limitation.md)).

### 3.3. Quy tắc Chuẩn hóa Thứ nguyên trong Hàng đợi (*Intra-Queue Scale Normalization*)
Tại mỗi thời điểm lập lịch $t$ với tập ứng viên sẵn sàng $\mathcal{R}_t$ (nếu $|\mathcal{R}_t| \le 1$ thì không cần xếp hạng), từng đại lượng thô $X \in \{C, D, P, R\}$ được chuẩn hóa không thứ nguyên về $[0, 1]$ trên $\mathcal{R}_t$:
- **Chuẩn hóa tương đối có chặn (ưu tiên chống ngoại lai *outlier*):** Dùng *min-max* có cắt ngưỡng (*clipped min-max*, theo tinh thần **SAGA Eq. 2–3**) hoặc *percentile rank* trong $\mathcal{R}_t$:
  $$\widetilde{X}(r, t) = \frac{X(r, t) - \min_{r' \in \mathcal{R}_t} X(r', t)}{\max_{r' \in \mathcal{R}_t} X(r', t) - \min_{r' \in \mathcal{R}_t} X(r', t) + \epsilon}$$
  *(trong đó $\epsilon = 10^{-9}$ tránh chia cho $0$; nếu mọi request có giá trị $X$ bằng nhau thì đặt $\widetilde{X}(r,t) = 0.5$).*
- **Định hướng tính ngắn gọn cho `R` & Đảo chiều `P` theo hệ số nhớ $\eta$:**
  - Với `R`: định nghĩa phiên bản đồng chiều ưu tiên kiểu SRPT là $\widetilde{R}_{\text{short}}(r, t) = 1 - \widetilde{R}(r, t) \in [0, 1]$ (giá trị càng gần $1$ nghĩa là workflow còn càng **ít** việc).
  - Với `P` (*Progress* theo chế độ *memoryful* vs. *memoryless*): ước lượng hệ số nhớ thực nghiệm $\hat{\eta}_{\text{emp}}$ tách theo từng nhóm/họ workflow và áp dụng quy tắc đổi chiều có **vùng chết (*dead-zone*)** tránh rung nhiễu quanh $0$:
    $$\widetilde{P}_{\eta}(r, t) = \begin{cases} 1 - \widetilde{P}(r, t) & \text{nếu đủ } \ge 30 \text{ workflow hoàn tất thuộc nhóm đó và } \hat{\eta}_{\text{emp}} < -0.05 \\[4pt] \widetilde{P}(r, t) & \text{trong các trường hợp còn lại} \end{cases}$$

---

## 4. Kiến trúc Bộ lập lịch Đề xuất & Giao thức Ablation Công bằng (Họ 2 + RART)

### 4.1. Đối chiếu 4 Họ Kiến trúc Scheduler & Tiền lệ Học thuật

| Họ kiến trúc Scheduler | Tiền lệ học thuật xác thực | Đánh giá & Vai trò trong Đồ án |
| :--- | :--- | :--- |
| **Họ 1: Tuyến tính cộng cứng trọng số** (`Static Linear Sum`) | Ví dụ minh họa ban đầu trong `Plan110.md (§4.3)`. | **Không dùng làm thuật toán chính** vì dính đủ 3 cạm bẫy ở Mục 2 (đặc biệt lỗi đóng băng trọng số). |
| **Họ 2 (ĐÃ CHỐT LÀM TRỤC CHÍNH): Khung Nhân–Cộng Có cấu trúc + RART** (`Structured Parametric Policy + Remove And Re-tune`) | • **ROAR** (Hooker et al., *NeurIPS 2019*, [arXiv:1806.10758](https://arxiv.org/abs/1806.10758)) — bắt buộc tối ưu lại tham số cho mỗi tập con.<br>• **SOAP / M-Gittins** (Scully, Grosof, & Harchol-Balter, *SIGMETRICS 2020 / Perf. Eval. 2021*, [arXiv:2003.13232](https://arxiv.org/abs/2003.13232); Scully & Harchol-Balter, *WiOpt 2021*, [arXiv:2111.10703](https://arxiv.org/abs/2111.10703)) — mượn khung hàm xếp hạng chỉ số vô hướng $O(1)$ theo tiến độ/tuổi chờ *(lưu ý: khác giả định ngắt quãng miễn phí `0` tốn bộ nhớ và chỉ tối ưu Mean của Gittins `M/G/1` cổ điển)*.<br>• **TOPAS (Eq. 12)** — hệ số già hóa logarit nhân. | **Kiến trúc chính của Đồ án:** Minh bạch 100%, diễn giải được từng trọng số, chi phí tính toán $O(1)$ mỗi request (phù hợp triển khai External Router ở Phase E), tách bạch giá trị thông tin khỏi lỗi chỉnh trọng số tay. |
| **Họ 3: Bộ lập lịch Học Phi tuyến** (`Learned Black-box Policy`) | **Decima** (Mao et al., *ACM SIGCOMM 2019*, [arXiv:1810.01963](https://arxiv.org/abs/1810.01963)) — GNN + RL cho DAG cluster scheduling. | Không làm scheduler chính (quá nặng & khó diễn giải), nhưng giữ **phiên bản gọn nhẹ (tiny MLP + CMA-ES)** làm **Lớp phản biện 2** ở giai đoạn mở rộng sau khi trục chính hoàn tất. |
| **Họ 4: Hàng đợi Đa mức theo Dịch vụ đã nhận** (`MLFQ / Attained-Service`) | **Autellix** (Luo et al., *2025*, [arXiv:2502.13965](https://arxiv.org/abs/2502.13965)) — bảng tiến trình toàn cục, luật ưu tiên **PLAS / ATLAS** & chống bỏ đói $\text{wait}/\text{service} \ge \beta$. | Đưa trực tiếp làm **Baseline đối chứng mạnh** cho nhánh *non-clairvoyant program-aware* (chỉ nhìn quá khứ, không cần biết DAG tương lai). |

### 4.2. Công thức Chính thức của Giải thuật (Thay thế ví dụ tuyến tính trong `Plan110.md`)

Với mỗi request sẵn sàng $r \in \mathcal{R}_t$ (thuộc nút $v$ của workflow $w$) tại thời điểm $t$, dưới tín hiệu áp lực phần cứng GPU thực tế $\rho_t \in [0, 1]$ và độ bất định $U(r, t) \in [0, 1]$:

$$\text{Score}(r, t) = g_W\big(W(w, t)\big) \times \Phi_+\big(r, t;\; U, \rho_t\big)$$

Trong đó **tín hiệu phản hồi phần cứng HPC ($\rho_t$)** được đọc trực tiếp từ tầng mô phỏng GPU/VRAM của `Vidur` (`MemoryPlanner` & `ReplicaScheduler`, xem chi tiết tại [Simulator_Resolution.md §2.1](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Simulator_Resolution.md#L33-L40)):
$$\rho_t = \max\Big(\text{KV\_Block\_Util}(t),\; \text{Normalized\_Batch\_Pressure}(t)\Big) \in [0, 1]$$
*(với $\text{KV\_Block\_Util}(t) = \text{num\_allocated\_blocks}(t)/\text{num\_total\_blocks}$ đo mức đầy VRAM KV-cache thật trên GPU và $\text{Normalized\_Batch\_Pressure}(t)$ đo áp lực tính toán hàng đợi so với ngân sách chunked prefill; nhờ đó giải thuật **không coi GPU là hộp đen**, mà chủ động điều chỉnh ưu tiên khi VRAM cận ngưỡng preemption).*

Trong đó hai thành phần được định nghĩa tường minh như sau:

1. **Hệ số nhân chống bỏ đói (*Multiplicative Workflow-Level Log-Aging*, kế thừa TOPAS Eq. 12):**
   $$g_W\big(W(w, t)\big) = 1 + \theta_W \cdot \log\big(1 + W(w, t)\big), \qquad \theta_W \ge 0$$
   - Khi feature `W` bị tắt trong Ablation: đặt $\theta_W = 0 \Rightarrow g_W \equiv 1$ (phần tử đơn vị trung tính của phép nhân).
   - Vì $W(w,t) \ge 0$ và $\theta_W \ge 0$, ta luôn có $g_W \ge 1$.

2. **Hàm lõi thực thi có Cổng Chiết khấu Bất định (*Risk-Averse Uncertainty-Gated Core*):**
   $$\Phi\big(r, t;\; U, \rho_t\big) = w_C(U, \rho_t)\,\widetilde{C}(r, t) + w_D(U, \rho_t)\,\widetilde{D}(r, t) + w_P(\rho_t)\,\widetilde{P}_{\eta}(r, t) + w_R(U, \rho_t)\,\widetilde{R}_{\text{short}}(r, t)$$
   với **cơ chế điều biến thích nghi theo tải $\rho_t$ bằng nội suy lồi** (bảo chứng không âm tuyệt đối trên $\rho_t \in [0,1]$) và **cổng chiết khấu tránh rủi ro theo `U`** áp dụng lên các biến nhìn xa $k \in \{C, D, R\}$:
   $$w_{k,0}(\rho_t) = (1 - \rho_t)\, w_k^{\text{low}} + \rho_t\, w_k^{\text{high}}, \qquad w_k^{\text{low}}, w_k^{\text{high}} \ge 0$$
   $$w_k(U, \rho_t) = w_{k,0}(\rho_t) \cdot \exp\big(-\lambda_k \, U(r, t)\big), \qquad \lambda_k \ge 0$$
   *(riêng biến chắc chắn tại chỗ `P` dùng $w_P(\rho_t) = (1 - \rho_t)\,w_P^{\text{low}} + \rho_t\,w_P^{\text{high}}$ không bị suy giảm bởi $U$).*
   - **Giải thích ý nghĩa cơ chế thích nghi (quyết định `R3` — Phương án 2 & `R2`):**
     - Khi $U(r,t) \to 0$ (đồ thị tĩnh rõ ràng, $T_{\text{tool}}$ ổn định): $\exp(-\lambda_k U) \to 1$, scheduler tin trọn vẹn vào đường găng `C`, sức mở khóa `D` và việc còn lại `R`.
     - Khi $U(r,t)$ tăng cao (DAG động chưa lộ nhánh sau, hoặc $T_{\text{tool}}$ đuôi nặng có `CV` lớn): cổng $\exp(-\lambda_k U)$ thực hiện **Chiết khấu Tránh Rủi ro (*Risk-Averse Discounting*)** — chủ động hạ điểm ưu tiên kỳ vọng của các ước lượng tương lai bất định so với các ứng viên có dự đoán chắc chắn hơn, đồng thời tăng tỷ trọng tương đối của mỏ neo quan sát chắc chắn `P` (trong $S_{\min}^{\text{Partial}}$) và hệ số chống bỏ đói $g_W$ (bảo đảm workflow bất định không bao giờ bị bỏ đói; giới hạn không tái chuẩn hóa tổng trọng số được ghi nhận minh bạch tại [Limitation.md — L1](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Limitation.md)).
     - **Cơ sở vật lý hệ thống giải thích vì sao *Chiết khấu Tránh Rủi ro* làm giảm `Mean + P95 WCT` (khác biệt với Gittins `M/G/1` cổ điển):** (1) *Chống "việc dài chưa lộ giả dạng việc ngắn" (`false-short masquerading`)*: dưới *Online Reveal*, workflow mới lộ 1–2 nút đầu có phần việc quan sát được rất nhỏ ($\widetilde{R}_{\text{short}} \approx 1.0$) nhưng xác suất đẻ thêm nhiều bước ẩn hoặc *retry* rất cao ($U_{\text{struct}} \to 1$); chiết khấu $\exp(-\lambda_R U)$ ngăn các luồng dài mới vào giả dạng việc ngắn chen ngang chặn đường các luồng thực sự sắp về đích; (2) *Bảo vệ VRAM `KV-cache` trước $T_{\text{tool}}$ đuôi nặng*: khác Gittins `M/G/1` (giả định *zero-cost preemption* tốn `0` bộ nhớ để "chạy thử mồi ngắn" và chỉ tối ưu Mean), trên GPU phục vụ LLM việc đẩy sớm các luồng vướng $T_{\text{tool}}$ đuôi nặng ($U_{\text{time}}$ cao, top 10% chiếm tới 94.1% trễ theo Continuum Fig. 5) sẽ giam giữ khối VRAM hoặc gây *preemption* dây chuyền làm nổ đuôi **P95/P99**; (3) *An toàn đại số & lùi mượt về tuổi chờ*: không chia chuẩn hóa tổng trọng số giúp tránh lỗi tự triệt tiêu $\exp(-\lambda_k U)$ (hoặc chia `0/0`) khi xét tập con không chứa `P`, đồng thời cho phép $\Phi \to 0$ nhường quyền điều phối mượt về hệ số già hóa $g_W$ (*Workflow-FCFS*) ở giai đoạn *cold-start* ($U = 1$).
     - **Hai công tắc tham số để kiểm chứng tách thành phần thích nghi (ở Bước 4):** (i) Tắt cổng bất định `U` bằng cách khóa $\lambda_k = 0 \Rightarrow \exp(0) = 1$; (ii) Tắt thích nghi theo tải phần cứng $\rho_t$ bằng cách khóa hai đầu mút bằng nhau $w_k^{\text{low}} = w_k^{\text{high}}$ (và $w_P^{\text{low}} = w_P^{\text{high}}$). Khi tắt đồng thời cả hai công tắc, công thức thu về đúng chế độ trọng số tĩnh (*Static-Weight*).

3. **Kiểm định Toán học & Khóa Side-Effect dấu âm (*Positivity Guard* — theo `CONTRACT.md`):**
   > [!IMPORTANT]
   > **Cảnh báo toán học đã được xử lý triệt để:** Nếu hàm lõi $\Phi(r,t)$ nhận giá trị **âm** ($\Phi < 0$), thì khi nhân với hệ số già hóa $g_W \ge 1$, một request chờ càng lâu ($g_W$ càng lớn) sẽ có $\text{Score} = g_W \cdot \Phi$ càng **âm hơn** (tức là bị đẩy tụt xuống cuối hàng đợi — **đảo ngược hoàn toàn mục đích chống bỏ đói**!).
   >
   > **Giải pháp khóa toán học tuyệt đối:**
   > - **Dạng mặc định (trọng số không âm $w_{k,0} \ge 0$ trên các biến đã định hướng $[0,1]$):** Cộng thêm một hằng số nền dương nhỏ $\epsilon_0 > 0$ (ví dụ $\epsilon_0 = 0.05$):
   >   $$\Phi_+(r, t) = \epsilon_0 + \Phi(r, t) > 0 \quad \forall r \in \mathcal{R}_t$$
   >   Khi đó $\frac{\partial\,\text{Score}(r,t)}{\partial W(w,t)} > 0$ luôn đúng cho mọi request.
   > - **Dạng mở rộng (nếu cho phép RART dò cả trọng số âm $w_{k,0} \in \mathbb{R}$, ví dụ để kiểm tra hướng LAS của `P` hoặc hướng AFS của `R`):** Luôn thực hiện phép dịch dương theo hàng đợi hiện tại trước khi nhân $g_W$:
   >   $$\Phi_+(r, t) = \Phi(r, t) - \min_{r' \in \mathcal{R}_t} \Phi(r', t) + \epsilon_0 > 0$$
   >   Phép dịch dương này giữ nguyên 100% thứ tự tương đối của $\Phi$ trong $\mathcal{R}_t$, đồng thời **bảo chứng toán học** hệ số già hóa $g_W$ không bao giờ làm đảo ngược chiều chống bỏ đói!

### 4.3. Giao thức Ablation Công bằng (**RART** — *Remove And Re-tune*) & Hàm Mục tiêu Chuẩn

1. **Tách tập nghiêm ngặt (*Strict Train/Test Separation*):**
   - **Tập Calibration (*Tuning Workload*):** Dùng duy nhất để thuật toán tối ưu hộp đen (**Bayesian Optimization / Optuna TPE** hoặc **CMA-ES**) tìm bộ tham số tối ưu $\boldsymbol{\theta}^*(S)$ riêng cho **từng tập con Core State** $S \subseteq \{C, D, P, R, W\}$ ở chế độ trọng số tĩnh (Bước 2–3), cũng như khi tối ưu các cấu hình bật cơ chế thích nghi (`+ U`, `+ ρ_t`, `+ U + ρ_t`) trên tập $S_{\min}^{\text{Partial}}$ ở Bước 4.
   - **Tập Test độc lập (*Unseen Test Workload*):** Khác random seed, khác dòng arrival và mẫu DAG; khóa cứng $\boldsymbol{\theta}^*(S)$ rồi mới chạy đánh giá để báo cáo kết quả — loại bỏ hoàn toàn hiện tượng *overfitting*.

2. **Hàm Mục tiêu Chuẩn đã chốt — Mục tiêu (b) dùng đuôi P95:**
   Kế thừa công thức chuẩn hóa đa workload bằng **trung bình hình học (*Geometric Mean*)** của **FATE (Appendix C.2)** để tránh việc workload có thời lượng lớn lấn át workload ngắn:
   $$\mathcal{L}(S) = \text{NormMeanWCT}(S) + \lambda \cdot \text{NormP95WCT}(S)$$
   - Trong đó $\text{NormMeanWCT}(S) = \left(\prod_{m=1}^{M} \frac{\text{MeanWCT}_m(S)}{\text{MeanWCT}_m(\text{FIFO})}\right)^{1/M}$ và $\text{NormP95WCT}(S) = \left(\prod_{m=1}^{M} \frac{\text{P95WCT}_m(S)}{\text{P95WCT}_m(\text{FIFO})}\right)^{1/M}$ tính trên $M$ kịch bản workload chuẩn (mặc định chọn $\lambda = 1.0$ để cân bằng đồng đều giữa tốc độ trung bình và đuôi P95).
   - **Lý do chọn P95 trong hàm tối ưu RART:** P95 ít nhiễu thống kê hơn P99 khi cỡ mẫu mỗi vòng chạy tối ưu vừa phải, giúp Bayesian Optimization hội tụ mượt và nhất quán.
   - **Định nghĩa tường minh Tiêu chuẩn Gần tối thiểu (*Near-Minimal Stopping Rule* — khớp `Plan110.md §4.1 & §12`):** Với $\mathcal{L}(\text{FIFO}) \equiv 1 + \lambda$ ($= 2.0$ khi $\lambda = 1.0$) là mốc tổn thất cơ sở và $\mathcal{L}(\text{Full})$ là tổn thất của tập tham chiếu đầy đủ 5 biến trên *Calibration Set*, tỷ lệ lợi ích thu hồi (*Relative Gain Retention*) của tập con $S \subseteq \{C, D, P, R, W\}$ được định nghĩa là:
     $$\text{GainRetention}(S) = \frac{\mathcal{L}(\text{FIFO}) - \mathcal{L}(S)}{\mathcal{L}(\text{FIFO}) - \mathcal{L}(\text{Full})}$$
     Bước 2 kết hợp **kiểm chứng hai chiều** (`5/5` tập đơn biến + `5/5` tập 4 biến *Leave-One-Out* bắt mọi cặp biến cộng hưởng khi tách rời + *Greedy Forward Selection*) để khóa tập nhỏ nhất đạt ngưỡng điểm gãy thực dụng $\text{GainRetention}(S) \ge 0.95$ (dung sai $< 5\%$) làm $S_{\min}^{\text{Full}}$, đồng thời báo cáo toàn bộ đường cong thu hồi theo kích thước `k = 1..5` (cho phép quan sát trực tiếp độ nhạy tại các mốc `90% / 95% / 98%` mà không tốn thêm lượt mô phỏng).
   - **Quy chuẩn báo cáo đầy đủ trên Tập Test (khớp 100% `Plan110.md §8.7` & nhấn mạnh yếu tố HPC):**
     1. *Hiệu năng End-to-End Workflow:* **Mean WCT**, **P95 WCT**, **P99 WCT**, **Workflow Throughput**, và **SLR / NormWCT**.
     2. *Hiệu năng Hạ tầng HPC (trích trực tiếp từ lõi `Vidur`):* **GPU Utilization / Batch Occupancy**, **KV-Cache Block Utilization & Preemption Count**, và **Request Queueing Delay (Mean & P95)**.
     3. *Công bằng & Chống bỏ đói (*Fairness / Starvation*):* **Jain's Fairness Index** tính trên *Normalized Workflow Slowdown* ($\text{WCT}_w / \text{WCT}_w^{\text{isolated}}$) và **Max Workflow Slowdown**.
     4. *Giao thức đo 3 chiều Overhead (trả lời trọn vẹn **RQ6 & H5**):*
        - *(i) Compute Decision Latency (`µs/req`):* Đo trực tiếp bằng `time.perf_counter_ns()` trên cụm `extract_state() + score_queue()` theo từng kích thước DAG $v \in \{4, 8, 16, 32\}$ và độ dài hàng đợi $|\mathcal{R}_t|$.
        - *(ii) Observability / Profiling Footprint:* Số lượng biến trạng thái cần theo dõi, truyền metadata và dự đoán trước (ví dụ Full-State cần dự đoán $\hat{L}_{\text{out}}, \hat{d}_{\text{tool}}, P_{\text{branch}}$ cho toàn bộ nút tương lai, trong khi $S_{\min}$ thu gọn tối thiểu).
        - *(iii) Noise-Amplification / Fragility Cost:* Chứng minh ở Bước 3–4 rằng dưới môi trường *Partial Information + Nhiễu*, chính sách `Full-State` trọng số tĩnh (ôm đủ 5 biến nhiều nhiễu mà không lọc) có thể cho hiệu năng **kém hơn** tập gọn thích nghi $S_{\min}^{\text{Partial}} + U$ (*ôm trọn full workflow state không phải điểm tối ưu khi có nhiễu & chi phí quan sát* — khẳng định trực tiếp **H5**).

3. **Phân tích mở rộng sau khi trục chính (b) hoàn tất — Mục tiêu (c) (*Pareto Regime Check*):**
   - Chỉ triển khai sau khi đã chốt xong và xác minh ổn định kết quả với mục tiêu **(b)**.
   - Chạy bổ sung hai cực đối lập: *Mean-oriented* ($\lambda = 0$) và *Tail-oriented* ($\lambda = 3.0$) để chứng minh trước Hội đồng xem tập lõi $S_{\min}$ có bền vững giữa hai chế độ mục tiêu hay dịch chuyển trọng số như thế nào (ví dụ `W` tăng vai trò mạnh ở *Tail-oriented*, `R/P` chi phối ở *Mean-oriented*).

---

## 5. Chiến lược Khóa Phản biện 2 Lớp (*Defense-in-Depth Validation*)

Để trả lời thuyết phục mọi câu hỏi phản biện khó nhất từ Hội đồng, phương pháp luận thiết kế sẵn **2 lớp kiểm chứng theo thứ tự ưu tiên**:

### Lớp khóa 1 (Ưu tiên triển khai ngay trong Giai đoạn Ablation) — *Operationalization Sensitivity Check*
Không nhân bản toàn bộ ma trận thực nghiệm; chỉ thực hiện **4–5 lượt chạy RART hoán đổi cục bộ (*targeted swap test*)** trên đúng 2 State có nhiều định nghĩa cạnh tranh nhất từ khảo sát [Cross_Analogy.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Cross_Analogy_Results/Cross_Analogy.md):
1. **Swap Test cho `Criticality (C)`:** Giữ nguyên các State còn lại và giao thức RART, lần lượt thay `C_canonical` (*Weighted Upward Rank* — HEFT) bằng:
   - `C_depth`: *Unweighted topological depth* (Helium).
   - `C_float`: *Total Float* (CPM 1959).
   - *Mục đích chứng minh:* (i) Khẳng định định lượng rằng *Weighted Upward Rank* vượt trội hai biến thể đơn giản hơn; (ii) Chứng minh kết luận về vai trò của `C` trong $S_{\min}$ là minh bạch, không phải do chọn công thức thiên vị.
2. **Swap Test cho `Waiting Time (W)`:** Lần lượt thay `W_wf_log` (*Workflow-level multiplicative log-aging* — TOPAS) bằng:
   - `W_call_wait`: Thời gian chờ riêng lẻ của 1 request trong hàng đợi ($t - t_v^{\text{ready}}$).
   - `W_linear_add`: Phép cộng tuyến tính cổ điển ($+\varepsilon W$).
   - *Mục đích chứng minh:* Khẳng định định lượng rằng cơ chế già hóa logarit nhân ở cấp workflow bảo vệ đuôi P95/P99 tốt hơn mà không phá vỡ trật tự ưu tiên ngắn hạn.

### Lớp khóa 2 (Triển khai sau khi trục chính & Lớp 1 hoàn tất) — *Model-Class Robustness Cross-Check*
- Thay thế công thức tham số Họ 2 bằng một **bộ chấm điểm phi tuyến gọn nhẹ** (ví dụ mạng nơ-ron 2 lớp *tiny MLP* tối ưu trực tiếp bằng **CMA-ES** trên cùng tập đặc trưng đầu vào $S$ và cùng mục tiêu $\mathcal{L}(S)$).
- *Mục đích chứng minh:* Nếu cả **Họ 2 (Structured Parametric + RART)** lẫn **Tiny MLP + RART** đều hội tụ về cùng một tập **Minimal Sufficient State** $S_{\min}$, ta loại trừ hoàn toàn nghi ngại rằng *"một đặc trưng bị loại chỉ vì công thức tay chưa đủ sức biểu diễn phi tuyến"*.

---

## 6. Luồng Thực nghiệm Tổng thể (*End-to-End Experimental Pipeline*)

Sơ đồ dưới đây mô tả trình tự thực nghiệm khép kín từ chuẩn bị dữ liệu tới kiểm chứng cuối cùng:

```mermaid
flowchart TD
    S0["Bước 0: Thiết lập Dataset 3 tầng, Vidur Simulator và Tách tập Calibration vs. Test (Mục 2.2.b-c)"]
    subgraph FullBranch["Nhánh Full DAG (Độc lập — Kết luận trên DAG tĩnh toàn phần)"]
        S1["Bước 1: Chạy 6 Baselines trên Test Set (FIFO, SJF, Req-Priority, Autellix, HEFT Rank, Full-State RART)"]
        S15["Bước 1.5 (Phase A): Workload và Feature Characterization (Tương quan Spearman/Kendall với WCT và đo hệ số nhớ eta)"]
        S2["Bước 2 (Phase B): Feature Ablation bằng RART dưới Full DAG -> Chốt S_min^Full (+ bổ sung k=2,3) & Swap Test Lớp 1"]
        S1 --> S15 --> S2
    end
    subgraph PartialBranch["Nhánh Partial DAG (Độc lập — Không kế thừa cứng S_min^Full)"]
        S3["Bước 3 (Phase C): Stress-test Full Adaptive (Full-5 + U + rho_t) vs. 7 Baselines qua 6 chế độ che mờ & nhiễu"]
        S4["Bước 4 (Phase D1): Fresh Adaptive RART Ablation (bật U & rho_t) -> Chốt S_min^Partial (+ bổ sung k=2,3)"]
        S41["Bước 4.1 (Phase D2): Kiểm chứng 2x2 tách riêng Static / +U / +rho_t / +U+rho_t trên tập --features chọn tường minh"]
        S45["Bước 4.5 (HPC Scalability): Mở rộng Cụm Đa GPU tách biệt 1x, 2x, 4x A100 (Push LOR + Local Priority Queue)"]
        S4b["Phân tích Mở rộng (sau Bước 4.5): Lớp phản biện 2 (Tiny MLP Cross-Check), TP=4 Llama-3-70B và Mục tiêu (c) Pareto"]
        S3 --> S4 --> S41 --> S45 --> S4b
    end
    S5["Bước 5 (Phase E - Giai đoạn Đồ án Tốt nghiệp): External HTTP Queue Router trên vLLM/SGLang (GPU thật)"]

    S0 --> S1
    S0 --> S3
    S45 -.-> S5
```

### Tóm tắt Nhiệm vụ, Đầu ra & Câu hỏi Kiểm chứng theo từng Bước

| Bước | Nhiệm vụ cốt lõi | Đối tượng so sánh chính | Câu hỏi / Giả thuyết (`Plan110.md`) được trả lời |
| :--- | :--- | :--- | :--- |
| **Bước 0** | Chuẩn bị Vidur Simulator (3 điểm móc + Equivalence Test), Dataset 3 tầng & tách riêng *Calibration Set* / *Test Set* (`dataset_manifest.json`). | Thiết lập hạ tầng thực nghiệm. | Tiền đề Giai đoạn 1 (`Dataset_Benchmark_Resolution.md` & `Simulator_Resolution.md`). |
| **Bước 1** | Chạy đầy đủ **6 mốc đối chứng chuẩn** trên *Test Set* (bổ sung Baseline 3 `Req-Priority` = SJF + 1 tham số request-level aging được RART tối ưu công bằng trên *Calibration Set*). | `FIFO`, `SJF`, `Req-Priority (RART-tuned)`, `Autellix (ATLAS/PLAS)`, `HEFT Upward Rank`, `Full-State RART`. | **Claim A (RQ1, H1):** Workflow-level information có vượt trội request-level (kể cả khi đã tối ưu request-level aging) không? |
| **Bước 1.5** | **Phase A — Workload & Feature Characterization:** Phân tích log chạy Baseline để tính tương quan hạng *Spearman/Kendall* giữa từng feature (`C, D, P, R, W, U`) với WCT và đo trước hệ số có nhớ $\eta$ trên từng tập dữ liệu 3 tầng. | Tương quan định lượng từng State trên 3 tầng benchmark. | Trả lời trực tiếp **RQ1** & tạo dẫn nhập định lượng trước khi chạy Feature Ablation ở Bước 2. |
| **Bước 2** | Chạy **RART Ablation hai chiều** dưới *Full DAG* (`5/5` feature đơn lẻ, `5/5` tập 4 biến *Leave-One-Out* từ Full bắt tương tác cặp, và *Forward Selection* chốt tập lõi **$S_{\min}^{\text{Full}}$**); sau đó chạy **Lớp phản biện 1** (*Swap Test* cho `C` và `W`) và đo 3 chiều overhead. | Các tập con $S \subseteq \{C,D,P,R,W\}$ vs. `Full-State` (kèm đường cong `k = 1..5` hiệu năng vs. overhead). | **Claim B & C (RQ2, RQ3, RQ6, H2, H5):** Xác định $S_{\min}^{\text{Full}}$ đạt $\text{GainRetention} \ge 95\%$ (báo cáo kèm đường cong mốc `90%/95%/98%`); kiểm chứng tính dư thừa của `P` vs. `R` ở Full DAG. |
| **Bước 3** | Giảm dần thông tin (`Full → Partial H-hop → Frontier-only`), chạy trên **DAG động** (*LATS, ReAct, nhánh động/retry*), tiêm sai số ước lượng (`10%–30%`, `×0.5/×2.0`), quét `CV` tool (`0.5–3.0`), và **đánh giá lại vai trò của `P` để chốt $S_{\min}^{\text{Partial}}$** (*Regime-Dependent Minimal State*). | `Full-State` vs. $S_{\min}^{\text{Full}}$ vs. $S_{\min}^{\text{Partial}}$ (Static-Weight) vs. các Baselines. | **Claim D (RQ4, H3, H5):** Phơi bày suy giảm của trọng số tĩnh/Full-State; chứng minh `P` tách vai trò và trở thành mỏ neo thiết yếu khi `R` bị nhiễu. |
| **Bước 4** | Kích hoạt và **kiểm chứng tách thành phần (`2 × 2` bật/tắt riêng)** hai cơ chế **Adaptive `U`-Gating (*Risk-Averse Discounting*)** và **Phản hồi áp lực phần cứng $\rho_t$ (nội suy lồi)** trên cùng tập **$S_{\min}^{\text{Partial}}$** (`1× A100 80GB`, `Meta-Llama-3-8B`). | **Proposed Adaptive ($S_{\min}^{\text{Partial}} + U + \rho_t$)** vs. **$S_{\min}^{\text{Partial}} + U$ (chỉ bật `U`)** vs. **$S_{\min}^{\text{Partial}} + \rho_t$ (chỉ bật $\rho_t$)** vs. **$S_{\min}^{\text{Partial}}$ (`Static`)** vs. `Full-State` vs. 6 Baselines. | **Claim E (RQ5, H3, H4):** Cô lập định lượng đóng góp độc lập của Meta-state `U` và tín hiệu phần cứng $\rho_t$; chứng minh `U` là thành phần điều biến thiết yếu dưới *Partial / Dynamic DAG* có `CV` cao. |
| **Bước 4.5** | **Mở rộng Cụm Đa GPU HPC (*Multi-GPU Scalability Sweep*):** Giữ nguyên giải thuật & $S_{\min}^{\text{Partial}}$ (không chạy lại RART), nhân tỷ lệ lưu lượng và chạy tách biệt trên `1×`, `2×`, `4× A100 80GB` theo kiến trúc **Push `LOR` nguyên bản Vidur + Hàng đợi ưu tiên cục bộ tại từng Replica** (tùy chọn `TP=4` với `Llama-3-70B`). | **Proposed Adaptive + Push LOR** vs. `Baselines + Push LOR` trên 3 quy mô cụm `1 / 2 / 4 GPU`. | Đáp ứng trục `GPU count` (`Plan110.md §9`) và củng cố trực diện yêu cầu **hạ tầng tính toán hiệu năng cao (HPC)** của tên đề tài gốc. |
| **Bước 5** | *(Định hướng kế thừa cho **Đồ án Tốt nghiệp — ĐATN**)* Đóng gói thuật toán Bước 4 thành **External HTTP Queue Router** (Client Tracking kiểu KVFlow) chạy trên phần cứng GPU thật (`vLLM / SGLang`). | `Proposed External Router` vs. `vLLM/SGLang mặc định`. | Nối tiếp tự nhiên từ Đồ án Chuyên ngành (thuần Simulator chuẩn xác) sang triển khai thực tế ở Đồ án Tốt nghiệp. |

### Bảng Ánh xạ 1–1 Thuật ngữ Giai đoạn (Chống rối giữa 3 Tài liệu)

| `Plan110.md` (§7 & §13) | `Methodology_Resolution.md` (§6) | `Simulator_Resolution.md` (§4) |
| :--- | :--- | :--- |
| Giai đoạn 1 (Formalize & Simulator) | Bước 0 | Chặng 1 (Cài Vidur + 3 Hook + Equivalence Test) |
| Giai đoạn 2 (Baselines) | Bước 1 (6 Baselines) | Chặng 2 (`1× A100`, `Llama-3-8B`) |
| Phase A / Giai đoạn 3a (Characterization) | Bước 1.5 | Chặng 2 |
| Phase B / Giai đoạn 3b (Feature Ablation) | Bước 2 + Lớp phản biện 1 | Chặng 2 (RART song song 8–12 workers) |
| Phase C–D / Giai đoạn 4–5 (Partial, Adaptive, Stress-test) | Bước 3 (Full Adaptive Stress) → Bước 4 (Partial RART Ablation) → Bước 4.1 (`2×2` U/$\rho_t$) → Bước 4.5 (HPC Multi-GPU) | Chặng 2 → Chặng 3 (`1×/2×/4× A100`, mở rộng) |
| Phase E / Giai đoạn 6 (Real Serving Prototype) | Bước 5 *(Chuyển sang Đồ án Tốt nghiệp)* | Triển khai thực tế `vLLM / SGLang` (ĐATN) |

---

## 7. Bảng Chốt Quyết định Cột mốc (`D1–D10`)

Bảng dưới đây khóa lại toàn bộ **10 quyết định phương pháp luận** làm chuẩn tham chiếu bất biến cho các bước kế tiếp:

| Mã | Hạng mục | Quyết định đã chốt |
| :-: | :--- | :--- |
| **D1** | **Định vị nghiên cứu** | Giữ nguyên RQ1–RQ6 & H1–H5 của `Plan110.md`, nhưng đặt **Giải thuật lập lịch thích nghi cho DAG động dưới thông tin một phần** làm trái tim thuật toán (khớp tên Đồ án gốc) và **Minimal State Ablation** làm nền tảng tối ưu hóa & kiểm chứng. |
| **D2** | **Tính thống nhất kiến trúc** | **1 kiến trúc Scheduler duy nhất** cho cả *Full* và *Partial* (qua phép chiếu thông tin $\mathcal{I}_t$ và *Graceful Degradation*); `Full DAG` làm mốc tham chiếu giàu thông tin (*Upper-Information Reference*). |
| **D3** | **Phân vai 8 Features** | `Dependency/Readiness` = Feasibility Gate; `{C, D, P, R, W}` = 5 Core Priority States (giữ cả `P` và `R`); `U` = Adaptive Meta-state (gating); `KV` = Orthogonal Layer cố định nền. |
| **D4** | **Chuẩn hóa State** | Áp dụng **Canonical Grounded + Information-Projection** kết hợp chuẩn hóa trong hàng đợi $\mathcal{R}_t$ về `[0, 1]`. |
| **D5** | **Cấu trúc Scheduler** | Thay công thức cộng tuyến tính cố định bằng **Họ 2**: Nhân log-aging cấp workflow ($g_W$) $\times$ Lõi dương có cổng điều biến bất định $\exp(-\lambda_k U)$ (kèm khóa toán học $\Phi_+ > 0$ chống đảo chiều aging). |
| **D6** | **Giao thức Ablation** | Áp dụng **RART (Remove And Re-tune)** theo tinh thần **ROAR**: tối ưu lại tham số riêng cho từng tập con trên *Calibration Set*, đánh giá trên *Unseen Test Set*. |
| **D7** | **Hàm mục tiêu chuẩn** | Dùng **Mục tiêu (b) với đuôi P95**: $\mathcal{L}(S) = \text{NormMeanWCT}(S) + \lambda \cdot \text{NormP95WCT}(S)$ (trung bình hình học kiểu FATE; báo cáo Test in đủ Mean, P95, P99). Chỉ làm **Mục tiêu (c) Pareto** sau khi (b) hoàn tất ổn định. |
| **D8** | **Khóa phản biện** | Triển khai **Lớp khóa 1** (*Swap Test* cục bộ cho `C` và `W`) trước trong Bước 2; **Lớp khóa 2** (*Tiny MLP Cross-Check*) triển khai sau Bước 4.5 khi trục chính đã ổn định. |
| **D9** | **Củng cố Yếu tố HPC & Đa GPU** | Gắn trực tiếp áp lực VRAM KV-cache & batch pressure từ `Vidur` vào $\rho_t$ (không coi GPU là hộp đen); chạy trục chính trên `1× A100 80GB` (`Meta-Llama-3-8B`) và chạy tách biệt **Bước 4.5** mở rộng trên `1× / 2× / 4× A100` (Data-Parallel + `LOR`, tùy chọn `TP=4` với `Llama-3-70B`). |
| **D10** | **Chuẩn hóa `U`, Metrics, Baselines, `R1–R6` & Phạm vi ĐACN/ĐATN** | Chốt `U_struct` bằng $\hat{\mathbb{P}}(N>k\mid N\ge k)$ (khóa biên $<5\Rightarrow 1.0$) + tách entropy OR/$H_2(p_{\text{retry}})$; tách $S_{\min}^{\text{Full}}$ vs. $S_{\min}^{\text{Partial}}$; chốt **Risk-Averse Discounting** (ghi vào `Limitation.md — L1`); dùng $\widetilde{P}_\eta$ có *dead-zone* & nội suy lồi $w_{k,0}(\rho_t)$; chốt $\tau_w=a_w$, RART-tune Baseline 3 `Req-Priority`, 4 metrics HPC/Fairness, đo 3 chiều overhead RQ6/H5; khóa ĐACN thuần Simulator `Vidur`, chuyển Phase E sang **ĐATN**. |

---

## 8. Tài liệu Tham khảo chính của Mục 2.2.a

### 8.1. Nguồn Khảo sát Nội bộ (9 Công trình trong `Docs/Agent_Analyze_Paper/`)
1. **CPM (1959):** Kelley & Walker — [agent_analyze_1460299.1460318_Critical-Path_Planning_and_Scheduling.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_1460299.1460318_Critical-Path_Planning_and_Scheduling.md)
2. **HEFT (2002):** Topcuoglu, Hariri, & Wu — [agent_analyze_ResearchGate_HEFT.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_ResearchGate_HEFT.md)
3. **KVFlow (07/2025):** Pan et al. — [agent_analyze_2507.07400v1_kvflow.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2507.07400v1_kvflow.md)
4. **Helium (03/2026):** Wadlom, Shen, & Lu — [agent_analyze_2603.16104v1_helium.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2603.16104v1_helium.md)
5. **FATE (05/2026):** Huang et al. — [agent_analyze_2605.07238v1_fate.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2605.07238v1_fate.md)
6. **HexAGenT (05/2026):** Peng et al. — [agent_analyze_2605.16637v1_hexagent.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2605.16637v1_hexagent.md)
7. **SAGA (06/2026 v2):** Guo, Wu, & Yiu — [agent_analyze_2605.00528v2_saga.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2605.00528v2_saga.md)
8. **TOPAS (08/2026):** Ni et al. — [agent_analyze_2608.25523v1_topas.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2608.25523v1_topas.md)
9. **Continuum (09/2026 v7):** Li et al. — [agent_analyze_2511.02230v7_continuum.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2511.02230v7_continuum.md)

### 8.2. Tiền lệ Phương pháp luận Bổ sung (Đã xác minh trực tiếp trên `arXiv.org`)
10. **ROAR (NeurIPS 2019):** S. Hooker, D. Erhan, P.-J. Kindermans, & B. Kim, *"A Benchmark for Interpretability Methods in Deep Neural Networks"*, https://arxiv.org/abs/1806.10758
11. **Decima (ACM SIGCOMM 2019):** H. Mao, M. Schwarzkopf, S. B. Venkatakrishnan, Z. Meng, & M. Alizadeh, *"Learning Scheduling Algorithms for Data Processing Clusters"*, https://arxiv.org/abs/1810.01963
12. **Autellix (2025):** M. Luo et al., *"Autellix: An Efficient Serving Engine for LLM Agents as General Programs"*, https://arxiv.org/abs/2502.13965
13. **SOAP / M-Gittins (SIGMETRICS 2020 / Performance Evaluation 2021):** Z. Scully, I. Grosof, & M. Harchol-Balter, *"Optimal Multiserver Scheduling with Unknown Job Sizes in Heavy Traffic"*, https://arxiv.org/abs/2003.13232
14. **Gittins Policy in M/G/1 (WiOpt 2021):** Z. Scully & M. Harchol-Balter, *"The Gittins Policy in the M/G/1 Queue"*, https://arxiv.org/abs/2111.10703

---

## 9. Kết luận
Tài liệu này thiết lập cột mốc phương pháp luận hoàn chỉnh cho Mục 2.2.a: vừa thống nhất lại trình tự kỹ thuật theo đúng tên đề tài gốc, vừa chuẩn hóa chặt chẽ không gian 8 Features (kèm khóa toán học chống đảo chiều aging), vừa chốt kiến trúc 1 Scheduler duy nhất (Họ 2 + RART với mục tiêu chuẩn P95) và lộ trình thực nghiệm 6 bước có 2 lớp khóa phản biện. Đây là đầu vào trực tiếp để chuyển sang **Mục 2.2.b (`Dataset_Benchmark_Resolution.md`)**.
