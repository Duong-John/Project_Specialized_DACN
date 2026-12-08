# Phân tích & Xác minh Paper: Helium (`arXiv:2603.16104v1`)

- **Tên bài báo:** *Efficient LLM Serving for Agentic Workflows: A Data Systems Perspective (Extended)*
- **Tác giả:** Noppanat Wadlom, Junyi Shen, Yao Lu (National University of Singapore — NUS)
- **Nguồn gốc Local:** [2603.16104v1_helium.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2603.16104v1_helium.pdf) (18 trang, `arXiv:2603.16104v1 [cs.MA] 17 Mar 2026`, mã nguồn ghi trong bài: `https://github.com/mlsys-io/helium_demo`)
- **Ghi chú đối chiếu của người dùng:** [user_analyze_helium.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_helium.md)
- **Tài liệu lõi của Đồ án:** [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md)

---

## 1. Tổng quan cơ chế ra quyết định của Helium (và điểm khác biệt về bài toán)

Khác với SAGA, HexAGenT và TOPAS (đều thuộc nhóm **Online Serving** — các workflow đến liên tục theo thời gian và cần tối ưu WCT/SLO của từng workflow riêng lẻ), **Helium tiếp cận từ góc nhìn Hệ cơ sở dữ liệu (Data Systems / Batch Query Processing)**:
- Xem mỗi agentic workflow là một **kế hoạch truy vấn tĩnh (*query plan DAG*)** được viết bằng ngôn ngữ miền riêng (DSL, Listing 1, tr. 7), và thực thi trên một **lô dữ liệu đầu vào (*batch of queries*)** nhằm tối thiểu hóa **tổng thời gian hoàn thành cả lô (*makespan* $T(\sigma)$)**.
- Gồm 2 tầng xử lý chính (Figure 3, tr. 4):
  1. **Query Optimizer (§4):** Tối ưu logic đồ thị trước khi chạy qua *Operator Pruning* (xóa nhánh thừa), *Common Subgraph Elimination — CSE* (gộp đồ thị con trùng lặp), và *Global Prompt Cache* (thay toán tử LLM tất định đã có sẵn kết quả bằng `CacheFetch`).
  2. **Query Processor (§5):** Dựng **Templated Radix Tree (TRT)** $T = (V, E, E')$ để vừa nắm cấu trúc tiền tố dùng chung ($E$) vừa nắm quan hệ phụ thuộc DAG ($E'$), thực hiện nạp sẵn KV-cache chủ động (*Proactive KV Caching*) và chạy thuật toán **Cache-Aware Scheduling** (Algorithm 1, tr. 6) tạo ra lịch trình mềm dạng chuỗi lồng nhau (*nested sequences*) trên vLLM v0.16.0.

### Mô hình chi phí toán học (Section 5, trang 5–6)
Helium mô hình hóa chi phí theo đơn vị **token-step** (tổng số token chiếm giữ bộ nhớ KV cộng dồn qua tất cả các bước sinh token) cho lời gọi thứ $j$ ($l^i_j$) trên worker $i$ (có dung lượng KV là $M_i$):
- **Prefill token usage (số token mới không trùng prefix với lời gọi ngay trước đó $l^i_{j-1}$):**
  $$u_p(i, j) = \begin{cases} \sum_{v \in \text{path}(r, l^i_j)} \omega(v), & \text{nếu } j = 1 \\ \sum_{v \in \text{LCApath}(l^i_{j-1}, l^i_j)} \omega(v), & \text{ngược lại} \end{cases}$$
- **Decode cumulative token usage (cấp số cộng $1 + 2 + \dots + \text{len}_{\text{out}}$):**
  $$u_d(i, j) = \frac{1}{2}\text{len}_{\text{out}}(l^i_j)\left(\text{len}_{\text{out}}(l^i_j) + 1\right)$$
- **Tổng chi phí token usage:**
  $$u(i, j) = \alpha_i \left(\text{len}_{\text{out}}(l^i_j) \times u_p(i, j) + u_d(i, j)\right)$$
  (với $\alpha_i = 1/M_i$ nếu các worker đồng nhất).
- **Độ trễ tiền nhiệm (*Precedence delay*, mô hình hóa hiệu ứng batching giữa các bước phụ thuộc):**
  $$d(i, j) = \alpha_i M_i \times \text{len}_{\text{out}}(l^i_j)$$
- **Bài toán tối ưu (NP-hard, §5 tr. 6):** Tối thiểu hóa $T(\sigma) = \max_{i,j} c(i, j)$ với ràng buộc $b(i, j) \ge c(i', j') + d(i', j')$ cho mọi cạnh phụ thuộc $(l^{i'}_{j'}, l^i_j) \in E'$ và $c(i, j) = b(i, j) + u(i, j)$. Đối chiếu với bộ giải tối ưu MILP trên cấu hình nhỏ (Table 5, tr. 10), thuật toán tham lam của Helium chỉ cách điểm tối ưu trung bình **0.9%** (tối đa 3.6%), với độ phức tạp thời gian $O(|V_{\text{int}}| \cdot c_{\max}^3 + |E'| \cdot d)$ (Theorem B.1, Appendix B, tr. 17–18).

---

## 2. Đối chiếu 8 Features của Thesis trong Helium

| # | Feature trong Thesis | Mức độ xuất hiện trong Helium | Cách mô hình hóa / Công thức trong Helium | Vai trò trong quyết định của Helium | Đánh giá cơ sở (Grounding) cho Thesis |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | **Dependency / readiness** | **RẤT MẠNH (DAG tĩnh + TRT)** | **§5 (tr. 5–6) & Appendix A (Alg. 2):** Biểu diễn đồ thị phụ thuộc $G=(L, E')$ gắn trên lá của cây TRT, kèm ràng buộc $b(i,j) \ge c(i',j') + d(i',j')$. | Quyết định toán tử nào đủ điều kiện lập lịch (`CanSchedule`) trong Algorithm 1 và ngăn chặn stall bằng cách xen kẽ toán tử độc lập (Fig. 13d). | **Cơ sở MẠNH** cho DAG tĩnh đa nhánh, nhưng không hỗ trợ tiết lộ trực tuyến (*online reveal*). |
| 2 | **Criticality** (Đường găng) | **RẤT MẠNH (Trích dẫn CPM kinh điển 1959)** | **§5 (Alg. 1, tr. 6) & Appendix B (tr. 17):** Trích dẫn trực tiếp **Kelley & Walker (1959) `[30]`** (*Critical-path planning and scheduling*). Pha khởi tạo sắp xếp tô-pô tính độ sâu phụ thuộc; `SelectChildren` dùng *critical-path heuristic* ưu tiên nhánh con có **độ sâu phụ thuộc tích lũy lớn nhất** (*greatest aggregated dependency depth*) và thời điểm sớm nhất. | Trực tiếp định hướng thứ tự duyệt DFS trên cây lập lịch để đẩy nhanh các chuỗi phụ thuộc dài nhất nhằm giảm tổng makespan. | **Cơ sở RẤT UY TÍN** để dẫn nguồn kinh điển (Kelley & Walker, 1959) nối feature `C` với lý thuyết lập lịch đường găng cổ điển, bổ sung cho công thức xác suất trực tuyến của TOPAS. |
| 3 | **Downstream impact** | **Gián tiếp (ở mức cây con & cắt tỉa)** | **Appendix B (tr. 17):** `SelectBestChild` dựng đồ thị phụ thuộc tạm giữa các cây con anh em chưa lập lịch; `UpdateState` lan truyền các cạnh phụ thuộc vừa giải tỏa. **§4 (tr. 4):** *Operator Pruning* duyệt ngược xóa nút không tác động tới đầu ra. | Dùng để sắp xếp thứ tự giữa các nhóm toán tử cùng chia sẻ tiền tố; không định nghĩa chỉ số đếm fan-out riêng cho từng request lẻ trong hàng đợi online. | **Gián tiếp.** Không tường minh bằng quy tắc đếm $n_a(t)$ của TOPAS. |
| 4 | **Workflow progress** | **Không tường minh cấp workflow** | Tối ưu tổng **batch makespan** $T(\sigma)$ thay vì tiến độ từng workflow riêng lẻ đến trực tuyến. | Không có biến tiến độ % của từng workflow. | **Không có cơ sở trực tiếp** (do khác mô hình batch vs. online). |
| 5 | **Remaining work** | **CÓ (dạng chi phí token-step tĩnh)** | **§5 (tr. 6) & §6 (tr. 7):** Ước lượng chi phí mỗi toán tử $u(i,j)$ và $d(i,j)$ dựa trên độ dài đầu ra trung bình $\text{len}_{\text{out}}(l)$ đo thử trước (*offline profiling*). | Làm tham số cho mô hình chi phí lập lịch trước khi chạy (*compile-time soft schedule*), không cập nhật phần dư động như TOPAS. | **Cơ sở TỐT** về cách lập mô hình chi phí từ *offline profiling* (nhưng chỉ là ước lượng tĩnh theo trung bình). |
| 6 | **Waiting time** (chống starvation) | **Không có** | Chỉ có cờ `force = true` (Algorithm 1, dòng 5) để ép chạy toán tử có thời điểm bắt đầu sớm nhất khi thuật toán bị kẹt chờ độ trễ tiền nhiệm. | Không giải quyết *starvation* giữa các workflow trực tuyến đến rải rác theo thời gian. | **Không có cơ sở từ Helium** (cần dùng LLF từ HexAGenT và Task-Level Aging từ TOPAS). |
| 7 | **Uncertainty** | **KHÔNG CÓ (Điểm mù tự thừa nhận ở §9)** | Dùng giá trị trung bình tĩnh $\text{len}_{\text{out}}$, ép *greedy sampling* (temperature = 0) để bảo toàn tính tất định (§4, §7.1), loại bỏ remote API calls (§2). | Không mô hình hóa bất định; Section 9 thừa nhận thẳng đây là hạn chế lớn nhất cần *stochastic cost models* trong tương lai. | **Cơ sở CỰC MẠNH cho Research Gap:** Là bằng chứng trích dẫn trực tiếp khẳng định cách tiếp cận tĩnh thất bại trước *dynamic branching* và *unpredictable tool latencies*. |
| 8 | **Cache / KV state** | **TRỌNG TÂM SỐ 1** | **§4–5:** *Proactive Prompt Cache* (`CacheFetch`), *Proactive KV Cache* (ghim prefix trên vLLM), và *TRT Cache-Aware Scheduling* (nested sequences). | Chiếm vai trò trung tâm; tuy nhiên **Table 3 & Table 7 (Appendix D)** chứng minh tỷ lệ trúng cache cao một mình là **chưa đủ** nếu thiếu lập lịch nhận thức workflow. | **Cơ sở MẠNH** để phản biện vai trò độc lập của *Workflow Scheduling* so với *KV Caching* đơn thuần. |

---

## 3. Xác minh & Phản biện ghi chú của người dùng (`user_analyze_helium.md`)

Đối chiếu từng ý trong [user_analyze_helium.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_helium.md) với bản PDF gốc:

1. **Về trích dẫn Kelley & Walker (1959) và Algorithm 1 (`SelectChildren`, độ sâu phụ thuộc tích lũy):**
   - **Xác minh:** **CHÍNH XÁC 100%** (Section 5 tr. 6, Ref. `[30]` tr. 14, Appendix B tr. 17).
2. **Về Section 9 (Research Gap: dynamic branching/fan-out & unpredictable external API/tool latencies):**
   - **Xác minh:** **CHÍNH XÁC 100%** (Section 9, tr. 13). Đây là trích dẫn cực kỳ đắt giá cho phần Đặt vấn đề / Research Gap của Đồ án.
3. **Về công thức chi phí $u(i,j)$ và $d(i,j)$:**
   - **Xác minh & Chỉnh lỗi gõ:** Bản ghi chú của bạn bị mất ký hiệu $\alpha_i$, dấu phân số $\frac{1}{2}$ và chỉ số dưới $l^i_j$ khi copy từ PDF. Công thức chuẩn đã được khôi phục đầy đủ tại Mục 1 bên trên: $u(i,j) = \alpha_i(\text{len}_{\text{out}}(l^i_j)\times u_p(i,j) + \frac{1}{2}\text{len}_{\text{out}}(l^i_j)(\text{len}_{\text{out}}(l^i_j)+1))$ và $d(i,j) = \alpha_i M_i \times \text{len}_{\text{out}}(l^i_j)$.
4. **Về luận cứ "KV-cache hit rate cao một mình không đủ":**
   - **Xác minh:** **CHÍNH XÁC 100%** — dẫn nguồn chính xác từ **Appendix D, Table 7 (tr. 18)** (vLLM trên Qwen3-14B đạt hit rate 43.0%, cao hơn Helium +0.3%, nhưng độ trễ đầu-cuối vẫn kém hàng chục lần vì không lập lịch song song toàn cục) kết hợp **Table 3 (Ablation Study, tr. 10)** (bỏ `CAS` giảm 17.66%, bỏ `PP` giảm 23.35%, trong khi bỏ `KV` chỉ giảm 3.55%).
5. **Về số liệu overhead HTTP/OpenAI API (3.1 ms) và Load Balancer (89 µs):**
   - **Xác minh:** **CHÍNH XÁC 100%** (Section 7.5, tr. 12 — đo trên *Trading* workflow, batch 16, 1,408 LLM calls).
   - **Lưu ý phản biện nhẹ:** Số liệu 3.1 ms đo trên **cùng một máy chủ cục bộ (same machine)**; nếu triển khai Tầng 2 trên nhiều máy khác nhau qua mạng LAN thì độ trễ truyền tin có thể lớn hơn một chút (nhưng vẫn rất nhỏ so với hàng giây suy luận LLM).
6. **Về 5 mẫu workflow nguyên thủy (Figure 2, Section 7.1, Table 1):**
   - **Xác minh:** **CHÍNH XÁC 100%!** Gồm: *Map-Reduce*, *Multi-Agent Debate*, *Multi-Agent Reflection*, *Iterative Refinement*, *Parallel Chains* (cộng thêm workflow ghép *Trading* gồm 19 agents, 88 LLM operators ở §7.2).
7. **Điểm PHẢN BIỆN BỔ SUNG cần nhớ khi trích dẫn Helium trước Hội đồng:**
   - **Phân biệt bài toán Batch vs. Online:** Helium tối ưu **batch makespan** (cả lô query nộp vào 1 lần, không có *arrival process* rải rác, không có *waiting time / starvation*, không có *P95/P99 WCT* theo từng workflow độc lập — trong Fig. 12c Helium chỉ vẽ CDF độ trễ *per-request*). Do đó, khi đưa Helium vào bảng so sánh liên quan (*Related Work*), cần nói rõ Helium giải quyết **static batch query optimization**, còn Đồ án ta giải quyết **online adaptive scheduling under partial information**.
   - **Điểm thú vị về *Memory Footprint* (Fig. 11b, tr. 12):** Helium chỉ tốn **552 KiB** metadata cho TRT ở 16 nhánh (so với **14.8 MiB** của SGLang RadixCache) và tổng thời gian lập kế hoạch `< 230 ms` (Fig. 11a). Điều này cho thấy một góc nhìn rất hay cho câu hỏi **RQ6 (Trade-off về Overhead)** của ta: ngoài CPU time, **bộ nhớ trạng thái (state memory footprint)** cũng là một đại lượng overhead cụ thể có thể đo đạc!

---

## 4. Ta có thể tham khảo đưa vào bài toán của mình như thế nào?

1. **Hoàn thiện cơ sở trích dẫn cho `Criticality (C)`:** Trích dẫn song song **Kelley & Walker (1959)** (qua Helium §5) làm nền tảng lý thuyết quản lý dự án kinh điển (độ sâu đường găng tô-pô cho phiên bản nhẹ/tĩnh) và **TOPAS (Eq. 5–6)** cho phiên bản xác suất động có phân phối thời lượng.
2. **Củng cố sắc bén luận điểm Research Gap & Phạm vi Đồ án:**
   - Dẫn **Helium Section 9** để khẳng định ngay cả một trình tối ưu kiểu Database mạnh như Helium cũng bất lực trước *dynamic branching* và *unpredictable tool latencies* → cần **Partial Information + Adaptive Scheduling**.
   - Dẫn **Helium Appendix D (Table 7) & Table 3** để bảo vệ quyết định ở Mục 12 của [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L211-L216): không lấy tối ưu KV-cache làm đóng góp chính vì *hit rate* cao mà thứ tự lập lịch kém vẫn cho độ trễ đầu-cuối rất tệ.
   - Dẫn **Helium Section 7.5** (3.1 ms OpenAI HTTP API, 89 µs load balancer) để bảo vệ tính khả thi của kiến trúc **External Scheduler/Router trước vLLM** (Phase E / Tầng 2).
3. **Chuẩn hóa phân loại Topology Workload:** Đối chiếu 5 mẫu nguyên thủy của Helium (*Map-Reduce*, *Debate*, *Reflection*, *Iterative Refinement*, *Parallel Chains*) để ánh xạ vào 4–5 dạng cấu trúc DAG trong Mục 2.4 của `Plan110.md` (*Linear*, *Fork-Join*, *Diamond*, *Iterative/Retry*, *Dynamic*).
4. **Học cách đo *Optimality Gap* (Table 5, §7.3):** Trên các cấu hình DAG nhỏ, Helium dùng bộ giải **MILP** (giới hạn bài toán nhỏ) để đo khoảng cách từ thuật toán tham lam tới nghiệm tối ưu lý thuyết (*Optimality Gap = 0.9%*). Trong Đồ án ta, nếu muốn phần đánh giá ở Phase B/D thật thuyết phục trước Hội đồng, ta có thể lấy **Full-State Reference** (hoặc Offline Oracle biết trước toàn bộ DAG + thời gian chạy thật) làm mốc cận trên để tính *Optimality/Efficiency Gap* tương tự!
