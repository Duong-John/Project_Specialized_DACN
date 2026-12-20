# Phân tích Paper Nền tảng: AI Agents vs. Agentic AI (Sapkota, Roumeliotis, & Karkee, 2025/2026)

- **Tên bài báo:** *AI Agents vs. Agentic AI: A Conceptual taxonomy, applications and challenges*
- **Tác giả:** Ranjan Sapkota (Cornell University), Konstantinos I. Roumeliotis (University of the Peloponnese), Manoj Karkee (Cornell University).
- **Nơi công bố:** *Information Fusion*, Vol. 126 (2026), 103599, Elsevier (`https://doi.org/10.1016/j.inffus.2025.103599`, bản trực tuyến tháng 08/2025; tiền ấn phẩm `arXiv:2505.10468v5`, 30 trang).
- **Nguồn gốc Local:** [2505.10468v5_AI_Agents_vs_Agentic_AI.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2505.10468v5_AI_Agents_vs_Agentic_AI.pdf)
- **Mục đích khảo sát:** Làm rõ bảng phân loại chuẩn mực giữa **Generative AI**, **AI Agents** và **Agentic AI** trong một tạp chí Q1 có phản biện, qua đó chốt định nghĩa chính xác cho đối tượng **Agent** và **Workflow của Agent** mà đồ án đang nghiên cứu để trích dẫn trực tiếp vào báo cáo.

---

## 1. Khái niệm "AI Agent" và "Agentic AI" trong bài báo là gì?

Đóng góp cốt lõi của Sapkota et al. (2026) là chỉ ra rằng nhiều tài liệu hiện nay hay đánh đồng mọi hệ thống dùng LLM dưới một nhãn chung, nên bài báo thiết lập **3 cấp độ tiến hóa rõ ràng** (Mục 2–3, Tables 1–9, tr. 4–13):

### 1.1. Cấp độ nền: Generative AI (AI tạo sinh — §2.0.3, tr. 6)
- Là tiền đề dựa trên các mô hình nền như LLM hay mô hình ảnh lớn (LIM).
- Cơ chế vận hành tuyến tính, thụ động và không có trạng thái lâu dài: `Prompt -> LLM -> Output` (Table 4, tr. 11).
- **Hạn chế:** Chỉ trả lời khi người dùng nhập yêu cầu, không tự đặt mục tiêu, không tự gọi công cụ hay API bên ngoài và không có vòng lặp phản hồi nhiều bước.

### 1.2. Cấp độ 1: AI Agent (Tác nhân AI đơn lẻ — §2, tr. 4–7 & §3.1.1, tr. 10–12)
- **Định nghĩa (§2, tr. 4):**
  > **AI Agents** là các **thực thể phần mềm tự chủ** (*autonomous software entities*) được thiết kế để thực thi tác vụ hướng mục tiêu trong một môi trường số có giới hạn (*bounded digital environments*). Chúng tiếp nhận đầu vào (có cấu trúc hoặc phi cấu trúc), suy luận trên ngữ cảnh và chủ động khởi tạo hành động để đạt mục tiêu cụ thể.
- **Ba đặc trưng cốt lõi (§2.0.1, Fig. 4, tr. 4–5):**
  1. **Tính tự chủ (*Autonomy*):** vận hành với rất ít hoặc không cần sự can thiệp của con người sau khi khởi chạy.
  2. **Chuyên biệt theo tác vụ (*Task-Specificity*):** tập trung giải quyết một phạm vi tác vụ rõ ràng (như tra cứu dữ liệu, hỗ trợ khách hàng, lập lịch cá nhân, lập trình tự động).
  3. **Tính phản ứng và thích nghi (*Reactivity and Adaptation*):** đáp ứng các đầu vào thay đổi theo thời gian thực từ người dùng, API bên ngoài hoặc trạng thái phần mềm.
- **Cơ chế vận hành cốt lõi (§2.1.2, tr. 6–7 & Table 4, tr. 11):**
  - `Prompt -> Tool Call -> LLM -> Output` (gọi công cụ tích hợp trong vòng lặp tác nhân — *agent loop*).
  - Khi LLM nhận ra tri thức bên trong không đủ, nó phát sinh lời gọi hàm/API (*Tool Invocation*: tìm kiếm web, truy vấn SQL, chạy mã), sau đó nạp kết quả trả về vào cửa sổ ngữ cảnh (*Result Integration*) để suy luận bước tiếp theo. **ReAct** là khung mẫu tiêu biểu của cấp độ này.
- **Bốn mô-đun kiến trúc (§3.1.1, tr. 10–12):**
  1. *Perception* (Tiếp nhận và tiền xử lý đầu vào/ngữ cảnh).
  2. *Knowledge Representation & Reasoning (KRR)* (Suy luận và lập kế hoạch dựa trên LLM).
  3. *Action Selection & Execution* (Chuyển quyết định thành lời gọi công cụ/API và quan sát kết quả).
  4. *Basic Learning & Adaptation* (Thích nghi cơ bản qua bộ đệm ngữ cảnh hoặc vòng phản hồi).

### 1.3. Cấp độ 2: Agentic AI (Hệ thống AI tác nhân đa thực thể — §3, tr. 7–13 & §3.1.2, tr. 12–13)
- **Định nghĩa (§3 & Table 1, tr. 7–9):**
  > **Agentic AI** là bước chuyển từ một tác nhân đơn lẻ sang **hệ thống gồm nhiều tác nhân AI chuyên biệt phối hợp với nhau** (*multi-agent collaboration*), chia sẻ bộ nhớ, giao tiếp động và tự phân rã mục tiêu lớn thành các tác vụ con trong một luồng công việc rộng hơn để đạt mục tiêu chung.
- **Cơ chế vận hành (Table 4 & Table 7, tr. 11):**
  - `Goal -> Agent Orchestration -> Output`, với dòng thông tin đi qua nhiều tác nhân nối tiếp hoặc song song: `Input -> Agent 1 -> Agent 2 -> ... -> Output`.
- **Bốn nâng cấp kiến trúc cốt lõi (§3.1.2, Fig. 8, tr. 12–13):**
  1. **Tập hợp các tác nhân chuyên biệt theo vai trò (*Ensemble of Specialized Agents*):** mỗi tác nhân đảm nhiệm một vai trò hẹp (ví dụ: `planner`, `retriever`, `coder`, `verifier`, `summarizer` như trong *MetaGPT*, *AutoGen*, *ChatDev*).
  2. **Suy luận và lập kế hoạch nâng cao (*Advanced Reasoning & Planning*):** phân rã mục tiêu, lập kế hoạch nhiều bước (ReAct, Chain-of-Thought, Tree-of-Thoughts), tự đánh giá kết quả trung gian và lập kế hoạch lại khi một bước thất bại.
  3. **Bộ nhớ bền vững và ngữ cảnh dùng chung (*Persistent Memory & Shared Context*):** lưu trữ ngữ cảnh xuyên suốt các chặng của luồng công việc (*episodic*, *semantic*, *vector/RAG memory*).
  4. **Tầng điều phối / Tác nhân quản trị (*Orchestration Layers / Meta-Agents*):** quản lý vòng đời các tác nhân con, phân công vai trò và **quản lý các quan hệ phụ thuộc giữa các bước** (ví dụ: *LangGraph*, *AutoGen*, *CrewAI*).

### 1.4. Bảng tóm tắt so sánh 3 cấp độ (rút gọn từ Tables 1, 2, 4, 6, 7, 9 của bài báo)

| Tiêu chí | Generative AI | AI Agent (Đơn lẻ) | Agentic AI (Đa tác nhân) |
| :--- | :--- | :--- | :--- |
| **Chức năng chính** | Sinh nội dung theo prompt | Thực thi một tác vụ cụ thể có dùng công cụ | Điều phối luồng công việc phức tạp nhiều bước |
| **Cơ chế** | `Prompt -> LLM -> Output` | `Prompt -> Tool Call -> LLM -> Output` | `Goal -> Agent Orchestration -> Output` |
| **Kiến trúc** | Một mô hình đơn lẻ | LLM + công cụ/API + vòng lặp cục bộ | Nhiều tác nhân chuyên biệt + bộ nhớ chung + tầng điều phối |
| **Xử lý workflow** | Một bước sinh đơn lẻ | Chuỗi thực thi trong một tác vụ (ví dụ: ReAct) | Phối hợp nhiều bước, phân nhánh, phụ thuộc giữa nhiều tác nhân |
| **Mức độ tự chủ** | Thấp (phụ thuộc prompt) | Trung bình (tự chủ dùng công cụ trong tác vụ hẹp) | Cao (tự phân rã mục tiêu, phân vai, phối hợp toàn quy trình) |

---

## 2. Đối chiếu: Agent trong Đồ án của chúng ta thuộc loại nào và nên định nghĩa ra sao?

So với [agent_analyze_2401.03568v2_Agent_AI.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2401.03568v2_Agent_AI.md) (thiên về robot và đa phương thức), **Sapkota et al. (2026) khớp gần như 100% với đối tượng mà đồ án chúng ta đang nghiên cứu!**

### 2.1. Ánh xạ trực tiếp sang Bộ dữ liệu và Mô hình của Đồ án
Đồ án của chúng ta thực chất **bao phủ cả hai cấp độ sau Generative AI** của Sapkota et al. (2026) dưới một mô hình đồ thị thống nhất:
1. **Nhóm AI Agent đơn lẻ dùng công cụ (Cấp độ 1 — §2.1.2):**
   - Tương ứng trực tiếp với các họ **ReAct** (`react_memoryful`, `react_memoryless` — vòng lặp gọi LLM xen kẽ gọi công cụ) và cây tìm kiếm **LATS** (rẽ nhánh loại trừ OR + chạy lại khi kiểm tra sai) trong Tầng 3 của bộ dữ liệu.
2. **Nhóm Agentic AI đa tác nhân có điều phối (Cấp độ 2 — §3 & §3.1.2):**
   - Tương ứng trực tiếp với các mẫu đa tác nhân trong Tầng 3 (**Helium 5 mẫu**: `map_reduce`, `debate`, `reflection`, `parallel_chains` với các vai trò `planner`, `drafter`, `critic`, `judge`, `aggregator`), cũng như các đồ thị phân nhánh–hội tụ nhiều nút ở Tầng 1 và Tầng 2.

### 2.2. Khoảng cách nghiên cứu giữa bài báo này và Đồ án của chúng ta
- **Sapkota et al. (2026)** phân tích ở **tầng khái niệm và kiến trúc phần mềm** (ứng dụng, giao tiếp giữa các agent, hạn chế như ảo giác, lan truyền lỗi, điều phối). Bài báo có nhắc tới *nghẽn cổ chai điều phối* (*coordination bottlenecks*, §7, tr. 25) và *chi phí độ trễ* nhưng **không đi vào bài toán lập lịch hàng đợi suy luận LLM trên hạ tầng GPU**.
- **Đồ án của chúng ta** đứng ngay tại **giao diện giữa tầng điều phối Agentic AI và tầng phục vụ LLM trên hạ tầng tính toán hiệu năng cao (HPC/GPU)**: khi hàng chục đến hàng trăm workflow (cả AI Agent đơn lẻ lẫn Agentic AI đa tác nhân) cùng gửi các lời gọi LLM vào chung một động cơ phục vụ trên GPU, thứ tự chọn yêu cầu từ hàng đợi sẽ quyết định trực tiếp **thời gian hoàn thành toàn bộ workflow (WCT)**.

---

## 3. Đề xuất Định nghĩa Chuẩn để đưa vào Báo cáo Đồ án (Chương 1 / Chương 2)

Từ hai bài khảo sát nền tảng ([2401.03568v2](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2401.03568v2_Agent_AI.pdf) và [2505.10468v5](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2505.10468v5_AI_Agents_vs_Agentic_AI.pdf)), bạn có thể chốt định nghĩa cho báo cáo một cách rành mạch, chính danh và khó bị Hội đồng bắt bẻ như sau:

1. **Định nghĩa Tác nhân AI (*AI Agent*):**
   > Trong phạm vi đồ án, một **tác nhân AI** (*AI Agent*) là một thực thể phần mềm tự chủ lấy mô hình ngôn ngữ lớn (LLM) làm động cơ suy luận trung tâm, có khả năng tiếp nhận mục tiêu của người dùng, tự chia nhỏ thành nhiều bước xử lý, chủ động gọi công cụ bên ngoài (như tìm kiếm, truy vấn dữ liệu, chạy và kiểm tra mã nguồn) và điều chỉnh bước tiếp theo dựa trên kết quả phản hồi từ môi trường (Sapkota et al., 2026; Durante et al., 2024, Mục 6.6.1). Khác với AI tạo sinh truyền thống chỉ trả lời thụ động một lượt (`Prompt -> LLM -> Output`), tác nhân AI vận hành qua nhiều lượt gọi LLM đan xen với công cụ ngoài.
2. **Định nghĩa Hệ thống AI tác nhân (*Agentic AI*) và Workflow của tác nhân trong đề tài:**
   > Khi một yêu cầu phức tạp cần nhiều tác nhân chuyên biệt theo vai trò cùng phối hợp (ví dụ: tác nhân lập kế hoạch `planner`, tác nhân lập trình `coder`, tác nhân kiểm định `verifier` và tác nhân tổng hợp `aggregator`), hệ thống chuyển sang mô hình **AI tác nhân** (*Agentic AI*) có tầng điều phối quản lý các quan hệ phụ thuộc giữa các bước (Sapkota et al., 2026, Mục 3). Trong đề tài này, cả hai dạng — từ vòng lặp nhiều bước của một tác nhân đơn lẻ (như ReAct) đến quy trình phối hợp nhiều tác nhân chuyên biệt (như các mẫu của Helium hay cây tìm kiếm LATS) — đều được biểu diễn thống nhất dưới dạng **workflow đồ thị có hướng (DG)**, trong đó mỗi nút là một lời gọi suy luận LLM và mỗi cạnh thể hiện quan hệ phụ thuộc dữ liệu có thể kèm lời gọi công cụ hoặc rẽ nhánh điều kiện.

> [!TIP]
> **Gợi ý vị trí trích dẫn trong báo cáo LaTeX sau này:**
> - **Chương 1 (Giới thiệu) & Chương 2 (Cơ sở lý thuyết, đầu Mục 2.1):** Dùng **Sapkota et al. (2026)** làm nguồn chính để định nghĩa `AI Agent` vs. `Agentic AI` (rõ sự khác biệt với Generative AI một lượt), và trích kèm **Durante et al. (2024)** ở ý chuyển dịch sang tác nhân tương tác dùng LLM + công cụ + phản hồi (§1.1, §6.6.1).
> - Khi đưa vào tệp `.bib` sau này, lưu ý trích đúng thông tin tạp chí chính thức của bài 2: *Information Fusion*, Vol. 126, 2026, 103599, DOI `10.1016/j.inffus.2025.103599` (uy tín hơn trích bản arXiv).
