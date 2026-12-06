# Phân tích Thesis và Định hướng Research
## Minimal Sufficient Workflow State + Adaptive Scheduling under Partial Information

*Tài liệu định hướng nghiên cứu – bản làm việc*

---

## 1. Executive Summary

Thesis ban đầu tập trung vào một vấn đề cốt lõi: AI agent xử lý một user request bằng nhiều LLM inference requests có quan hệ phụ thuộc, nhưng cơ chế serving/scheduling truyền thống thường ra quyết định ở mức request hoặc trạng thái tức thời của hệ thống. Điều này có thể tối ưu latency của từng request nhưng chưa chắc tối ưu thời gian hoàn thành toàn bộ workflow (Workflow Completion Time – WCT).

Sau khi đối chiếu với các hướng nghiên cứu gần đây, kết luận quan trọng là “workflow-aware scheduling” đơn thuần không còn đủ mới. Các công trình như SAGA, Helium, HexAGenT và TOPAS đã nghiên cứu trực tiếp workflow-aware serving/scheduling, trong khi nhiều công trình khác đã kết hợp workflow với KV-cache hoặc P/D disaggregation. Vì vậy, hướng được chốt là nghiên cứu giá trị của workflow information: scheduler cần bao nhiêu thông tin để đạt phần lớn lợi ích của full workflow awareness, và phải ra quyết định thế nào khi workflow chưa được biết đầy đủ.

Định hướng đề xuất: **Minimal Sufficient Workflow State + Adaptive Scheduling under Partial Information**. Đây là refinement của thesis ban đầu, không thay đổi bài toán cốt lõi: vẫn tối ưu end-to-end workflow completion trên hệ thống LLM serving/GPU. Điểm mới nằm ở việc nghiên cứu information sufficiency, partial observability và adaptive scheduling.

---

## 2. Thesis ban đầu

### 2.1. Bối cảnh

AI agent không nhất thiết hoàn thành một tác vụ bằng một lần gọi LLM. Một tác vụ có thể gồm planning, LLM inference, tool call, kiểm tra kết quả, retry và các bước follow-up. Vì vậy một user request có thể tạo ra một workflow gồm nhiều inference requests.

Mô hình khái niệm:

`User request → Agent → Workflow/DAG → nhiều inference requests → GPU/LLM serving → kết quả cuối`

### 2.2. Vấn đề nghiên cứu

Các request trong cùng workflow không có vai trò giống nhau. Một request có thể nằm trên critical path, một request khác có thể mở khóa nhiều request downstream, trong khi một request khác chỉ thuộc một nhánh ít ảnh hưởng đến thời điểm hoàn thành cuối cùng.

Nếu scheduler chỉ dựa trên queue length, arrival time, request size, waiting time hoặc GPU utilization, scheduler có thể chọn một request đang “dễ chạy” nhưng không phải request có lợi nhất cho việc hoàn thành workflow.

### 2.3. Mục tiêu ban đầu

- Mô hình hóa agent workflow như một tập inference requests có dependency.
- Nghiên cứu tác động của workflow structure đến scheduling.
- Thiết kế scheduler có khả năng ưu tiên request dựa trên ảnh hưởng của nó tới workflow.
- Tối ưu end-to-end Workflow Completion Time thay vì chỉ request latency.
- Đánh giá trên nhiều workload, mức tải và số lượng GPU.

### 2.4. Mô hình workflow

Các dạng nên có trong workload:

- **Linear:** A → B → C → D.
- **Fork-Join:** A → {B, C, D} → E.
- **Diamond:** A → {B, C} → D.
- **Dynamic workflow:** nhánh tiếp theo chỉ được xác định sau khi request hiện tại hoàn thành.
- **Retry/tool-dependent workflow:** workflow có thể phát sinh thêm bước dựa trên kết quả runtime.

---

## 3. Research Gap

Các công trình gần đây cho thấy khoảng trống không còn nằm ở câu hỏi “có nên workflow-aware hay không”, mà chuyển sang “workflow information nào có giá trị, có thể quan sát được khi nào, và scheduler phải thích nghi ra sao khi information không đầy đủ”.

| Hướng/công trình | Đã giải quyết | Điểm còn mở | Liên hệ thesis |
| :--- | :--- | :--- | :--- |
| **SAGA** | Workflow-atomic scheduling, workflow graph, affinity, fairness. | Chi phí/thông tin workflow và quyết định khi information chưa đầy đủ chưa phải trọng tâm chính. | Cho thấy workflow-aware scheduling là hướng đúng nhưng quá rộng để làm novelty chính. |
| **Helium** | Workflow-aware serving, query-plan view, proactive/cache-aware scheduling. | Trade-off giữa lượng workflow information và chi phí scheduling còn có thể nghiên cứu. | Hỗ trợ lập luận rằng workflow state có giá trị nhưng cần chọn lọc. |
| **HexAGenT** | Workflow + heterogeneous serving + P/D + dynamic revelation. | Phạm vi rất rộng; minimal information và information sufficiency không phải trung tâm. | Mở ra hướng đơn giản hơn, không phụ thuộc P/D. |
| **TOPAS** | Workflow progress, longest remaining path, prefix reuse, preemption. | Tập trung mạnh vào prefix/KV state; chưa trả lời tổng quát feature nào là đủ cho scheduling. | Cảnh báo rằng critical-path-only hoặc workflow+KV không còn đủ mới. |
| **KVFlow / Continuum / PBKV / CacheScout** | Workflow-aware KV management, TTL, prediction và online execution learning. | Prediction chủ yếu phục vụ KV management hơn là lựa chọn scheduling state tối thiểu. | Có thể tách “prediction for cache” khỏi “prediction for scheduling”. |
| **FATE** | Future-state-aware scheduling cho heterogeneous LLM workflows. | Future-state preservation đã được khai thác; cần tránh lặp lại bằng một scheduler full-state tương tự. | Củng cố việc nghiên cứu information sufficiency và partial observation. |

### 3.1. Research gap chính

- Workflow-aware scheduling đã trở thành một hướng nghiên cứu rõ ràng, vì vậy novelty không nên chỉ là “thêm workflow information vào priority score”.
- Full workflow state có thể đắt để duy trì, truyền tải, phân tích hoặc dự đoán.
- Agent workflow có thể được tiết lộ dần; scheduler không phải lúc nào cũng biết full DAG tại thời điểm request đầu tiên.
- Thông tin workflow có giá trị không đồng đều: một số feature có thể đóng góp lớn, số khác chỉ tạo overhead.
- Cần nghiên cứu trade-off giữa scheduling quality và information/scheduler overhead.

---

## 4. Hướng nghiên cứu được chốt

**Minimal Sufficient Workflow State + Adaptive Scheduling under Partial Information**

Câu hỏi trung tâm: *“Một scheduler cần tối thiểu những thông tin nào về workflow để đạt phần lớn lợi ích của workflow-aware scheduling, và làm thế nào để scheduler thích nghi khi workflow state được tiết lộ dần hoặc không chắc chắn?”*

### 4.1. Minimal Sufficient Workflow State

Không nên định nghĩa minimal theo nghĩa đơn giản là có ít feature nhất. Khái niệm thực dụng hơn là **near-minimal sufficient state**: một tập feature có thể đạt gần hiệu năng của full workflow state nhưng giảm đáng kể complexity và scheduler overhead.

| Feature | Ý nghĩa | Vai trò |
| :--- | :--- | :--- |
| Dependency / readiness | Request đã đủ dependency để chạy chưa? | Cơ bản |
| Criticality | Request ảnh hưởng thế nào đến critical path? | Cao |
| Downstream impact | Hoàn thành request này mở khóa bao nhiêu công việc? | Cao |
| Workflow progress | Workflow đã hoàn thành bao nhiêu phần? | Cao |
| Remaining work | Còn bao nhiêu work/estimated time? | Cao |
| Waiting time | Request đã chờ bao lâu? | Chống starvation |
| Uncertainty | Mức không chắc chắn về các bước tương lai? | Trọng tâm hướng mới |
| Cache/KV state | Có locality hoặc reuse quan trọng không? | Tùy scope |

### 4.2. Partial Information

Thay vì giả định full DAG có sẵn tại $t=0$, scheduler quan sát một workflow state $S_t$ và cập nhật nó khi các request hoàn thành hoặc khi agent phát sinh thông tin mới.

Mô hình:

`S_t → scheduling decision → execute request → observe new information → S_(t+1) → reschedule`

### 4.3. Adaptive Scheduling

Scheduler không dùng một priority cố định cho mọi tình huống. Score có thể phụ thuộc vào tải hệ thống, mức uncertainty, workflow progress và remaining work.

Ví dụ khung điểm:

$$\text{Score}(r, t) = \alpha C(r, t) + \beta D(r, t) + \gamma P(r, t) + \delta R(r, t) + \varepsilon W(r, t) + \zeta U(r, t)$$

Trong đó $C$ = criticality, $D$ = downstream impact, $P$ = progress, $R$ = remaining work, $W$ = waiting time, $U$ = uncertainty/risk. Các trọng số có thể thay đổi theo system load hoặc mục tiêu SLO.

---

## 5. Research Questions

- **RQ1:** Workflow features nào có ảnh hưởng lớn nhất đến end-to-end Workflow Completion Time?
- **RQ2:** Full workflow information có thực sự cần thiết để đạt hiệu năng scheduling tốt không?
- **RQ3:** Một tập feature nhỏ có thể đạt bao nhiêu phần lợi ích của full workflow state?
- **RQ4:** Hiệu năng scheduler thay đổi thế nào khi workflow information chỉ được tiết lộ một phần hoặc dần dần?
- **RQ5:** Adaptive scheduling có giúp giảm tác động của uncertainty và workload variation không?
- **RQ6:** Trade-off giữa scheduling quality và scheduler/information overhead nằm ở đâu?

---

## 6. Hypotheses

- **H1:** Workflow-level features có khả năng giải thích WCT tốt hơn các request-level features đơn thuần trong workload có dependency rõ.
- **H2:** Không phải toàn bộ workflow state đều cần thiết; một subset nhỏ có thể đạt phần lớn lợi ích của full-state scheduler.
- **H3:** Khi workflow information bị thiếu hoặc được reveal dần, scheduler thích nghi có thể duy trì hiệu năng tốt hơn scheduler dùng state tĩnh.
- **H4:** Under high load hoặc dynamic branching, lợi ích của uncertainty-aware/adaptive scheduling sẽ rõ hơn.
- **H5:** Có tồn tại trade-off giữa lượng information sử dụng và scheduler overhead; full information không nhất thiết là điểm tối ưu.

---

## 7. Proposed Research Methodology

### 7.1. Phase A – Characterization

Tạo workflow workload với nhiều cấu trúc; ghi lại workflow state, scheduling decisions và WCT. Phân tích tương quan/đóng góp của từng feature.

### 7.2. Phase B – Feature Ablation

So sánh request-only, full-state và các subset feature. Đo WCT, P95/P99, throughput và scheduler overhead.

### 7.3. Phase C – Partial Information

Cho workflow được reveal theo thời gian: full DAG, partial DAG, frontier-only, hoặc dynamic branch revelation. Đánh giá degradation.

### 7.4. Phase D – Adaptive Scheduler

Thiết kế scheduler cập nhật score/state khi có information mới; có thể điều chỉnh trọng số theo load và uncertainty.

### 7.5. Phase E – Real Serving

Sau khi simulator chứng minh hiệu quả, triển khai prototype external scheduler/router trước các LLM serving instances như vLLM. P/D disaggregation là extension, không phải prerequisite.

---

## 8. Baselines và Metrics

### 8.1. Baseline là gì?

Baseline là phương pháp chuẩn dùng làm mốc so sánh với phương pháp được đề xuất. Trong thesis này, baseline trả lời câu hỏi: *“Nếu không dùng Adaptive Minimal-State Scheduler của chúng ta thì hệ thống sẽ quyết định request nào được chạy trước như thế nào?”* Baseline không phải contribution mới; nó là đối chứng để chứng minh lợi ích thực sự của phương pháp đề xuất.

Một baseline tốt phải có thông tin đầu vào rõ ràng, có thể tái hiện trong cùng simulator/cluster model, dùng cùng workload và điều kiện hệ thống, và được đánh giá bằng cùng metrics. Nếu baseline quá yếu, kết quả sẽ kém thuyết phục.

### 8.2. Vì sao cần nhiều baseline?

Mỗi baseline trả lời một câu hỏi khác nhau. FIFO cho biết lợi ích của bất kỳ chiến lược thông minh nào so với thứ tự đến. SJF kiểm tra liệu chỉ cần thông tin của từng request đã đủ hay chưa. Workflow heuristic kiểm tra lợi ích của một lượng workflow information đơn giản. Full-State Scheduler là mốc “giàu thông tin”, dùng để kiểm tra giả thuyết Minimal Sufficient Workflow State: một tập feature nhỏ có thể đạt hiệu năng gần full-state nhưng với overhead thấp hơn hay không.

### 8.3. Bộ baseline đề xuất

- **Baseline 1 — FIFO/FCFS (request-level):** chạy request theo thứ tự đến hàng đợi. Đây là baseline cơ bản nhất.
- **Baseline 2 — SJF / Shortest Estimated Work (request-level):** ưu tiên request có thời gian thực thi ước lượng ngắn hơn. Không xét request đó quan trọng thế nào đối với toàn bộ workflow.
- **Baseline 3 — Request-level Priority:** priority dựa trên thuộc tính request như waiting time, estimated execution time hoặc deadline/SLO. Đại diện cho policy không hiểu cấu trúc DAG.
- **Baseline 4 — Workflow Heuristic / Critical-path:** được phép biết một phần workflow information, ví dụ request có nằm trên critical path hay mở khóa nhiều downstream tasks. Đây là baseline workflow-aware đơn giản và mạnh hơn FIFO/SJF.
- **Baseline 5 — Full-State Scheduler (upper-information reference):** được cung cấp toàn bộ workflow state có thể quan sát: dependency/readiness, criticality, downstream impact, workflow progress, remaining work, waiting time và uncertainty; cache state chỉ thêm nếu scope nghiên cứu cần. Đây không phải “optimal scheduler”, mà là reference point có information richness cao.
- **Proposed — Minimal Sufficient + Adaptive Scheduler:** chỉ dùng tập feature nhỏ được chọn qua characterization/ablation, đồng thời cập nhật state và priority khi workflow chạy hoặc khi thông tin mới được reveal. Đây là phương pháp cần chứng minh.

### 8.4. Minh họa

Giả sử có Workflow A: A1 → A2 → A3 → A4 và Workflow B: B1 → B2. Tại một thời điểm A2 và B1 đều ready.

- FIFO có thể chọn request đến trước.
- SJF chọn request có estimated execution time ngắn hơn.
- Critical-path heuristic ưu tiên request ảnh hưởng đến đường găng.
- Full-State xét đồng thời criticality, downstream impact, progress, remaining work và uncertainty.
- Proposed chỉ giữ các feature cần thiết và điều chỉnh trọng số theo trạng thái hệ thống.

Cùng một queue có thể dẫn tới các quyết định khác nhau vì mỗi scheduler “nhìn thấy” một lượng information khác nhau. Đây là nền tảng của nghiên cứu Minimal Sufficient Workflow State.

### 8.5. Baseline dùng để kiểm chứng claim nào?

- **Claim A — Workflow information có giá trị không?** → So sánh FIFO/SJF/Request-level với Workflow Heuristic và Proposed.
- **Claim B — Có cần toàn bộ workflow state không?** → So sánh Full-State với Proposed và các subset feature.
- **Claim C — Một state nhỏ có thể gần full-state không?** → So sánh WCT/P95/P99 của Proposed với Full-State, đồng thời đo scheduler overhead.
- **Claim D — Partial information có làm scheduler suy giảm không?** → Chạy cùng policy dưới Full DAG, Partial DAG và Frontier-only information.
- **Claim E — Adaptive scheduling có lợi trong workflow động không?** → So sánh Proposed Adaptive với phiên bản Static-Weight dùng cùng feature nhưng trọng số cố định.

### 8.6. Thiết kế baseline để đảm bảo công bằng

Tất cả baseline và Proposed phải dùng cùng workflow traces, request execution-time distributions, số GPU, arrival rate/concurrency và stopping condition. Chỉ thay đổi scheduling policy hoặc lượng workflow information được phép quan sát. Khi cần estimated execution time, mọi phương pháp phải dùng cùng cơ chế estimation; không được cho Proposed biết thông tin mà baseline không thể có trong cùng experimental setting.

Không cần tự xây lại toàn bộ SAGA/TOPAS/FATE để gọi chúng là baseline. Với Major Project, có thể dùng các policy rõ ràng và reproducible; nếu đủ nguồn lực, thêm một recent workflow-aware method làm external/literature baseline. Khi viết paper, phải nói rõ phương pháp nào được reproduce và phương pháp nào chỉ dùng làm conceptual reference.

### 8.7. Kết quả kỳ vọng

Research story mong muốn là: `Request-level baselines < Workflow heuristic < Full-State reference ≈ Proposed Minimal-State`, trong khi Proposed có scheduler overhead thấp hơn Full-State và giữ được lợi ích khi workflow information được reveal dần. Đây là hypothesis cần kiểm chứng, không phải kết luận được giả định trước.

| Baseline | Mục đích | Vai trò |
| :--- | :--- | :--- |
| FIFO/FCFS | Request arrival order | Baseline cơ bản |
| SJF / shortest estimated work | Request-level heuristic | Kiểm tra lợi ích của request-level information |
| Priority / critical-path heuristic | Workflow-aware heuristic | Baseline workflow |
| Full-state scheduler | Dùng nhiều workflow features | Upper-information baseline |
| Proposed adaptive scheduler | Minimal + partial-information + adaptive | Phương pháp đề xuất |

**Metrics:**

- Mean WCT
- P95/P99 WCT
- Workflow throughput
- GPU utilization
- Request queueing delay
- Scheduler decision overhead
- Fairness/starvation
- Nếu mở rộng KV: KV hit rate / transfer/recompute overhead

---

## 9. Experimental Matrix

- **Workflow structure:** linear / fork-join / diamond / dynamic branch / retry.
- **Information level:** request-only / minimal state / partial state / full state.
- **System load:** low / medium / high.
- **GPU count:** 1 / 2 / 4 / 8+ nếu khả thi.
- **Workflow depth và fan-out.**
- **Arrival rate và concurrency.**
- **Uncertainty level:** thấp → cao.
- **Scheduler:** FIFO / request-level / workflow heuristic / proposed adaptive.

---

## 10. Architecture đề xuất

`Agent Workload → Workflow State Extractor → Feature Selection/Minimal State → Adaptive Scheduler → GPU/LLM Serving → Metrics`

Hai tầng triển khai:

- **Tầng 1:** Discrete-event simulator để khám phá không gian workload và chứng minh thuật toán.
- **Tầng 2:** External scheduler/router → nhiều LLM serving instances → GPU cluster để kiểm chứng thực tế.

---

## 11. Expected Contributions

1. Một characterization có hệ thống về giá trị của workflow information đối với agentic LLM scheduling.
2. Một phương pháp xác định near-minimal sufficient workflow state thông qua feature ablation và performance/overhead trade-off.
3. Một adaptive scheduler hoạt động dưới partial/uncertain workflow information.
4. Một đánh giá end-to-end trên nhiều workflow structures và mức tải, với simulator và prototype serving nếu đủ thời gian.

---

## 12. Phạm vi và những gì không nên làm ngay

- Không bắt đầu bằng việc sửa sâu vLLM scheduler.
- Không bắt buộc P/D disaggregation.
- Không lấy KV-cache optimization làm contribution chính; chỉ đưa vào nếu cần kiểm soát một confounder hoặc extension.
- Không cố chứng minh một bộ feature là tối thiểu tuyệt đối về mặt toán học ngay từ đầu.
- Không biến thesis thành bài toán resource allocation toàn cluster quá rộng; trọng tâm vẫn là `information → scheduling decision → workflow completion`.

---

## 13. Lộ trình thực hiện

| Giai đoạn | Nội dung |
| :--- | :--- |
| Giai đoạn 1 | Formalize workflow/request/state; xây simulator. |
| Giai đoạn 2 | Implement FIFO, SJF và workflow heuristics; establish baseline. |
| Giai đoạn 3 | Feature characterization + ablation; xác định candidate minimal state. |
| Giai đoạn 4 | Implement partial-information model và adaptive scheduler. |
| Giai đoạn 5 | Stress test theo load, workflow structure, uncertainty. |
| Giai đoạn 6 | Prototype external scheduler với vLLM nếu nguồn lực cho phép. |
| Giai đoạn 7 | Viết paper/thesis: problem → gap → characterization → algorithm → evaluation. |

---

## 14. Kết luận chốt hướng

Hướng **Minimal Sufficient Workflow State + Adaptive Scheduling under Partial Information** phù hợp trực tiếp với thesis ban đầu vì vẫn giải quyết cùng một mục tiêu: tối ưu end-to-end completion của AI-agent workflows thay vì chỉ tối ưu từng inference request. Sự thay đổi nằm ở research question: thay vì chỉ hỏi *“workflow-aware scheduling có tốt hơn request-level scheduling không?”*, thesis hỏi sâu hơn *“scheduler cần biết workflow đến mức nào và làm sao ra quyết định tốt khi information không đầy đủ?”*

Nếu thực nghiệm cho thấy một state nhỏ đạt gần hiệu năng full-state nhưng có overhead thấp hơn, đồng thời adaptive scheduler giữ được lợi ích khi workflow được reveal dần, thesis sẽ có một research story rõ: `characterization → information sufficiency → partial observability → adaptive scheduling → end-to-end evaluation`.

---

## 15. Tài liệu tham khảo chính

- Guo, D., Wu, J., & Yiu, S.-M. (2026). SAGA: Workflow-Atomic Scheduling for AI Agent Inference on GPU Clusters. arXiv:2605.00528.
- Wadlom, N., Shen, J., & Lu, Y. (2026). Efficient LLM Serving for Agentic Workflows: A Data Systems Perspective. arXiv:2603.16104.
- Peng, Y. et al. (2026). HexAGenT: Efficient Agentic LLM Serving via Workflow- and Heterogeneity-Aware Scheduling. arXiv:2605.16637.
- Ni, H. et al. (2026). TOPAS: Workflow-Aware Prefix-State Scheduling for Multi-Agent LLM Serving. arXiv:2608.25523.
- Huang, Z. et al. (2026). FATE: Future-State-Aware Scheduling for Heterogeneous LLM Workflows. arXiv:2605.07238.
- Pan, Z. et al. (2025). KVFlow: Efficient Prefix Caching for Accelerating LLM-Based Multi-Agent Workflows. NeurIPS 2025.
- Li, H. et al. (2025/2026). Continuum: Efficient and Robust Multi-Turn LLM Agent Scheduling with KV Cache Time-to-Live. arXiv:2511.02230.
