# Ma trận Trích dẫn Chéo Nội bộ & Phả hệ Học thuật (`Cross_Cited`)

- **Mục tiêu (theo [PLAN.md — Mục 2.1.d](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/.agent/rules/PLAN.md#L19)):** Lập **Ma trận vuông `9 × 9`** kiểm chứng quan hệ trích dẫn chéo nội bộ giữa 9 công trình đã khảo sát (bài ở **hàng $x$** có trích dẫn bài ở **cột $y$** hay không), kèm biểu đồ phả hệ trích dẫn để xác định các nhánh kế thừa học thuật và các cụm nghiên cứu song song chưa giao thoa.
- **Phương pháp kiểm chứng:** Đối chiếu trực tiếp 100% từ phần **References** và phần thân bài của cả **9 file PDF gốc** trong `Docs/Paper/` (kèm ghi rõ số hiệu `[Ref]`, vị trí mục/trang và vai trò trích dẫn).

### Quy ước ký hiệu trong ma trận
- **● `[Ref]` (Trích dẫn trực tiếp):** Bài hàng $x$ trích dẫn chính xác bài cột $y$ trong danh mục tài liệu tham khảo (kèm vai trò: *Method/Heuristic*, *Baseline*, hoặc *Related Work*).
- **~ (Trích dẫn gián tiếp / Cùng nhóm tác giả):** Không trích trực tiếp bài cột $y$, nhưng trích công trình tiền thân/anh em trực tiếp của cùng nhóm tác giả.
- **⚠ (Lỗi trích dẫn thực tế trong PDF):** Nhắc đúng tên hệ thống ở cột $y$ trong văn bản, nhưng gắn nhầm số tài liệu tham khảo sang bài báo khác không liên quan.
- **— (Không trích dẫn):** Không xuất hiện trong danh mục tài liệu tham khảo của bài hàng $x$.
- **■ (Đường chéo chính):** Chính công trình đó (ghi mốc phiên bản PDF được kiểm chứng).

> [!NOTE]
> **Lưu ý quan trọng về mốc thời gian các phiên bản của Continuum (`v1` vs. `v7`):**
> Bản PDF ta khảo sát là **Continuum `v7`** (`arXiv:2511.02230v7`, tháng 09/2026, bản xuất bản PVLDB '27), nhưng **bản đầu tiên (`v1`)** của Continuum đã lên arXiv từ **tháng 11/2025**. Điều này giải thích hiện tượng trích dẫn hai chiều tưởng chừng ngược thời gian: **HexAGenT (05/2026)** và **TOPAS (08/2026)** trích Continuum bản `2025 (v1)`, trong khi **Continuum `v7` (09/2026)** đã kịp cập nhật trích dẫn **Helium** ở phiên bản xuất bản chính thức (*PACMMOD 4(3), 2026*).

---

## 1. Ma trận Vuông `9 × 9` Trích dẫn Chéo Nội bộ (`Hàng x` trích dẫn `Cột y`)

| Hàng $x$ trích dẫn Cột $y$ $\rightarrow$ | 1. CPM (1959) | 2. HEFT (2002) | 3. KVFlow (07/2025) | 4. Helium (03/2026) | 5. FATE (05/2026) | 6. HexAGenT (05/2026) | 7. SAGA (06/2026 v2) | 8. TOPAS (08/2026) | 9. Continuum (11/25–09/26) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. [CPM](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_1460299.1460318_Critical-Path_Planning_and_Scheduling.md)** *(1959)* | **■** *EJCC 1959* | — | — | — | — | — | — | — | — |
| **2. [HEFT](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_ResearchGate_HEFT.md)** *(2002)* | — *(Refs [1]–[31] không trích CPM)* | **■** *IEEE TPDS 2002* | — | — | — | — | — | — | — |
| **3. [KVFlow](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2507.07400v1_kvflow.md)** *(07/2025)* | — | — | **■** *2507.07400v1 (NeurIPS '25)* | — | — | — | — | — | — |
| **4. [Helium](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2603.16104v1_helium.md)** *(03/2026)* | **● Ref `[30]`**<br>*Method:* Critical-path heuristic trong Alg. 1 `SelectChildren` (§5, p. 6). | — | **● Ref `[53]`**<br>*Baseline:* Đánh giá thực nghiệm trực tiếp (§7.1–7.2, §8, App. D). | **■** *2603.16104v1 (PACMMOD '26)* | — | — | — | — | — |
| **5. [FATE](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2605.07238v1_fate.md)** *(05/2026)* | — | **● Ref `[10]`**<br>*Baseline:* DAG `upward-rank` (§1, §4–5, App. B, Tables 1, 7–8). | **● Ref `[8]`**<br>*Baseline:* Reuse-aware chính (§1, §4–5, Tables 1–2, 7–9, 11). | **~ Gián tiếp**<br>Không trích Helium, nhưng trích **Halo** (`Ref [13]`, `2509.02121`, cùng nhóm NUS) làm baseline chính. | **■** *2605.07238v1* | — | — | — | — |
| **6. [HexAGenT](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2605.16637v1_hexagent.md)** *(05/2026)* | — | — | — | — | — | **■** *2605.16637v1* | — | — | **● Ref `[22]`**<br>*Related Work:* Nhóm *program-aware systems* (§1 p. 2, §2 p. 3; trích bản 2025). |
| **7. [SAGA](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2605.00528v2_saga.md)** *(06/2026 v2)* | — | — | **● Ref `[48]`**<br>*Baseline:* Tái cài đặt `vLLM+KVFlow` (§1.2–1.3, §9–10, Tables 3 & 11). | — | — | — | **■** *2605.00528v2* | — | **⚠ Nhắc tên, trích nhầm Ref `[30]`**<br>Nhắc Continuum TTL (§1.2 p. 2, §10 p. 20), nhưng `[30]` (pp. 24–25) ghi nhầm Jansen et al., ICPE 2023. |
| **8. [TOPAS](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2608.25523v1_topas.md)** *(08/2026)* | — | — | **● Ref `[18]`**<br>*Related Work:* Bản NeurIPS '25 (§I p. 1, §VI p. 7). | **● Ref `[29]`**<br>*Related Work:* Bản `2603.16104` (§VI p. 7). | — | — | — | **■** *2608.25523v1* | **● Ref `[12]`**<br>*Related Work:* Bản `2511.02230` (§VI p. 7). |
| **9. [Continuum](file:///d:/Visual_Studio_Code_New/BTL/Project_Specialized_DACN/Docs/Agent_Analyze_Paper/agent_analyze_2511.02230v7_continuum.md)** *(09/2026 v7)* | — | — | — | **● Ref `[50]`**<br>*Related Work:* Bản xuất bản *PACMMOD 4(3), 2026* (§2.2 p. 3, mục *No Tool-Call Awareness*). | — | — | — | — | **■** *2511.02230v7 (PVLDB '27)* |

### Thống kê bậc trích dẫn nội bộ (trong tập 9 bài)

| Công trình | Số lần được trích dẫn trực tiếp (*In-degree*) | Số bài nội bộ mà bài này trích dẫn (*Out-degree*) | Vai trò trong mạng lưới trích dẫn |
| :--- | :---: | :---: | :--- |
| **KVFlow (07/2025)** | **4** *(Helium, FATE, SAGA, TOPAS)* | 0 | **Trung tâm thực nghiệm (Benchmark Hub):** Được 3/4 bài dùng làm baseline chính về quản lý KV-cache theo DAG. |
| **Continuum (11/25–09/26)** | **2** *(HexAGenT, TOPAS)* + **1⚠** *(SAGA)* | 1 *(Helium — từ bản v7)* | **Mốc mở đường cho Tool-Call & Program-Awareness:** Được trích như đại diện tiêu biểu cho nhóm *program-aware / tool-call TTL*. |
| **Helium (03/2026)** | **2** *(TOPAS, Continuum v7)* + **1~** *(FATE→Halo)* | 2 *(CPM, KVFlow)* | **Cầu nối lý thuyết–hệ thống:** Nối trực tiếp lý thuyết CPM (1959) vào hệ thống LLM workflow serving (PACMMOD '26). |
| **CPM (1959)** | **1** *(Helium)* | 0 | **Gốc lý thuyết Đường găng:** Nền tảng toán học sơ khai về sắp xếp tô-pô & *Critical Path*. |
| **HEFT (2002)** | **1** *(FATE)* | 0 | **Gốc lý thuyết Lập lịch DAG dị chủng:** Chuẩn mực `Upward Rank` trong bài toán lập lịch DAG đa máy. |
| **TOPAS (08/2026)** | 0 | **3** *(KVFlow, Helium, Continuum)* | **Bài ra sau có độ phủ Related Work rộng nhất** (tổng hợp cả 3 trụ cột KVFlow, Helium, Continuum). |
| **FATE (05/2026)** | 0 | **2** *(HEFT, KVFlow)* + **1~** *(Halo)* | Nối trực tiếp **HEFT (2002)** sang lập lịch đa mô hình LLM. |
| **HexAGenT (05/2026)** | 0 | **1** *(Continuum)* | Nhánh độc lập về *online-revealed DAG* & *disaggregated P-D* tối ưu Scaled-SLO. |
| **SAGA (06/2026 v2)** | 0 | **1** *(KVFlow)* + **1⚠** *(Continuum)* | Nhánh độc lập về phân tán đa nút, WA-LRU và AFS trên chuỗi ReAct/ToT. |

---

## 2. Biểu đồ Phả hệ Trích dẫn Nội bộ

Sơ đồ dưới đây vẽ theo chiều ảnh hưởng từ **nguồn được trích dẫn $\rightarrow$ công trình kế thừa/đối chứng** (mũi tên nét liền biểu thị trích dẫn trực tiếp chính xác; nét đứt biểu thị trích dẫn gián tiếp hoặc có lỗi tham chiếu):

```mermaid
flowchart LR
    subgraph Classical["Tầng 1: Lý thuyết Lập lịch DAG Kinh điển"]
        CPM["CPM (1959) - Kelley & Walker"]
        HEFT["HEFT (2002) - Topcuoglu et al."]
    end

    subgraph Pioneers["Tầng 2: Tiên phong KV-Cache & Program-Aware LLM Serving (2025)"]
        KVFlow["KVFlow (07/2025) - NeurIPS '25"]
        ContV1["Continuum v1 (11/2025) - arXiv:2511.02230"]
    end

    subgraph Wave2026["Tầng 3: Làn sóng Workflow & Agentic Serving (03-09/2026)"]
        Helium["Helium (03/2026) - PACMMOD '26"]
        FATE["FATE (05/2026)"]
        Hex["HexAGenT (05/2026)"]
        SAGA["SAGA (06/2026 v2)"]
        TOPAS["TOPAS (08/2026)"]
        ContV7["Continuum v7 (09/2026) - PVLDB '27"]
    end

    CPM -->|"Ref [30] - Critical-path heuristic"| Helium
    HEFT -->|"Ref [10] - Baseline upward-rank"| FATE

    KVFlow -->|"Ref [53] - Baseline"| Helium
    KVFlow -->|"Ref [8] - Baseline"| FATE
    KVFlow -->|"Ref [48] - Baseline"| SAGA
    KVFlow -->|"Ref [18] - Related Work"| TOPAS

    ContV1 -->|"Ref [22] - Related Work"| Hex
    ContV1 -->|"Ref [12] - Related Work"| TOPAS
    ContV1 -.->|"Nhắc tên, trích nhầm Ref [30]"| SAGA
    ContV1 ===>|"Cập nhật bản v7"| ContV7

    Helium -.->|"Gián tiếp qua Halo Ref [13]"| FATE
    Helium -->|"Ref [29] - Related Work"| TOPAS
    Helium -->|"Ref [50] - Related Work PACMMOD '26"| ContV7
```

---

## 3. Nhận xét Học thuật & Ý nghĩa đối với Đồ án

1. **Bốn công trình tháng 05–08/2026 hoàn toàn độc lập, chưa trích dẫn và chưa so sánh chéo nhau:**
   - **FATE (05/2026)**, **HexAGenT (05/2026)**, **SAGA (06/2026)** và **TOPAS (08/2026)** đều ra mắt gần như đồng thời trên arXiv nên có **0 liên kết trích dẫn chéo** giữa 4 bài này.
   - Hệ quả là mỗi bài chỉ giải quyết một lát cắt cục bộ (*FATE:* phân bổ DAG tĩnh đa mô hình; *HexAGenT:* online-revealed DAG + Scaled-SLO; *SAGA:* phân tán đa nút + WA-LRU/AFS; *TOPAS:* 1 GPU + phân phối phần dư + joint prefix residency), và **chưa từng có nghiên cứu nào đặt định nghĩa State của cả 4 hệ thống lên cùng một bàn cân chuẩn hóa**. Đây chính là **giá trị tổng hợp học thuật nổi bật** của Phần 2 trong Đồ án ta.
2. **Hai nhánh lý thuyết kinh điển (CPM 1959 & HEFT 2002) đi theo hai ngả tách biệt vào LLM Serving:**
   - Đáng chú ý là ngay cả **HEFT (2002)** cũng không trích trực tiếp **CPM (1959)** (mà trích các bài lập lịch song song thập niên 1980–1990 như Kwok & Ahmad 1996, Wu & Gajski 1990). Khi bước sang năm 2026, **Helium** quay thẳng về **CPM (1959)** nhưng đơn giản hóa thành độ sâu *unweighted*, còn **FATE** dẫn trực tiếp **HEFT (2002)** như chuẩn đối chứng có trọng số dị chủng.
   - Việc Đồ án ta khảo sát tường minh cả **CPM (1959)** lẫn **HEFT (2002)** giúp bắc cầu trọn vẹn giữa khái niệm *Total Float / b-level* (CPM) và *Upward Rank có trọng số dị chủng + truyền thông/tool* (HEFT).
3. **Cảnh báo kiểm định chất lượng tài liệu tham khảo (phát hiện thực tế từ đọc PDF gốc):**
   - Trong quá trình đối chiếu chéo từng mục References, ta phát hiện **SAGA (`2605.00528v2`, Ref `[30]`, pp. 24–25)** mắc lỗi trích nhầm khi thảo luận về *Continuum KV cache TTL* (đây cũng là một bằng chứng xác đáng củng cố nhận xét thận trọng về độ chín xuất bản của bản preprint SAGA bên cạnh lỗi mâu thuẫn ở `Table 1`).
   - Khi viết báo cáo Đồ án, mọi trích dẫn tới **Continuum** cần ghi rõ đúng định danh **Li et al. (`arXiv:2511.02230`, PVLDB 2027)** và chú thích rõ mốc phiên bản nếu so sánh chéo với **Helium (PACMMOD 2026)**.

---

## 4. Kết luận
Ma trận trích dẫn `9 × 9` xác nhận tập 9 bài báo đã chọn không phải là các bài rời rạc, mà tạo thành một **phả hệ liền mạch** từ lý thuyết lập lịch DAG kinh điển (1959, 2002) qua thế hệ tiên phong KV-cache/Program-aware (2025) tới làn sóng Agentic Workflow Serving đa nhánh (2026–2027), đồng thời chỉ rõ khoảng trống tổng hợp giữa cụm 4 công trình đồng thời (FATE, HexAGenT, SAGA, TOPAS) mà Đồ án này hướng tới lấp đầy.
