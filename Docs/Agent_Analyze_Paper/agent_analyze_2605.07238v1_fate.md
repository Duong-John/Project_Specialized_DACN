# Phân tích & Xác minh Paper: FATE (`arXiv:2605.07238v1`)

- **Tên bài báo:** *FATE: Future-State-Aware Scheduling for Heterogeneous LLM Workflows*
- **Tác giả:** Zirui Huang, Yi-Xiang Hu, Feng Wu, Xiang-Yang Li (University of Science and Technology of China — USTC)
- **Nguồn gốc Local:** [2605.07238v1_fate.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2605.07238v1_fate.pdf) (24 trang, `arXiv:2605.07238v1 [cs.DC] 8 May 2026`)
- **Ghi chú đối chiếu của người dùng:** [user_analyze_fate.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_fate.md)
- **Tài liệu lõi của Đồ án:** [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md)

---

## 1. Tổng quan cơ chế ra quyết định của FATE

FATE giải quyết bài toán lập lịch **phân bổ đa mô hình không đồng nhất (*heterogeneous multi-LLM stage placement*)** trên cụm nhiều GPU (ví dụ 8× RTX 4090, mỗi stage trong DAG có thể gọi mô hình khác nhau như Llama, Qwen, DeepSeek).

Luận điểm cốt lõi của FATE (§1–3): một quyết định đặt stage $v$ lên GPU $d$ không chỉ ảnh hưởng tới chi phí tức thời, mà còn **định hình trạng thái thực thi tương lai** mà các stage downstream kế thừa:
$$s_t = (\rho_t, \kappa_t, \ell_t, \tau_t)$$
trong đó: $\rho_t$ là mô hình đang nằm sẵn trên từng GPU (*model residency*), $\kappa_t$ là metadata tiền tố tái sử dụng (*prefix state*), $\ell_t$ là GPU đang giữ đầu ra của các nút cha (*parent-output locations*), và $\tau_t$ là thời điểm sẵn sàng tiếp theo của từng GPU (*device availability times*).

FATE vận hành theo 3 thành phần (Section 3, Algorithm 1–2, Appendix A):
1. **Horizon-Aware Frontier CP-SAT Planner (§3.3, Appendix A.2):** Thay vì giải một bài toán tối ưu khổng lồ cho toàn bộ DAG, FATE chỉ giải bài toán quy hoạch ràng buộc **CP-SAT** (Google OR-Tools `[12]`) trên **biên sẵn sàng hiện tại (*ready frontier* $\mathcal{R}_j$)** với biến nhị phân $y_{v,k,d} \in \{0,1\}$ (đặt shard thứ $k$ của stage $v$ lên GPU $d$), nhưng nhúng ước lượng tác động của tối đa $H-1$ tầng downstream vào điểm ứng viên $\Psi(v, k, d \mid s_t, H)$:
   $$\max_y \sum_{v \in \mathcal{R}_j} \sum_{k=0}^{R(v)-1} \sum_{d \in A(v)} y_{v,k,d}\,\Psi(v, k, d \mid s_t, H)$$
   Chi phí giải CP-SAT rất nhỏ: trung bình **5.9 ms**, P95 **14.2 ms**, tối đa **75.4 ms** trên 2,175 lần gọi (Table 12, Appendix D.6).
2. **State-Aware Scoring (§3.4, Appendix A.3, tr. 5 & 14):** Chấm điểm ghép cặp $(v, d)$ dựa trên 6 số hạng chi phí/lợi ích:
   $$S(v, d \mid s_t) = -\lambda_q C_{\text{wait}} - \lambda_s C_{\text{switch}} - \lambda_{\text{tr}} C_{\text{transfer}} + \lambda_c B_{\text{colo}} + \lambda_p B_{\text{prefix}} + \lambda_r B_{\text{parallel}}$$
   - $C_{\text{wait}} = \max\{0, \tau_d^{\text{free}} - t\}$: thời gian phải chờ GPU $d$ rảnh.
   - $C_{\text{switch}}$: phạt chi phí nạp/đổi mô hình nếu $m(v)$ chưa nằm sẵn trên GPU $d$.
   - $C_{\text{transfer}} = \sum_{u \in \text{Pa}(v)} \mathbf{1}[\ell_t(u) \neq d] \cdot \beta_{\ell_t(u), d} \cdot \sigma(u, v)$: chi phí truyền dữ liệu trung gian từ nút cha khác GPU.
   - $B_{\text{colo}} = \frac{1}{|\text{Pa}(v)|}\sum_{u \in \text{Pa}(v)} \mathbf{1}[\ell_t(u) = d]$: thưởng khi đặt con cùng GPU với cha.
   - $B_{\text{prefix}} = \kappa_{\text{prefix}} \cdot \text{Overlap}(\text{grp}(v), d, s_t)$: thưởng tái dùng nhóm tiền tố chung.
   - $B_{\text{parallel}} = \Delta_{\text{parallel}}(v, d, s_t)$: lợi ích chia lô (*bounded multi-device shard execution*, $R(v) \le 2$).
3. **State-Conditional Cost Estimator (§3.5, Appendix A.4):** Dùng chung một lớp ước lượng chi phí có hiệu chỉnh trạng thái $\hat{c}(v, d, s_t) = c_{\text{base}}(v,d) + \Delta_{\text{switch}} + \Delta_{\text{transfer}} - \Delta_{\text{prefix}} - \Delta_{\text{locality}} - \Delta_{\text{parallel}}$ cho cả planner lẫn executor.

---

## 2. Đối chiếu 8 Features của Thesis trong FATE

| # | Feature trong Thesis | Mức độ xuất hiện trong FATE | Cách mô hình hóa / Công thức trong FATE | Vai trò trong quyết định của FATE | Đánh giá cơ sở (Grounding) cho Thesis |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | **Dependency / readiness** | **RẤT MẠNH** | **§2 (tr. 3) & Appendix A.1:** Tập đã xong $\mathcal{C}_t$, tập sẵn sàng $\mathcal{R}(s_t) = \{v \in V \setminus \mathcal{C}_t : \text{Pa}(v) \subseteq \mathcal{C}_t\}$, và lập lịch cuốn chiếu theo từng *ready frontier* $\mathcal{R}_j$ (Alg. 1–2). | Quyết định những stage nào được đưa vào vòng giải CP-SAT và khi nào được phép phát lệnh chạy. | **Cơ sở MẠNH.** Khớp trực tiếp với mô hình *frontier-based scheduling*. |
| 2 | **Criticality** (Đường găng) | **Gián tiếp (qua baseline kinh điển HEFT)** | Bản thân FATE không dùng đường găng riêng, nhưng trích dẫn **HEFT** (Topcuoglu, Hariri, & Wu, IEEE TPDS 2002 `[10]`) với *upward-rank DAG priority* (Table 7, tr. 17): $\text{rank}_u(v) = \overline{w_v} + \max_{u \in \text{succ}(v)}(\overline{c_{v,u}} + \text{rank}_u(u))$. | HEFT là baseline DAG cổ điển mạnh nhất trên họ rộng như BLAST (0.707 vs FATE 0.712, Table 8). | **Cơ sở RẤT UY TÍN** nối `Criticality` sang lý thuyết **Hệ phân tán dị chủng (HEFT, 2002)** — chính là phiên bản tổng quát hóa có chi phí truyền thông cạnh của `b-level` trong CPM (1959)! |
| 3 | **Downstream impact** | **CÓ (dạng tầm nhìn $H$ tầng downstream)** | **§3.3 & Appendix A.2:** Gộp ước lượng tác động lên tối đa $H-1$ tầng DAG tiếp theo vào điểm $\Psi(v,k,d \mid s_t, H)$ thay vì mở rộng biến CP-SAT cho cả DAG. **Appendix D.4 (Table 10):** So sánh $H = 0, 1, 2, 3, 4$. | Tạo ra mức đóng góp lớn nhất trong Ablation Study (Table 3: bỏ *future planning* làm makespan tăng **+10.82%**). Đặc biệt, **chỉ cần $H = 1, 2$ đã thu trọn lợi ích!** | **Cơ sở CỰC MẠNH cho H2 (*Information Sufficiency*):** Chứng minh thực nghiệm rằng nhìn trước rất ngắn (1–2 tầng) đã đủ đạt hiệu năng của tầm nhìn sâu ($H=4$). |
| 4 | **Workflow progress** | **Không tường minh** | Đánh giá theo mô hình *batch-query per template* (theo Halo `[13]`), chỉ đánh dấu tập $\mathcal{C}_t$ chứ không tính tỷ lệ tiến độ từng workflow online. | Không tham gia hàm điểm ưu tiên giữa nhiều workflow. | **Không có cơ sở trực tiếp** từ FATE. |
| 5 | **Remaining work** | **CÓ (chi phí hiệu chỉnh theo trạng thái của từng stage)** | **Appendix A.4 & C.1:** $\hat{c}(v, d, s_t)$ tính từ proxy profile $c_{\text{base}}(v, d)$ cộng/trừ các hiệu chỉnh đổi model, truyền dữ liệu, cache, song song. | Cung cấp chi phí đầu vào cho cả $\Psi$ và $S(v,d \mid s_t)$. Bền vững khi nhân nhiễu chi phí proxy `×0.5` đến `×2.0` (Table 11). | **Cơ sở TỐT** về việc mô hình hóa chi phí phụ thuộc trạng thái (*state-conditional cost*), nhưng ở mức *stage placement* chứ không phải tổng việc còn lại của cả workflow. |
| 6 | **Waiting time** (chống starvation) | **KHÔNG PHẢI ANTI-STARVATION (Cần phân biệt rõ!)** | **Appendix A.3 (tr. 14):** $C_{\text{wait}}(v, d, s_t) = \max\{0, \tau_d^{\text{free}} - t\}$ đo **thời gian phải chờ GPU $d$ rảnh**. | Mang dấu **âm** ($-\lambda_q C_{\text{wait}}$) để **tránh xếp vào GPU đang bận**, hoàn toàn **không phải** cơ chế cộng ưu tiên chống bỏ đói (*starvation*) cho request chờ lâu! | **Không có cơ sở chống starvation.** Cần cảnh giác để không trích nhầm $C_{\text{wait}}$ của FATE làm *Waiting time* chống bỏ đói. |
| 7 | **Uncertainty** | **Không có** | Dùng DAG mẫu biết trước theo lô, chi phí proxy cố định, không có rẽ nhánh động lúc chạy hay độ trễ tool ngẫu nhiên (§6, Appendix C.1). | Chỉ có kiểm thử nhạy cảm tĩnh với nhiễu proxy `×0.5 / ×2.0` (Table 11, Appendix D.5). | **Cơ sở cho Research Gap:** Bỏ trống bài toán bất định trực tuyến & rẽ nhánh động. |
| 8 | **Cache / KV state** | **CÓ (chỉ đóng góp nhỏ +1.41%)** | **Appendix A.3:** $B_{\text{prefix}} = \kappa_{\text{prefix}} \cdot \text{Overlap}(\text{grp}(v), d, s_t)$ (chỉ là proxy nhóm tiền tố, không phải bộ đếm phần cứng). | **Table 3 (Ablation, tr. 8):** Bỏ `prefix terms` chỉ làm makespan tăng **+1.41%** (nhỏ nhất trong 5 thành phần); **Table 2** xác nhận tăng repeat ratio từ `0` đến `1.0` hầu như không đổi khoảng cách giữa các phương pháp. | **Cơ sở RẤT MẠNH** để bảo vệ Mục 12 của `Plan110.md`: lợi ích lập lịch workflow không đến từ riêng prefix/KV reuse! |

---

## 3. Xác minh & Phản biện ghi chú của người dùng (`user_analyze_fate.md`)

Đối chiếu toàn bộ nhận định trong [user_analyze_fate.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_fate.md) với bản PDF gốc:

1. **Về Horizon Sensitivity (Appendix D.4, Table 10, tr. 22):**
   - **Xác minh số liệu:** **CHÍNH XÁC 100%!** Trên 30 DAG cỡ ~24 stages: `H=0` (không future-state planning) = `0.760` (+6.3% so với `H=4`), `H=1` = `0.706` (tốt hơn cả `H=4`), `H=2` = `0.710`, `H=3` = `0.726`, `H=4` (mặc định) = `0.715`.
   - **Lưu ý tinh tế khi trích dẫn trước Hội đồng:** Trong bài FATE có sự hơi lệch ký hiệu giữa §3.3 (nói $H=1$ là chỉ chấm frontier hiện tại) với Table 10 (đặt $H=0$ là tắt future-state planning còn $H=1,2,3$ là giảm tầm nhìn lookahead), và tập này giới hạn ở cỡ ~24 stages (tối đa 64 stages cho toàn benchmark). Khi trích dẫn, ta nên nói rõ: *"trên các DAG ~24 stages, tầm nhìn ngắn $H=1\text{–}2$ đã thu trọn lợi ích của tầm nhìn sâu $H=4$."*
2. **Về phân hóa theo Topology DAG (Appendix D.1, Table 8, tr. 20–21):**
   - **Xác minh:** **CHÍNH XÁC 100%!** FATE thắng lớn trên họ sâu đa mô hình (*Montage* 0.535 vs HEFT 0.600; *SoyKB* 0.550 vs HEFT 0.739) và họ liên tục (*Srasearch* 0.531 vs Helix 0.643), nhưng **thua nhẹ trên họ rộng đối xứng (*branch-and-merge*)** là **BLAST** (`0.712` vs HEFT `0.707`) và **BWA** (`0.810` vs KVFlow `0.768`). Đây là bằng chứng thực nghiệm cực thuyết phục cho **Adaptive Scheduling theo cấu trúc topology**!
3. **Về HEFT (2002), Ablation `+1.41%` prefix, Quy trình WfCommons + Manifest (Appendix C.1 & C.4) và Metric `NormMS` / `NormP95` (Appendix C.2):**
   - **Xác minh:** **CHÍNH XÁC 100%!** Đặc biệt, việc bạn liên kết HEFT (2002) với CPM (Kelley & Walker, 1959) tạo thành một chuỗi trích dẫn kinh điển cực kỳ chặt chẽ cho feature `Criticality (C)`.
4. **2 điểm PHẢN BIỆN XÂY DỰNG đối với phần ghi chú của bạn:**
   - **Thứ nhất (về việc dùng WfCommons làm Dataset cho Đồ án ta):** Quy trình lấy JSON từ **WfCommons/WfInstances** + *deterministic lifting* + *manifest cố định* (Appendix C.1 & C.4) là **chuẩn mực khoa học cực tốt** để đảm bảo tính đa dạng topology và khả năng tái lập 100%. Tuy nhiên, đúng như hạn chế của FATE mà bạn đã chỉ ra, WfCommons vốn là đồ thị **khoa học tính toán (HPC)** chứ không phải AI Agent thật. Vì vậy, khi thiết kế Bước 3 (Dataset cho Đồ án), ta nên **dùng kết hợp hai nguồn**: *(a)* **WfCommons** để kiểm thử stress-test trên nhiều họ topology phức tạp (sâu vs. rộng, đối xứng, branch-and-merge), và *(b)* **Agentic traces thật** (ShareGPT, BFCL-v3, LATS, SWE-bench / MetaGPT) để bảo chứng tính thực tế trên AI Agent!
   - **Thứ hai (về đánh giá "chưa đáng tin" đối với *Policy Adaptations* ở Appendix B):** Bạn nhận xét việc FATE cài đặt phỏng theo KVFlow, Helix, HEFT trong cùng khung thực thi là *"chưa đáng tin"*. Cần nhìn nhận công bằng hơn ở góc độ phương pháp luận hệ thống: việc cài đặt các **policy adaptations** trong cùng một runtime/simulator chung (như FATE giải thích rõ ở Appendix B.5 & Table 7) là **cách làm chuẩn mực để cô lập chính sách lập lịch (*policy-level fairness*)**, tránh nhiễu do khác biệt kỹ thuật cài đặt giữa các framework khác nhau (và chính [Plan110.md Mục 8.6](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L168-L170) của ta cũng áp dụng nguyên tắc y hệt!). Điểm cần lưu ý duy nhất là **không được phóng đại thành tuyên bố thắng toàn bộ hệ thống sản xuất gốc**, mà tuyên bố trung thực đó là so sánh ở cấp độ *scheduling policy* — điểm này FATE đã công bố minh bạch ở Section 6.

---

## 4. Ta có thể tham khảo đưa vào bài toán của mình như thế nào?

1. **Bổ sung cột mốc lý thuyết kinh điển thứ 2 cho `Criticality (C)`:** Trích dẫn chuỗi **CPM (Kelley & Walker, 1959) → HEFT `upward-rank` (Topcuoglu et al., IEEE TPDS 2002) → TOPAS (2026)** để bảo vệ cơ sở toán học không thể phản bác cho feature `C`.
2. **Dùng 3 kết quả thực nghiệm của FATE làm luận cứ bảo vệ giả thuyết Đồ án:**
   - **Table 10 (Horizon $H=1,2 \approx H=4$):** Ủng hộ trực tiếp giả thuyết **H2 (*Near-Minimal Sufficient State*)** — không cần nhìn quá sâu vào toàn bộ DAG vẫn đạt phần lớn hiệu quả.
   - **Table 8 (FATE mạnh trên DAG sâu, yếu trên DAG rộng BLAST/BWA):** Ủng hộ trực tiếp giả thuyết **H4 (*Adaptive Scheduling*)** — không có một bộ trọng số tĩnh nào tối ưu cho mọi topology DAG.
   - **Table 3 (`w/o prefix` chỉ suy giảm +1.41%) & Table 2:** Củng cố Mục 12 của `Plan110.md` — không lấy tối ưu KV/prefix làm đóng góp chính.
3. **Áp dụng chuẩn đánh giá & quy trình thực nghiệm minh bạch (Appendix C):**
   - Dùng **trung bình nhân chuẩn hóa (`NormMS`, `NormP95`, `NormWCT`)** theo baseline cơ sở (FIFO/RoundRobin) để tổng hợp công bằng kết quả trên nhiều họ DAG có độ dài chênh lệch lớn.
   - Áp dụng **WfCommons JSON + Deterministic Lifting (với seed cố định)** kết hợp **file Manifest + một script Exporter duy nhất** (Appendix C.4) để đảm bảo 100% số liệu trong báo cáo Đồ án có thể kiểm chứng và tái lập.
