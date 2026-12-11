# Tài liệu Báo cáo Đồ án Chuyên ngành (LaTeX)

> **Trạng thái phiên bản:** **Bản thảo Báo cáo Phiên bản 2 (Draft v2 — Phương án B)** — Đã chuẩn hóa toàn bộ phương pháp luận theo hệ thống `Resolution`, cập nhật đầy đủ số liệu kiểm chứng thực nghiệm và 11 biểu đồ 300 DPI từ **Chặng 1** (`equivalence`) xuyên suốt **Bước 1, Bước 1.5, Bước 2, Bước 3, Bước 4** trên 72 kịch bản kiểm thử độc lập (`14,400` workflows), đồng thời giữ khung bảng minh bạch cho 3 hạng mục mở rộng đang chạy trên máy chủ Ubuntu (`step4_1`, `step4_5`, `extensions` / `--supplement-k23`) và thông tin hành chính trang bìa.

Thư mục `Docs/Latex/` chứa toàn bộ mã nguồn LaTeX tự chứa (*self-contained*) của báo cáo **Đồ án Chuyên ngành (ĐACN)** cho đề tài:
> *"Nghiên cứu và phát triển giải thuật lập lịch dựa trên đặc điểm thực thi của workflow AI agent trên hạ tầng tính toán hiệu năng cao"*

Toàn bộ nội dung, công thức toán học, sơ đồ kiến trúc, bảng kết quả kiểm định thống kê và danh mục trích dẫn được tổng hợp trung thực 100% từ hệ thống tài liệu tại `Docs/` và kết quả kiểm toán tại `Results/vidur/` — `Results/analysis_outputs/` (tuân thủ nghiêm ngặt `.agent/rules/CONTRACT.md` và `.agent/rules/PLAN.md`, tuyệt đối không suy diễn số liệu cho các chặng chưa chạy xong).

---

## 1. Cấu trúc Thư mục

```text
Docs/Latex/
├── main.tex                              # Tệp điều phối chính (khai báo gói lệnh và ghép các chương)
├── references.bib                        # Cơ sở dữ liệu BibTeX gồm 24 tài liệu đã kiểm chứng (cập nhật HPDC '26, KDD '25, Autellix 11 tác giả)
├── README.md                             # Hướng dẫn cấu trúc và cách biên dịch thủ công (tệp này)
├── figures/                              # 11 biểu đồ thực nghiệm 300 DPI trích xuất từ Results/analysis_outputs/figures/
│   ├── fig0_1_load_calibration_probe.png
│   ├── fig0_2_rq6_uncached_overhead.png
│   ├── fig1_1_baselines_overall_ci.png
│   ├── fig1_2_baselines_by_tier_and_load.png
│   ├── fig1_3_baselines_hpc_fairness.png
│   ├── fig2_1_spearman_kendall_simpson.png
│   ├── fig3_1_full_ablation_single_loo.png
│   ├── fig3_3_swap_test_layer1.png
│   ├── fig4_1_partial_degradation_curves.png
│   ├── fig4_3_step3_learned_weights.png
│   └── fig5_1_partial_ablation_h1_vs_frontier.png
└── chapters/
    ├── frontmatter.tex                   # Trang bìa, Tóm tắt (VN/EN có số liệu thực nghiệm), Bảng ký hiệu, Mục lục
    ├── chapter1_introduction.tex         # Chương 1: Tổng quan đề tài
    ├── chapter2_related_work.tex         # Chương 2: Cơ sở lý thuyết và khảo sát 9 công trình (cập nhật SAGA HPDC '26 + lưu ý arXiv v2)
    ├── chapter3_methodology.tex          # Chương 3: Mô hình hóa trạng thái và giải thuật lập lịch thích nghi Họ 2
    ├── chapter4_dataset_simulator.tex    # Chương 4: Bộ dữ liệu WorkflowIR 3 tầng (116 kịch bản) và 3 điểm móc trên Vidur
    ├── chapter5_evaluation.tex           # Chương 5: Phân tích kết quả thực nghiệm (Chặng 1 -> Bước 4) & khung Bước 4.1 / 4.5 / Extensions
    ├── chapter6_conclusion.tex           # Chương 6: Kết luận định lượng, 5 giới hạn nghiên cứu (L1-L5) và hướng ĐATN
    └── appendix.tex                      # Phụ lục: Bảng chốt quyết định, hằng số kiểm toán (H_age, R^2) và lệnh CLI tái lập
```

---

## 2. Hướng dẫn Biên dịch Thủ công sang PDF (Không hộp đen)

Theo quy định tại `.agent/rules/CONTRACT.md`, quá trình biên dịch PDF không chạy ngầm tự động để người nghiên cứu hoàn toàn chủ động kiểm soát trên môi trường mong muốn:

### Cách 1: Biên dịch trên Overleaf (Khuyên dùng, không cần cài đặt phần mềm)
1. Nén toàn bộ nội dung bên trong thư mục `Docs/Latex/` (gồm `main.tex`, `references.bib`, thư mục `chapters/` và thư mục `figures/`) thành một tệp `.zip`.
2. Trên [Overleaf](https://www.overleaf.com/), chọn **New Project** $\rightarrow$ **Upload Project** và tải tệp `.zip` lên.
3. Trong mục **Menu** góc trái trên của Overleaf:
   - Đặt **Compiler**: `pdfLaTeX`
   - Đặt **Main document**: `main.tex`
4. Nhấn **Recompile** để xuất tệp PDF hoàn chỉnh.

### Cách 2: Biên dịch cục bộ trên máy cá nhân (TeX Live trên Ubuntu hoặc MiKTeX trên Windows)
Mở terminal hoặc PowerShell, di chuyển vào thư mục `Docs/Latex/` và chạy tuần tự 4 lệnh chuẩn của chuỗi `pdflatex + bibtex` (để giải quyết trọn vẹn cả trích dẫn tài liệu tham khảo, tham chiếu chéo hình/bảng lẫn mục lục):

```bash
cd Docs/Latex
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

*(Lưu ý trên Ubuntu: nếu hệ thống chưa cài gói tiếng Việt `T5`, cài đặt trước bằng lệnh `sudo apt install texlive-lang-other texlive-latex-extra texlive-science`.)*

---

## 3. Các Hạng mục Còn Chờ Bổ sung sau khi Hoàn tất Đợt Chạy Mở rộng

1. **Thông tin hành chính trên trang bìa (`chapters/frontmatter.tex`):** Điền họ tên Giảng viên hướng dẫn và Mã số sinh viên (`MSSV`) vào các vị trí `[Chờ bổ sung]`.
2. **Ba chặng thực nghiệm mở rộng đang chạy trên máy chủ Ubuntu (`chapters/chapter5_evaluation.tex` — Mục 5.7):**
   - **Bước 4.1 (`Results/vidur/Partial_DAG/step4_1_factorial_2x2/`):** Điền kết quả 4 tổ hợp tách nhân tố $2 \times 2$ trên tập $S_4^* = \{C, P, R, W\}$ vào Bảng `tab:step4_1_factorial_template`.
   - **Bước 4.5 (`Results/vidur/Partial_DAG/step4_5_hpc_scalability/`):** Điền kết quả mở rộng cụm $2\times$ và $4\times$ NVIDIA A100 80GB (`Push LOR`) vào Bảng `tab:step4_5_hpc_overhead_template`.
   - **Extensions & Supplement (`extensions/`, `supplement_k23.json`):** Bổ sung kết quả kiểm chứng chéo `Tiny MLP + CMA-ES` (Lớp phản biện 2), hai cực Pareto $\lambda \in \{0.0, 3.0\}$ và các điểm nội suy $k \in \{2, 3\}$ sau khi chạy lại `python Results/analyze_results.py --pdf`.
