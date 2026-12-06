# Phân tích & Xác minh Paper: SAGA (`arXiv:2605.00528v2`)

- **Tên bài báo:** *SAGA: Workflow-Atomic Scheduling for AI Agent Inference on GPU Clusters*
- **Tác giả:** Dongxin Guo, Jikun Wu, Siu-Ming Yiu
- **Nguồn gốc Local:** [2605.00528v2_saga.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2605.00528v2_saga.pdf) (31 trang, `arXiv:2605.00528v2 [cs.DC] 19 Jun 2026`)
- **Ghi chú đối chiếu của người dùng:** [user_analyze_saga.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_saga.md)
- **Tài liệu lõi của Đồ án:** [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md)

---

## 1. Đánh giá độ uy tín học thuật của SAGA (Kiểm chứng trực tuyến)

### 1.1. Trạng thái công bố và độ tin cậy nguồn
<!-- - **Trạng thái hiện tại: arXiv Preprint (chưa được xác minh là đã qua bình duyệt / peer-reviewed).**
  - Xác minh trên trang gốc arXiv: https://arxiv.org/abs/2605.00528 (v1 nộp ngày 01/05/2026, v2 cập nhật ngày 19/06/2026; chuyên mục chính `cs.DC` — Distributed, Parallel, and Cluster Computing).
  - Trang arXiv không có mục `Comments` hay `Journal-ref` xác nhận đăng tại hội nghị/tạp chí nào và cũng không gắn liên kết mã nguồn chính thức.
- **Lưu ý quan trọng về bản PDF trên GitHub so với arXiv v2:**
  - Một kho mã nguồn liên quan tồn tại trên GitHub tại https://github.com/abhinavcse22/SAGA (0 sao tại thời điểm kiểm tra, thuộc tài khoản bên thứ ba `abhinavcse22`, nhưng có các commit đầu tiên từ tài khoản `bettyguo` khớp với tiền tố email của tác giả Dongxin Guo).
  - File `paper/hpdc26-SAGA.pdf` trong repo đó được định dạng theo mẫu hội nghị ACM HPDC '26 và ghi `HPDC'26` ở Table 11, nhưng bản **arXiv v2 (19/06/2026)** mà ta đang đọc đã **xóa nhãn `HPDC'26` đổi thành `This work`** (Table 11, trang 21) và lược bỏ phần cảm ơn reviewer HPDC.
  - Ngoài ra, một số cơ sở dữ liệu (Google Scholar, ACM DL, DBLP, trang web HPDC '26) không truy cập trực tiếp được do cơ chế chặn bot/chứng chỉ TLS. Vì vậy, **khi trình bày trước Hội đồng, bắt buộc gọi SAGA là một bản thảo tiền ấn phẩm (arXiv preprint, 2026), KHÔNG khẳng định SAGA là bài báo đã đăng tại HPDC '26.**
- **Uy tín tác giả:**
  - Tác giả cao cấp **GS. Siu-Ming Yiu** là Giáo sư chính thức tại Khoa Khoa học Máy tính, Đại học Hồng Kông (HKU) — xác minh tại https://www.cs.hku.hk/people/academic-staff/smyiu/.
  - Nhóm tác giả Dongxin Guo, Jikun Wu, Siu-Ming Yiu cũng có công bố đồng tác giả tại hội nghị lớn (ví dụ EMNLP 2026 trên ACL Anthology: https://aclanthology.org/2026.emnlp-main.1808/). -->

- Dương: Tôi tra được rằng Paper này được chấp thuận tại hội nghị **The 35th International Symposium on High-Performance Parallel and Distributed Computing; July 13–16, 2026; Cleveland, OH, USA**

### 1.2. Cảnh báo về lỗi trích dẫn nội tại trong SAGA (Cần biết để tránh trích dẫn sai dây chuyền)
Khi kiểm tra kỹ danh mục tài liệu tham khảo (References, trang 22–29) của `2605.00528v2_saga.pdf`, phát hiện một số điểm thiếu chặt chẽ học thuật của bản preprint này:
1. **Trích dẫn nhầm bài Continuum (`[30]`):** Tại mục 1.2 (trang 2), SAGA viết *"Continuum [30] introduces KV cache TTL but without formal guarantees"*, nhưng Reference `[30]` (trang 24–25) lại là bài báo của Matthijs Jansen et al. (ICPE 2023) về *compute continuum* (hạ tầng đám mây–biên), không phải bài báo về KV-cache TTL cho LLM agent.
2. **Trích dẫn nguồn cho Table 1 (`[62]`):** Table 1 (trang 6) ghi *"Tool call latency distributions from production traces [62]"*, nhưng `[62]` là **BurstGPT (KDD 2025)** — một bộ dữ liệu trace truy vấn LLM chat (prompt/response length, arrival time), không phải tập trace đo độ trễ thực thi công cụ (Code execution, File ops, Web/API, DB).
3. **Trích dẫn `[9]` không khớp ngữ cảnh:** SAGA trích `[9]` cho độ trễ tool 50ms–30s và độ dài ngữ cảnh 16K–128K tokens (trang 2, 5), trong khi `[9]` là bài báo tại hội nghị *PERSUASIVE 2025* về *embodied persuasive agents*.

> **Kết luận về độ uy tín:** SAGA có khung kỹ thuật rõ ràng (với tác giả cao cấp từ HKU) và rất có giá trị để **tham khảo ý tưởng kiến trúc, công thức và định vị khoảng trống nghiên cứu (Research Gap)**, nhưng vì là **preprint có lỗi trích dẫn thứ cấp**, ta **chỉ dùng SAGA làm tài liệu tham chiếu trực tiếp cho các đóng góp/công thức của chính nó**, không lấy SAGA làm bằng chứng duy nhất cho các số liệu thực nghiệm bên ngoài (như nguồn gốc Table 1).

---

## 2. Cơ chế ra quyết định tổng thể của SAGA

SAGA (*Workflow-Atomic Scheduling*) xem toàn bộ một phiên làm việc của AI Agent (*agent workflow/session*) là đơn vị lập lịch bậc nhất, vận hành qua 3 tầng (Section 3.1, Figure 2, trang 6 & 30):
1. **Agent Interface Layer:** Xây dựng **AEG** (*Agent Execution Graph* — đồ thị thực thi của agent) từ gợi ý của framework (*explicit hints* như LangChain/AutoGen) hoặc suy luận mẫu (*pattern inference*, §3.3).
2. **Global Scheduler:** Gồm 3 bộ máy phối hợp trên trạng thái cụm (*Cluster State*):
   - **Affinity Router (§5.1):** Định tuyến request về đúng worker đang giữ KV-cache của phiên đó.
   - **Work Stealer (§5.2):** Đánh cắp tác vụ ngẫu nhiên (*randomized work stealing*) khi có worker rảnh quá 100ms hoặc độ lệch tải vượt 2.0×, kèm di chuyển KV-cache qua Llumnix.
   - **AFS Engine (§6):** Tính điểm công bằng theo mức độ khẩn cấp hoàn thành tác vụ (*Agent Fair Share*) mỗi 100ms để phân bổ tài nguyên và chiếm chỗ (*preemption*).
3. **Worker Pool (mở rộng trên vLLM):** Quản lý KV-cache bằng thuật toán đẩy cache nhận thức workflow **WA-LRU** (§4.1), thời gian giữ cache thích nghi theo công cụ **Tool-Call-Aware TTL** (§4.2) và nạp trước suy đoán **Speculative Prefetching** (§4.3).

---

## 3. Đối chiếu 8 Features của Thesis trong SAGA

Bảng dưới đây trả lời câu hỏi cốt lõi của Bước 1: **Trong 8 features được định nghĩa ở Mục 4.1 của [Plan110.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Thesis/Plan110.md#L73-L86), SAGA có cung cấp cơ sở khoa học (grounding) cho những feature nào, mô hình hóa bằng công thức gì và dùng vào quyết định nào?**

| # | Feature trong Thesis | Mức độ xuất hiện trong SAGA | Cách mô hình hóa / Công thức trong SAGA | Vai trò trong quyết định của SAGA | Đánh giá cơ sở (Grounding) cho Thesis |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | **Dependency / readiness** | **Trung bình** (chủ yếu chuỗi tuần tự ReAct / cây) | **Definition 1 (§3.2, tr. 7):** $G = (V, E, P, \phi)$ với $E \subseteq V \times V$ là cạnh phụ thuộc thực thi. | Dùng tập nút kế tiếp $\text{succ}(v_s)$ để tính xác suất tái dùng cache $P_{\text{reuse}}(s)$ (Eq. 4) và nạp trước cache (§4.3). Không xét bài toán *readiness* của nhiều nhánh chạy song song trong DAG. | **Một phần.** Xác nhận mô hình đồ thị phụ thuộc, nhưng SAGA chưa giải quyết DAG đa nhánh (Fork-Join/Diamond). |
| 2 | **Criticality** (Đường găng) | **Không dùng trong thuật toán** | Chỉ nhắc ký hiệu $T_\infty$ trong **Theorem 1 (§5.2, tr. 10)** khi trích dẫn cận lý thuyết work stealing $O(T_1/P + T_\infty)$ của Blumofe (1994). | **Không tham gia** vào công thức tính điểm lập lịch hay routing của SAGA. | **Chưa có cơ sở từ SAGA.** Cần tìm cơ sở từ các bài báo khác (ví dụ TOPAS, HexAGenT, lập lịch DAG). |
| 3 | **Downstream impact** | **Rất yếu (gián tiếp 1 bước)** | **Eq. 4 (§4.1, tr. 8):** Chỉ duyệt tập nút kế tiếp trực tiếp $\text{succ}(v_s)$ để cộng dồn $P(v_s \to u)\cdot\text{overlap}(s, u)$. | Chỉ phục vụ ước lượng tái dùng KV-cache ở bước ngay kế tiếp, không đo số lượng nút/nhánh downstream bị mở khóa. | **Chưa có cơ sở từ SAGA** cho tầng lập lịch hàng đợi trên DAG phân nhánh. |
| 4 | **Workflow progress** | **Gián tiếp** | **§6.2 & Eq. 11 (§6.3, tr. 11):** Dùng dịch vụ tích lũy $S_i(t)$ (*cumulative service* đã nhận tới epoch $t$) để cập nhật lượng việc còn lại $W_i - S_i(t)$. | Không xuất hiện như một tỷ lệ phần trăm tiến độ độc lập, mà gộp vào phép tính lại AFS theo tiến độ mỗi 100ms (§6.2). | **Gián tiếp.** Gợi ý mối liên hệ chặt giữa *Progress* và *Remaining work* (cần cẩn thận tránh đa cộng tuyến/dư thừa feature). |
| 5 | **Remaining work** | **RẤT RÕ RÀNG** | **Eq. 9 (§6.1, tr. 11):** $\text{work}_{\text{remain}}(t) = \sum_{v \in \text{pending}(t)} (T_{\text{prefill}}(v) + T_{\text{decode}}(v))$ (đơn vị: GPU-giây, ước lượng từ profiling [1]). | Đi trực tiếp vào **AFS** (Eq. 8): $\text{AFS}_i = \sum_{t \in \mathcal{T}_i} \frac{\text{work}_{\text{remain}}(t)}{\text{deadline}(t) - t_{\text{now}}}$. Quyết định tỷ lệ cấp phát GPU, ưu tiên routing và preemption (§6.2). | **Cơ sở MẠNH.** Có công thức rõ ràng để trích dẫn; nhưng cần lưu ý **chiều ưu tiên** (xem mục 4 bên dưới). |
| 6 | **Waiting time** (chống starvation) | **Có (dạng ngưỡng & hàng đợi)** | Không nằm ở Eq. 8 (§6.1). Xuất hiện ở 3 nơi: (1) **§6.2:** ngưỡng chặn > 500ms kích hoạt preemption; (2) **§5.2:** work stealing lấy *oldest pending session* (chờ lâu nhất); (3) **Eq. 2 (§4.1):** thời gian nhàn rỗi cache chuẩn hóa $\hat{R}(s) = \frac{t_{\text{now}} - t_{\text{last}}(s)}{\tau_{\max}}$. | Chống bỏ đói (*starvation*) cho light tenants (Table 6: SLO của light tenant tăng từ 43.2% lên 98.7%) và chống tắc nghẽn cục bộ khi work stealing. | **Cơ sở TỐT** về vai trò chống starvation, nhưng cần phân biệt rõ *waiting time* với *remaining time to deadline* trong Eq. 8. |
| 7 | **Uncertainty** | **RẤT RÕ RÀNG (2 nguồn)** | (1) **Xác suất rẽ nhánh (§3.2):** $P(v \to u) \in [0, 1]$, sai số suy luận $\epsilon \approx 0.13$ (§9.4).<br>(2) **Phương sai độ trễ tool (§4.2, §7.1, §9.10):** Khớp Log-normal $(\mu_t, \sigma_t)$, cận Theorem 3 chứa $O(\sigma_{\text{tool}}/\text{TTL}_{\text{adaptive}})$, đo độ nhạy theo hệ số biến thiên $CV = \sigma/\mu$ (Table 10). | **Chỉ dùng ở tầng KV-cache** (tính $P_{\text{reuse}}$ trong WA-LRU, tính TTL thích nghi ở Algorithm 1, chọn nhánh prefetch ở §4.3). **KHÔNG dùng trong điểm ưu tiên lập lịch hàng đợi (AFS).** | **Cơ sở RẤT MẠNH cho Novelty.** SAGA chứng minh Uncertainty tác động mạnh tới TCT (+53% khi $CV=3.0$), nhưng bỏ trống việc đưa Uncertainty vào scheduling priority. |
| 8 | **Cache / KV state** | **TRỌNG TÂM SỐ 1** | **Eq. 1–6 (§4.1–4.2) & Eq. 7 (§5.1):** Điểm đẩy cache $P_{\text{evict}}(s) = \alpha \hat{R}(s) + \beta(1 - P_{\text{reuse}}(s)) + \gamma \hat{S}(s)$; áp lực bộ nhớ $m$; điều kiện định tuyến `cached(w*_s, s)`. | Chi phối gần như toàn bộ hiệu năng của SAGA (Table 4: bỏ session affinity làm TCT tăng +96%, bỏ WA-LRU tăng +54%, bỏ TTL tăng +42%). | **Cơ sở MẠNH** để chứng minh vai trò của KV state nếu mở rộng scope, đồng thời giúp ta tách bạch ranh giới: bài toán của ta tập trung vào tầng lập lịch hàng đợi (*queue scheduling*) độc lập với sửa sâu KV engine. |

---

## 4. Xác minh & Phản biện ghi chú của người dùng (`user_analyze_saga.md`)

Đối chiếu từng ý trong [user_analyze_saga.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/User_Analyze_Paper/user_analyze_saga.md) với toàn văn SAGA:

1. **Về mục `Section 6.1: R (Remaining), W (Waiting)`:**
   - **Xác minh:** `R` (*Remaining work* = $\text{work}_{\text{remain}}(t)$) đúng là nằm ở Section 6.1 (Eq. 8–9).
   - **Đính chính (Phản biện):** Thành phần ở mẫu số của Eq. 8 là $\text{deadline}(t) - t_{\text{now}}$ (**thời gian còn lại đến deadline / slack time**), **không phải** *Waiting time* (thời gian request đã chờ trong hàng đợi). Nếu hội đồng hỏi nguồn của `W` (*Waiting time*) trong SAGA, cần dẫn chính xác tới **Section 5.2** (lấy phiên chờ lâu nhất khi work stealing) và **Section 6.2** (ngưỡng bị chặn 500ms để preemption), chứ không dẫn Eq. 8 như là công thức waiting time.
2. **Về mục `Section 3.2, 4.2, 9.10: U (Uncertainty)`:**
   - **Xác minh:** **Hoàn toàn chính xác.** Nhận xét của bạn về việc SAGA chỉ dùng Uncertainty để giữ/xóa KV-cache còn đồ án ta khảo sát giá trị của Uncertainty trong quyết định thứ tự lập lịch (*scheduling priority*) là một điểm nhấn nghiên cứu rất sắc bén.
3. **Về `Limitation` (Explicit hints & Dynamic multi-agent workflows):**
   - **Xác minh:** **Hoàn toàn chính xác** (Section 1.5 Limitation 1, Section 3.3, Section 9.4 Table 5). Khi không có *explicit hints*, độ chính xác AEG còn 87% và TCT giảm hiệu năng **15.6%**; không có AEG thì TCT tệ hơn **+95.8%**; và trên *dynamic multi-agent workflows* (AutoGen, CrewAI) SAGA phải suy luận lại AEG mỗi epoch. Đây là bằng chứng thực nghiệm trực tiếp ủng hộ hướng **Partial Information + Adaptive Scheduling**.
4. **Về `Overhead 45.2ms–112.8ms` (Table 7):**
   - **Xác minh:** Số liệu khớp chính xác **Table 7 (trang 19)**.
   - **Phản biện cần chuẩn bị:** Với tác vụ SWE-bench kéo dài trung bình **203.4 giây**, 45.2ms dựng AEG một lần chỉ chiếm ~0.02% TCT. Để tránh bị hội đồng phản biện ngược, cần lập luận đầy đủ rằng chi phí của SAGA không chỉ là 45.2ms tĩnh, mà gồm: (a) **chi phí dựng lại AEG liên tục** trong workflow động (§1.5), (b) **chi phí di chuyển KV-cache 230ms (mean) – 890ms (P95)** mỗi lần work stealing/preemption (Table 7), và (c) **độ phức tạp kiến trúc** (~9.7K dòng code sửa sâu vào vLLM, Ray, Llumnix — §8).
5. **Về `Table 1` làm phân phối Log-normal cho $T_{\text{tool}}$:**
   - **Xác minh số liệu:** Các mốc P50/P95/P99 khớp hoàn toàn với **Table 1 (trang 6)**.
   - **Phản biện QUAN TRỌNG (2 điểm):**
     - *Thứ nhất (về nguồn trích dẫn):* Như đã nêu ở Mục 1.2, SAGA chú thích Table 1 lấy từ BurstGPT `[62]`, nhưng BurstGPT không phải trace đo độ trễ tool. Do đó, **không nên nói với hội đồng đây là số liệu thực đo từ BurstGPT**, mà chỉ nên ghi là *tham số cấu hình độ trễ công cụ tham khảo từ SAGA (Table 1)*.
     - *Thứ hai (về toán học của phân phối Log-normal):* Với phân phối Log-normal chuẩn, tỷ số $\frac{\ln(\text{P99}/\text{P50})}{\ln(\text{P95}/\text{P50})}$ luôn bằng hằng số $\frac{2.326}{1.645} \approx 1.414$. Tuy nhiên, kiểm tra số liệu Table 1 của SAGA cho thấy: Code execution có tỷ số $\approx 1.95$, Web/API có tỷ số $\approx 2.38$, File ops $\approx 1.67$, DB $\approx 1.68$. Điều này có nghĩa là **đuôi (P99) trong Table 1 nặng hơn Log-normal chuẩn**. Khi cài đặt mô phỏng, nếu khớp Log-normal bằng P50 và P95 thì P99 sinh ra sẽ nhỏ hơn Table 1; còn nếu muốn tái hiện đúng đuôi nặng (P99 = 28s, 45s), ta có thể dùng mô hình hỗn hợp (*Log-normal + heavy-tail/outlier*) hoặc nêu rõ cách ước lượng tham số $(\mu, \sigma)$ từ cặp (P50, P95) để đảm bảo tính nhất quán toán học.

---

## 5. Ta có thể tham khảo đưa vào bài toán của mình như thế nào?

1. **Kế thừa công thức ước lượng `Remaining work` (Eq. 9) & Chuẩn hóa feature (Eq. 2–3):**
   - Có thể áp dụng cách mô hình hóa khối lượng công việc còn lại bằng tổng thời gian ước lượng các nút chưa chạy $\sum_{v \in \text{pending}(t)} \hat{T}_{\text{exec}}(v)$ (khi ở chế độ Full-State), đồng thời học cách **chuẩn hóa mọi feature về đoạn `[0, 1]`** (như $\hat{R}(s), \hat{S}(s)$ trong Eq. 2–3 của SAGA) trước khi cộng tuyến tính vào hàm điểm `Score(r, t)` của Thesis.
   - **Lưu ý chiều dấu:** Cần thí nghiệm rõ hai biến thể: ưu tiên `Remaining work` nhỏ (giống SRPT, tối ưu Mean WCT) so với ưu tiên `Remaining work / Slack` lớn (giống AFS của SAGA, tối ưu SLO / P99 WCT).
2. **Kế thừa cách mô hình hóa `Uncertainty` trong Workload & Simulator:**
   - Dùng cấu trúc xác suất chuyển nhánh $P(v \to u)$ (Definition 1, Figure 3) để mô phỏng **Dynamic branch & Retry workflows** (ví dụ xác suất retry 0.30–0.40 như Figure 3).
   - Dùng chỉ số **CV** (*Coefficient of Variation* = $\sigma/\mu$ từ 0.5 đến 3.0 như Table 10, §9.10) để điều khiển trục **Uncertainty level (thấp → cao)** trong Experimental Matrix (Mục 9 của `Plan110.md`).
3. **Định vị rõ ranh giới & Khoảng trống nghiên cứu (Research Positioning):**
   - Trong báo cáo đồ án, SAGA là minh chứng trực tiếp cho 3 lập luận:
     1. *Workflow-aware scheduling* mang lại lợi ích lớn (giảm TCT 1.64×–3.01×), nhưng cách tiếp cận toàn diện như SAGA đòi hỏi **full hints + sửa sâu engine KV-cache + trạng thái phức tạp**.
     2. SAGA suy giảm mạnh khi mất thông tin đồ thị (*Partial Information*: -15.6% đến -95.8% TCT) và khi phương sai độ trễ cao ($CV > 2.0$: +24% đến +53% TCT).
     3. SAGA **chưa giải quyết câu hỏi cốt lõi của ta**: ở tầng lập lịch hàng đợi (*queue scheduling*) cho DAG đa nhánh dưới thông tin một phần, **tập feature tối thiểu nào là đủ** và **đưa Uncertainty trực tiếp vào ưu tiên lập lịch (thay vì chỉ vào KV-cache)** mang lại hiệu quả ra sao?
