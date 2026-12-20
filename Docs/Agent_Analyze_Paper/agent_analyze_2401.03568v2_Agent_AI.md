# Phân tích Paper Nền tảng: Agent AI — Surveying the Horizons of Multimodal Interaction (Durante et al., 2024)

- **Tên bài báo:** *Agent AI: Surveying the Horizons of Multimodal Interaction*
- **Tác giả:** Zane Durante, Qiuyuan Huang, Naoki Wake, Ran Gong, Jae Sung Park, Bidipta Sarkar, Rohan Taori, Yusuke Noda, Demetri Terzopoulos, Yejin Choi, Katsushi Ikeuchi, Hoi Vo, Li Fei-Fei, Jianfeng Gao (Stanford University, Microsoft Research Redmond, UCLA, University of Washington, Microsoft Gaming).
- **Nơi công bố:** `arXiv:2401.03568v2 [cs.AI]`, 25/01/2024 (80 trang).
- **Nguồn gốc Local:** [2401.03568v2_Agent_AI.pdf](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Paper/2401.03568v2_Agent_AI.pdf)
- **Mục đích khảo sát:** Làm rõ định nghĩa khái niệm **Agent / Agent AI** trong bài báo, đánh giá mức độ phù hợp khi trích dẫn làm cơ sở lý thuyết cho khái niệm "tác nhân AI" trong báo cáo đồ án, và đối chiếu trực tiếp với đối tượng **Agent** mà đồ án đang nghiên cứu.

---

## 1. Khái niệm "Agent / Agent AI" trong bài báo là gì?

### 1.1. Định nghĩa trung tâm và nguồn gốc lịch sử
- **Nguồn gốc lịch sử (§1.1, tr. 5):** Bài báo truy ngược khái niệm AI ban đầu từ Hội nghị Dartmouth (1956), nơi hệ thống AI được định nghĩa là các thực thể nhân tạo có khả năng *thu thập thông tin từ môi trường và tương tác với môi trường theo cách hữu ích*. Tác giả nhấn mạnh bước chuyển lớn nhờ các mô hình nền (LLM và VLM): chuyển từ việc xây dựng mô hình AI cho các **tác vụ thụ động, cấu trúc cố định** (*passive, structured tasks* như phân loại hay dịch từng câu rời rạc) sang các hệ thống đóng **vai trò tác nhân năng động** (*dynamic, agentic roles*) biết lập kế hoạch nhiều bước và ra quyết định trong môi trường phức tạp.
- **Định nghĩa nguyên gốc của "Agent AI" (Abstract, tr. 2):**
  > *"Agent AI" là một lớp các hệ thống tương tác có khả năng tiếp nhận các kích thích thị giác, đầu vào ngôn ngữ và các dữ liệu gắn với môi trường khác, từ đó tạo ra những hành động hiện thân có ý nghĩa (*meaningful embodied actions*).*
- **Định nghĩa "Multimodal Agent AI" (§1.3, tr. 6):** Một họ hệ thống sinh ra các hành động hiệu quả trong một môi trường xác định dựa trên việc hiểu đầu vào cảm nhận đa phương thức (ngôn ngữ, hình ảnh, âm thanh, trạng thái môi trường).

### 1.2. Kiến trúc 5 mô-đun cốt lõi của một Agent (§3, Fig. 5, tr. 15 & §4.2.1, tr. 19)
Bài báo đề xuất một khung kiến trúc tổng quát (minh họa qua hệ thống *MindAgent*) gồm **5 mô-đun chính**:
1. **Cảm nhận môi trường và lập kế hoạch (*Environment & Perception with task-planning*):** tiếp nhận trạng thái môi trường, hiểu yêu cầu và chia nhỏ mục tiêu thành kế hoạch hành động.
2. **Học của tác nhân (*Agent Learning*):** cải thiện hành vi qua học tăng cường (RL), học bắt chước (Imitation Learning) hoặc học theo ngữ cảnh (*in-context learning* qua prompt).
3. **Bộ nhớ (*Memory*):** mã hóa, lưu trữ và truy xuất tri thức hoặc lịch sử tương tác để phục vụ các bước ra quyết định sau.
4. **Hành động (*Agent Action*):** dự đoán và thực thi hành động kế tiếp trong không gian hành động (ví dụ: điều khiển robot, thao tác trong game, hoặc gọi công cụ/API thông qua *agent tokens* — §3.2, tr. 15).
5. **Nhận thức (*Cognition*):** suy luận logic, tích hợp tri thức nền và thích nghi với phản hồi từ môi trường.

### 1.3. Phân loại Agent và điểm giao trực tiếp với LLM Agent (§5, tr. 20–24 & §6.6, tr. 45–46)
Bài báo chia Agent AI thành nhiều nhóm: *Embodied Agents* (gồm *Action Agents* thực thi hành động trong game/robot và *Interactive Agents* tương tác thông tin/hội thoại với người dùng), *Simulation Agents*, *Generative Agents*, *Knowledge & Logical Inference Agents* (kết hợp tri thức ngầm trong trọng số LLM với tri thức tường minh từ CSDL ngoài — §5.5.1, tr. 23), và **`LLMs and VLMs Agents`** (§5.6, tr. 24).

Riêng phần **§6.6.1 (`LLM Agent`, tr. 45)** — phần gần nhất với lĩnh vực của đồ án — bài báo chỉ ra **3 đặc trưng vận hành cốt lõi của một tác nhân dùng LLM**:
1. **Dùng công cụ và truy vấn nguồn tri thức ngoài (*Tool use and querying from knowledge bases*):** tích hợp tìm kiếm web, cơ sở dữ liệu hoặc các công cụ bên ngoài vào quá trình suy luận (ví dụ: *Toolformer*).
2. **Suy luận và lập kế hoạch nhiều bước (*Improved agent reasoning and planning*):** hiểu chỉ dẫn phức tạp, phân rã thành chuỗi bước con, tự phản tư sau thất bại như **ReAct** (Yao et al., 2023a) hoặc tìm kiếm trên cây suy nghĩ như **Tree-of-Thoughts** (Yao et al., 2023b).
3. **Tích hợp phản hồi từ hệ thống và con người (*Incorporating system and human feedback*):** nhận tín hiệu kiểm tra kết quả từ môi trường thực thi (ví dụ lỗi chạy mã) hoặc tương tác nhiều tác nhân như **AutoGen** (Wu et al., 2023) để sửa sai và điều chỉnh kế hoạch.

### 1.4. Liên hệ nhỏ với bài toán tối ưu thực thi (§4.1.5, tr. 18–19)
Trong §4.1.5 (*Optimization in the Agent System*), bài báo chia tối ưu hệ thống Agent thành hai chiều:
- **Tối ưu không gian (*Spatial optimization*):** phân bổ tài nguyên và phối hợp giữa nhiều thực thể chạy song song.
- **Tối ưu thời gian (*Temporal optimization*):** lập lịch tác vụ, sắp xếp trình tự thực thi và tối ưu dòng thời gian (*task scheduling, sequencing, and timeline efficiency*). Đây là điểm chạm khái niệm gần với bài toán lập lịch của đề tài, dù bài báo mới nhắc ở mức lập kế hoạch tác vụ (như ReAct, LLM-DP) chứ chưa đi xuống tầng hàng đợi GPU của động cơ phục vụ LLM.

---

## 2. Đối chiếu: Agent trong bài báo này so với Agent trong Đồ án của chúng ta

| Khía cạnh | Agent AI trong Durante et al. (2024) | Agent trong Đồ án của chúng ta |
| :--- | :--- | :--- |
| **Phạm vi trọng tâm** | Rất rộng, thiên mạnh về **tác nhân hiện thân đa phương thức** (*embodied multimodal agents* trong game 3D, robot, VR/AR/MR, y tế). | Tập trung vào **tác nhân phần mềm dựa trên LLM thuần văn bản/mã kết hợp công cụ** (*software/LLM-based agents* và hệ thống đa tác nhân). |
| **Góc nhìn nghiên cứu** | **Tầng mô hình & ứng dụng:** làm sao huấn luyện, nối VLM/LLM, dùng bộ nhớ để agent hành động chính xác trong môi trường. | **Tầng hệ thống & lập lịch HPC:** coi mỗi bước suy luận của agent là một yêu cầu LLM gửi tới GPU, tập trung xếp thứ tự hàng đợi để giảm thời gian hoàn thành toàn bộ workflow (WCT). |
| **Điểm tương đồng cốt lõi** | Bước chuyển từ AI thụ động sang tác nhân chủ động (§1.1); 3 đặc trưng của **LLM Agent** gồm dùng công cụ, lập kế hoạch đa bước (ReAct, tìm kiếm cây) và phản hồi/sửa sai (§6.6.1); phân rã tác vụ (§5.6). | Khớp trực tiếp với 4 mẫu thực thi của đồ án: chuỗi lặp ReAct, phân nhánh–hội tụ nhiều tác nhân (Planner–Worker–Aggregator), cây tìm kiếm rẽ nhánh OR (LATS) và chạy lại khi kiểm tra thất bại (`retry`). |
| **Điểm khác biệt** | Có xử lý đầu vào hình ảnh/video, điều khiển cánh tay robot vật lý, huấn luyện lại trọng số (*Agent Transformer*). | Không xử lý đa phương thức hình ảnh/video, không huấn luyện lại LLM; làm việc trực tiếp trên đồ thị phụ thuộc (DG) của các bước gọi LLM và độ trễ công cụ bên ngoài. |

---

## 3. Nhận xét & Khuyến nghị khi trích dẫn vào Báo cáo Đồ án

> [!WARNING]
> **Phản biện xây dựng — Không nên chép nguyên văn định nghĩa ở Abstract của bài này làm định nghĩa chính cho đề tài:**
> Định nghĩa ở Abstract (tr. 2) nhấn mạnh *"visual stimuli"* và *"meaningful embodied actions"* (hành động hiện thân trong môi trường vật lý/ảo 3D). Nếu bê nguyên định nghĩa này vào Chương 1 hoặc Chương 2 của đồ án trong khi toàn bộ thí nghiệm của ta chạy trên **Meta-Llama-3-8B** (mô hình ngôn ngữ thuần văn bản, không có thị giác hay robot), Hội đồng rất dễ bắt bẻ là *"định nghĩa một đằng, làm thực nghiệm một nẻo"*.

**Cách dùng nguồn này chuẩn xác và đắt giá nhất trong báo cáo:**
1. Dùng Durante et al. (2024) làm **nguồn bối cảnh rộng và uy tín học thuật cao** (nhóm Stanford & Microsoft Research) để trích dẫn:
   - Sự chuyển dịch từ mô hình AI thụ động từng lượt sang **tác nhân AI tương tác có lập kế hoạch nhiều bước** (§1.1, tr. 5).
   - Ba đặc trưng thực thi của **LLM Agent** gồm *gọi công cụ ngoài*, *lập kế hoạch/suy luận đa bước* và *tiếp nhận phản hồi hệ thống* (§6.6.1, tr. 45) — đây chính là nguyên nhân tạo ra đồ thị phụ thuộc nhiều bước, thời gian chờ công cụ $T_{\text{tool}}$ và xác suất chạy lại $p_{\text{retry}}$ trong bài toán của chúng ta.
2. Kết hợp cùng bài báo thứ hai ([agent_analyze_2505.10468v5_AI_Agents_vs_Agentic_AI.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2505.10468v5_AI_Agents_vs_Agentic_AI.md)) để chốt định nghĩa sắc nét, khớp 100% với **AI Agent phần mềm** và **Agentic AI đa tác nhân** mà đồ án trực tiếp lập lịch.
