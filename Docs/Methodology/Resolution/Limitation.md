# Danh mục Giới hạn Nghiên cứu & Mối đe dọa Tính hợp lệ (`Limitation`)

- **Mục đích:** Tài liệu sống (*living document*) ghi nhận tập trung, trung thực và minh bạch toàn bộ **giới hạn thiết kế (*Limitations*)** và **ranh giới phạm vi (*Scope Boundaries / Threats to Validity*)** phát sinh xuyên suốt quá trình xây dựng phương pháp luận, mô phỏng và đánh giá thực nghiệm — làm cơ sở viết trực tiếp mục *Limitations & Future Work* trong báo cáo Đồ án và trả lời thẳng thắn trước Hội đồng.
- **Quy ước quản trị:** Mỗi giới hạn được đánh mã tuần tự `L1, L2, ...` kèm *(i) nguồn gốc quyết định*, *(ii) bản chất & tác động*, *(iii) biện pháp giảm thiểu hiện tại*, và *(iv) hướng mở rộng ở Đồ án Tốt nghiệp (ĐATN) / nghiên cứu sau*.

---

## L1. Hiệu ứng Chiết khấu Tránh Rủi ro (*Risk-Averse Discounting*) do không tái chuẩn hóa tổng trọng số ở cổng $\exp(-\lambda_k U)$
- **Nguồn gốc:** Quyết định `R3` ([Respone_Self_Review_2.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Respone_Self_Review_2.md)), [Self_Review_2.md (Mục A3)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Self_Review_2.md#L52-L64), [Methodology_Resolution.md (§4.2)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md).
- **Bản chất, cơ sở vật lý & tác động:** Trong công thức Họ 2, các trọng số biến nhìn xa được nhân hệ số giảm suy $w_k(U, \rho_t) = w_{k,0}(\rho_t)\exp(-\lambda_k U(r,t))$ ($k \in \{C, D, R\}$) mà **không tái chuẩn hóa tổng trọng số trên tập đặc trưng về $1$**. Đây là đánh đổi thiết kế có chủ đích cho LLM Agent Serving (khác giả định ngắt quãng miễn phí `0` tốn bộ nhớ và chỉ tối ưu Mean của Gittins `M/G/1` cổ điển): *(i)* ngăn hiện tượng workflow dài mới lộ ít nút đầu ($\widetilde{R}_{\text{short}} \approx 1, U_{\text{struct}} \to 1$) *"giả dạng việc ngắn"* chen ngang các workflow thật sự sắp xong; *(ii)* tránh rước sớm các workflow có $T_{\text{tool}}$ đuôi nặng ($U_{\text{time}}$ cao) vào giam cứng khối VRAM `KV-cache` gây *preemption* làm nổ đuôi P95/P99; và *(iii)* tránh lỗi đại số tự triệt tiêu $\exp(-\lambda_k U)$ (hoặc chia `0/0`) trên các tập con không chứa `P`, cho phép $\Phi \to 0$ lùi mượt về tuổi chờ $g_W$ khi *cold-start* ($U=1$). Tác động đánh đổi đi kèm là giữa hai ứng viên có đặc trưng chuẩn hóa tương đương nhau, ứng viên bất định hơn ($U(r_2) > U(r_1)$) sẽ có điểm lõi thấp hơn ($\Phi(r_2) < \Phi(r_1)$), có thể làm chậm nhẹ một số workflow mới hoặc có độ trễ công cụ biến động mạnh khi vừa vào hàng đợi.
- **Biện pháp giảm thiểu hiện tại:** Hệ số già hóa logarit nhân cấp workflow $g_W(W(w,t)) = 1 + \theta_W \log(1 + (t - a_w)/H_{\text{age}}) \ge 1$ kết hợp khóa dương $\Phi_+ > 0$ bảo đảm workflow bất định **không bao giờ bị bỏ đói (*starvation-free*)** và vẫn tăng dần độ ưu tiên để giữ ổn định đuôi P95/P99.
- **Hướng mở rộng sau:** Bổ sung thực nghiệm so sánh trực tiếp với biến thể tái chuẩn hóa tổng trọng số $\hat{w}_j = w_j / \sum_{m \in S} w_m$ (khi có mỏ neo `P`) để định lượng đánh đổi giữa *Risk-Averse Discounting* và *Neutral Trust Shifting*.

---

## L2. Cô lập Tầng KV-Cache Prefix Reuse (Lõi `Vidur main` chỉ mô phỏng Dung lượng VRAM & Preemption)
- **Nguồn gốc:** Quyết định `D3` ([Methodology_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md)) và `R5` ([Simulator_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Simulator_Resolution.md)).
- **Bản chất & tác động:** Nhánh `main` của `microsoft/vidur` mô phỏng chính xác cơ chế phân bổ khối bộ nhớ KV-cache trên VRAM (`MemoryPlanner`), *continuous batching*, *chunked prefill* và *preemption*, nhưng **không mô phỏng cơ chế chia sẻ/tái sử dụng tiền tố (*prefix caching / radix reuse*)** giữa các bước liên tiếp trong cùng workflow hay qua thời gian chờ tool (như KVFlow, SAGA, TOPAS, Continuum).
- **Biện pháp giảm thiểu hiện tại:** Giới hạn này nhất quán có chủ đích với quyết định `D3` (xem KV-cache prefix management là tầng trực giao với queue scheduling, có dẫn chứng thực nghiệm từ KVFlow §4–5, Helium Table 7 và FATE Table 3: `+1.41%`), giúp cô lập hiệu ứng thuần túy của lập lịch hàng đợi workflow.
- **Hướng mở rộng sau:** Đánh giá tương tác chéo giữa thuật toán lập lịch với *Automatic Prefix Caching (APC)* khi triển khai External Router trên vLLM/SGLang thật ở giai đoạn Đồ án Tốt nghiệp (hoặc bật nhánh `canary` hỗ trợ prefix caching của Vidur).

---

## L3. Hiệu chuẩn $T_{\text{tool}}$ từ Thống kê Tổng hợp, Lọc Ngữ cảnh `BurstGPT` và Ngưỡng `tool_timeout`
- **Nguồn gốc:** Quyết định `B3` ([Dataset_Benchmark_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md)) và `R5` ([Respone_Self_Review_2.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Respone_Self_Review_2.md)).
- **Bản chất & tác động:**
  1. Do kho công khai `Hanchenli/vllm-continuum` không lưu trữ raw per-turn trace (chỉ lưu `results.json` tổng hợp), phân phối độ trễ công cụ $T_{\text{tool}}$ của Đồ án được tái tạo từ bộ thông số thực đo PVLDB '27 (Continuum Table 2) bằng phân phối Log-normal chứ không phải trace thực thi gốc từng lời gọi.
  2. Các bản ghi `BurstGPT` vượt quá giới hạn cửa sổ ngữ cảnh `max_context_len` của bảng profiling `Meta-Llama-3-8B` trong `Vidur` (ví dụ bản ghi `14,000` tokens) phải được lọc bỏ; đồng thời mẫu đuôi cực đoan của phân phối Log-normal $\text{CV} = 3.84$ được cắt trần bằng ngưỡng `tool_timeout = 60s` để tránh ngoại lai hàng trăm giây phá vỡ độ ổn định thống kê của RART.
- **Biện pháp giảm thiểu hiện tại:** Ghi nhận 100% ngưỡng lọc, tỷ lệ bản ghi bị loại và thông số sinh mẫu vào `dataset_manifest.json` để bảo đảm minh bạch và khả năng tái lập.
- **Hướng mở rộng sau:** Thu thập trực tiếp per-turn trace thực thi agent (kèm $T_{\text{tool}}$ thật không qua mô hình tham số) khi triển khai trên hệ thống thật ở giai đoạn Đồ án Tốt nghiệp.

---

## L4. Ranh giới Phạm vi Đa GPU (Không gồm P/D Disaggregation) & Đồ án Chuyên ngành Thuần Simulator
- **Nguồn gốc:** Quyết định `D9`, `D10` ([Methodology_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Methodology_Resolution.md)) và `S2`, `S5` ([Simulator_Resolution.md](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Simulator_Resolution.md)).
- **Bản chất & tác động:**
  1. Thí nghiệm mở rộng đa GPU (Bước 4.5: `1× / 2× / 4× A100 80GB`) sử dụng kiến trúc **Data-Parallel + Push `LOR`** nguyên bản của Vidur với hàng đợi ưu tiên cục bộ tại từng replica; chưa bao gồm bài toán tách riêng cụm Prefill–Decode (*P/D disaggregation*) hay truyền KV-cache liên máy kiểu HexAGenT/Splitwise.
  2. Toàn bộ đánh giá trong khuôn khổ **Đồ án Chuyên ngành (ĐACN)** được thực hiện trên Simulator `microsoft/vidur` (sai số dự đoán thực nghiệm < 9% so với hệ thống thật theo MLSys '24), chưa bao gồm đo kiểm *end-to-end* qua mạng HTTP trên động cơ LLM thật.
- **Biện pháp giảm thiểu hiện tại:** Giữ nguyên 100% lõi mô phỏng GPU thực đo của Vidur và bắt buộc vượt qua *Equivalence Unit Test* 100.00% trước khi chạy Ablation.
- **Hướng mở rộng sau:** Triển khai **Phase E (*External HTTP Queue Router* trước vLLM/SGLang)** trên phần cứng GPU thực tế (máy thực nghiệm hiện có `NVIDIA RTX 5080 16GB` hoặc cụm GPU) trong giai đoạn **Đồ án Tốt nghiệp (ĐATN)**.

---

## L5. Giả lập Mô hình Dự đoán Độ dài Đầu ra (*Sequence-Length Proxy Model* cho $\hat{L}_{\text{out}}$) bằng Nhiễu Nhân Tổng hợp do Dữ liệu Trace Ẩn danh Không chứa Văn bản Prompt gốc
- **Nguồn gốc:** [Dataset_Benchmark_Resolution.md (§2.3)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Dataset_Benchmark_Resolution.md#L130) và [Simulator_Resolution.md (§3.1)](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Methodology/Resolution/Simulator_Resolution.md#L71) (kế thừa chuẩn thực nghiệm của **HexAGenT §7.6 Table 5** và **FATE Table 11**).
- **Bản chất & tác động:** Do các nguồn dữ liệu mở ẩn danh (`BurstGPT`, `WfInstances`) chỉ lưu số lượng token mà không lưu nội dung chữ viết của câu hỏi (*raw prompt text*), trong môi trường mô phỏng `Vidur` không thể chạy trực tiếp **Mô hình dự đoán độ dài đầu ra (*Sequence-Length Proxy Model*, như SSJF ASPLOS '24 / HexAGenT §5.4)** — lưu ý tách biệt thuật ngữ này với **Hàm ước lượng độ trễ bậc 2 (*Analytical Quadratic Latency Estimator*)** đang dùng trực tiếp để quy đổi $(L_{\text{in}}, \hat{L}_{\text{out}}) \rightarrow \hat{w}_v$ giây. Thay vào đó, đầu ra $\hat{L}_{\text{out}}$ của các nút đã lộ diện được giả lập bằng sai số nhân có kiểm soát $\hat{L}_{\text{out}} = L_{\text{out,true}}(1 + \delta_{\text{err}})$ ($\delta_{\text{err}} \in \pm 10\%\text{–}30\%$). Cách giả lập có chặn này chưa bao phủ hết các trường hợp dự đoán trật ngoại lai đuôi nặng hiếm gặp ngoài thực tế (ví dụ prompt ngắn nhưng mô hình LLM sinh chuỗi giải thích kéo dài đột biến gấp hàng chục lần dự đoán).
- **Biện pháp giảm thiểu hiện tại:** *(i)* Bổ sung hai kịch bản kiểm thử độ bền dưới sai lệch hệ thống cực đoan một chiều là đoán thiếu một nửa (`×0.5`) và đoán vọt gấp đôi (`×2.0`) ở Bước 3 (theo FATE Table 11); *(ii)* Bảo đảm công bằng tuyệt đối khi mọi phương pháp đối chứng dùng ước lượng (`SJF`, `Req-Priority`, `HEFT`, `Full-State` và `Giải thuật đề xuất`) đều nhận cùng một giá trị $\hat{L}_{\text{out}}$ bị làm nhiễu giống hệt nhau; và *(iii)* Các thành phần bất định không có đầu vào văn bản ($T_{\text{tool}}$, $U_{\text{struct}}$, các nhánh/retry chưa lộ) vẫn được ẩn kín 100% và ước lượng hoàn toàn từ lịch sử trực tuyến.
- **Hướng mở rộng sau:** Thay thế nhiễu giả lập bằng cơ chế ước lượng độ dài đầu ra trực tuyến nhẹ theo vai trò tác nhân (*agent role*) hoặc tích hợp **tùy chọn** **Mô hình dự đoán độ dài đầu ra (*Sequence-Length Proxy Model*)** trên văn bản prompt thật khi triển khai External Router trên `vLLM / SGLang` ở giai đoạn **Đồ án Tốt nghiệp (ĐATN)**.

---

*(Các giới hạn mới phát hiện trong quá trình cài đặt, chạy RART và phân tích thực nghiệm sẽ tiếp tục được bổ sung tuần tự từ `L6` trở đi tại tài liệu này.)*
