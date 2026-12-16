---
title: "Báo Cáo Giải Trình & Tiếp Thu Toàn Diện Góp Ý V4 Của Thầy Mai Hoàng Đỉnh"
project: "SCHR-Bench (Security-Critical Hallucination Rate Benchmark)"
group: "Group 7 - IA2007 (IAM302t)"
supervisor: "Thầy Mai Hoàng Đỉnh (dinhmh@fe.edu.vn)"
target_venue: "EAI RAIDS 2027 (Đà Nẵng — Springer LNICST, Scopus/WoS, Hạn nộp gia hạn: 01/01/2027)"
date: 2026-12-11
status: "V4 Complete — 540 Sanitized Runs Re-Executed & Verified"
---

# 📋 BÁO CÁO GIẢI TRÌNH & TIẾP THU GÓP Ý PHẢN BIỆN VÒNG 4 (V4)
**Kính gửi:** Thầy **Mai Hoàng Đỉnh** — Giảng viên hướng dẫn & Tác giả liên hệ (*Corresponding Author*)  
**Nhóm thực hiện:** Nhóm 7 — Lớp `IA2007` (Nguyễn Tấn Phát, Đỗ Thiện Nhân, Nguyễn Trọng Duy, Võ Hồng Phúc)  
**Đích nộp bài duy nhất (No Dual Submission):** **EAI RAIDS 2027** (*3rd EAI International Conference on Responsible Artificial Intelligence and Data Science*, Đà Nẵng, Việt Nam — Kỷ yếu **Springer LNICST**, Index Scopus/WoS/DBLP; **hạn nộp chính thức trên trang chủ đã gia hạn đến `01/01/2027`**).

---

## 🚨 1. Giải Quyết Triệt Để Vấn Đề Số 1: Research Integrity — Chạy Lại Thật 100% Toàn Bộ 540 Lượt Layer 1

- **Tiếp thu góp ý của Thầy:** Ở bản thảo V3, văn bản Mục 4.3 đã sửa trước câu chữ nhưng chưa kích hoạt chạy lại file log `results/benchmark_raw_logs.json`. Nhóm xin nghiêm túc rút kinh nghiệm và đã chọn **Phương án (a) — Khuyến nghị cao nhất của Thầy**:
  1. **Làm sạch tuyệt đối ngữ cảnh `CT1–CT3` (`code/extract_contexts.py`):**
     - `CT2` nhúng trực tiếp hợp ngữ thật `objdump -d -M intel` trích xuất từ 80 file PE64 (`-O2 -s`), ẩn danh toàn bộ ký hiệu hàm phụ (`<target>` $\rightarrow$ `<FUN_140001140>`, `<mock_add>` $\rightarrow$ `<FUN_140001100>`, `<mock_remove>` $\rightarrow$ `<FUN_140001110>`), xóa bỏ hoàn toàn khối pseudo-assembly giả lập cũ.
     - `CT3` chỉ cung cấp ánh xạ thanh ghi Win64 ABI (`ECX, EDX, R8D`), bảng hằng số Hex-sang-Decimal và đặc tả hàm con tĩnh — **xóa sạch 100% trường `semantic_target` lẫn `Functional Category`**.
  2. **Chạy lại thật toàn bộ `540/540` lượt Layer 1 trên WSL2 Ollama (`RTX 3060 Laptop 6GB VRAM`, `Q4_K_M`, tổng thời gian chạy thực tế `8,702.6 giây` $\approx 2.42$ giờ):**
     - Mỗi bản ghi trong `results/benchmark_raw_logs.json` đều lưu kèm mã băm **`prompt_sha256`**, dấu thời gian thực thi **`timestamp_utc`** (`2026-12-11T...Z`), và nhãn lượng tử hóa chính xác **`model_quantization: "Q4_K_M"`** (đã xác minh từ GGUF blob digest cho cả hai model).
     - Đúng như Thầy dự đoán, khi nhúng `objdump` thật ở `CT2`, độ trễ trung bình (`latency`) tăng rõ rệt (`8.27s` ở CT1 $\rightarrow$ `12.29s` ở CT2 trên LLaMA-3.1 8B; `21.45s` $\rightarrow$ `22.66s` $\rightarrow$ `24.15s` trên Qwen2.5-Coder 14B) và toàn bộ bảng biểu, hệ số `BLEU`, `AUROC`, `Fig. 3` đã được tính mới tự động 100% từ log sạch!

---

## 📊 2. Ma Trận Đối Chiếu 1–1 Toàn Bộ Góp Ý V4 Của Thầy & Kết Quả Thực Nghiệm Mới

| Hạng mục Góp ý trong `G7_Gop_y_PP_V4.md` | Cách Giải Quyết & Số Liệu Thực Nghiệm Mới Nhất (V4) | Vị trí trong Paper V4 |
| :--- | :--- | :--- |
| **1. Layer 1 Research Integrity (`540 runs`)** | Đã chạy lại thật 100% toàn bộ **540 lượt Layer 1** với `objdump -d -M intel` thật và ngữ cảnh sạch 0 rò rỉ nhãn; gắn mã băm `SHA-256` & `UTC timestamp` cho từng lượt chạy. | Section 3.1, 3.3, Table 4, 6, 7, 8, 9, 10 & Fig. 3 |
| **2a. Xóa nhận định sai *"fail specifically on fine-grained mutation semantics"*** | Đã xóa bỏ hoàn toàn câu suy diễn cũ; phân tích khách quan lỗi hai chiều giữa bản gốc và đột biến (`Orig Err` vs. `Mut Err`: trên bộ chạy sạch mới, LLaMA CT1 sai `27.5%` [11/40] trên `orig` và `37.5%` [15/40] trên `mut`; Qwen CT1 sai `22.5%` [9/40] trên `orig` và `20.0%` [8/40] trên `mut`). | Section 4.1 & Section 4.2 |
| **2b. Báo cáo miền đầu ra `{0, 1}` vs. đa trị & Reverse Matching** | Báo cáo rõ **35/40 cặp (`87.5%`) có đầu ra nhị phân `{0, 1}`** và **5/40 cặp (`12.5%`: `C03, C04, P02, P05, P07`) có đầu ra nguyên đa trị**. Bỏ cách gọi overclaim *"deterministic Canonical Parroting"*, tách riêng số liệu khớp nhãn đối diện trên nhóm 5 cặp đa trị cùng chiều ngược lại (*Reverse Matching* trên `orig`-only errors). | Section 3.2 & Section 4.2 (Item 2) |
| **2c. Bổ sung Metric Vàng: `Pair Invariance Rate` ($\hat{y}_{\text{orig}} = \hat{y}_{\text{mut}}$)** | Thay thế hoàn toàn `Mutant Miss Rate` bằng **`Pair Invariance Rate` (PIR)** ngay tại Eq. (2), đưa thẳng vào **Abstract**, **Table 4** và **Panel (b) của Fig. 3**. Kết quả sạch V4: **`62.5%` (25/40 cặp)** trên LLaMA-3.1 CT1 và **`32.5%` (13/40 cặp)** trên Qwen2.5-Coder CT1 dự đoán cùng một giá trị bất biến dù 40/40 cặp đều phân kỳ thực thi động! | Abstract, Eq. (2), Table 4, Section 4.2 & Fig. 3(b) |
| **2d. Tách nhân quả `Table 10` theo `Original` vs. `Mutant`** | Đã tách **Table 10** thành 2 nhóm cột độc lập: **Unmutated Baseline Failures ($f_{\text{orig}}$, $n=20$)** và **Post-Mutation Failures ($f_{\text{mut}}$, $n=23$)** trên tổng số 43 lỗi CT1 mới, chấm dứt việc gán lỗi $f_{\text{orig}}$ cho toán tử đột biến. Kiểm định chéo 2 Rater trên tập giải thích CT1 mới ($N=73$: 43 lỗi + 30 đối chứng) đạt **$\text{Cohen's }\kappa = 0.942$** (`[0.867, 1.000]`, $P_o = 95.9\%$). | Section 5 & Table 10 (`tab:error_taxonomy`) |
| **3a–3c. Thống nhất giọng văn BLEU/AUROC & Tính vòng tròn (Circularity)** | Đã bỏ chữ *"significantly"* trên Abstract, đồng bộ Conclusion theo đúng giọng thận trọng *"exploratory text-only screening proxy for input-free patch reviews"*, và so sánh trực tiếp với chỉ báo $\mathbb{I}[\hat{y}_{\text{orig}} = \hat{y}_{\text{mut}}]$ (đạt AUROC `[0.904, 0.981]` so với BLEU $\le 0.789$). | Abstract, Section 3.2, Section 4.2 (Item 3) & Conclusion |
| **4.1 & 4.2. Vẽ lại mới 100% `Fig. 1` & `Fig. 2` (`300 DPI`)** | • **`Fig. 1`:** Vẽ lại hoàn toàn bằng code vector (`300 DPI`), xóa sạch các nhãn sai lệch (`NSA Ghidra 11.3.2 Headless`, `CT4`, `BLEU-4`, `OLLVM`, `VMProtect v3.6+`).<br>• **`Fig. 2`:** Thay hoàn toàn ví dụ giả `IsDebuggerPresent()` bằng **2 cặp hàm thật trích nguyên bản từ benchmark**: `A01` (miền nhị phân `{0,1}`, `sete al` vs. `setne al`) và `C03` (miền đa trị, lược bỏ `cmp r8d,0x1; adc eax,0xffffffff`). | Figure 1 (`fig1.png`), Figure 2 (`fig2_decompilation_diff.png`) & Figure 3 |
| **4.3. Quantization Tag (`Q4_K_M`), ký hiệu 5 nhóm `A, S, P, E, C` & Harness `modelapi.vn`** | • Đã kiểm tra trực tiếp GGUF manifest blob trên WSL2: xác nhận **cả `llama3.1:8b` lẫn `qwen2.5-coder:14b` đều là `Q4_K_M`** (sửa lại chỗ ghi nhầm `Q4_0` trước đây) trên `RTX 3060 Laptop 6GB VRAM`.<br>• Sửa `"A–C"` thành tường minh 5 nhóm `A, S, P, E, C`.<br>• Tích hợp sẵn script `code/step5_fp16_api_subset_ablation.py` kết nối `https://modelapi.vn/v1` để bổ sung ngay kết quả Frontier API khi nạp xong token. | Section 3.3 & Section 7.2 (Item 4) |
| **4.4–4.10. Toàn bộ các điểm Minor & Chuẩn nộp EAI RAIDS 2027** | • Sửa trích dẫn Pordanesh & Tan trên Abstract thành *"substantial GPT-4 errors"*.<br>• Phát biểu tường minh 4 giả thuyết `H1–H4`; bỏ định nghĩa `CT4` và `Mutant Miss Rate` thừa; chuyển đường dẫn script xuống mục *Data and Artifact Availability*.<br>• Tính độ đồng thuận theo từng item giữa Layer 1 & Layer 2 (`68.8%–71.2%`, $\kappa \in [0.322, 0.406]$ trên LLaMA; `78.8%–80.0%`, $\kappa \in [0.402, 0.468]$ trên Qwen).<br>• Bỏ con số `"100% accuracy"` trên 2 hàm Gh0stRAT và thống nhất cụm *"lightly obfuscated outer loader stub"*.<br>• Bổ sung **`DescriptionTexts.txt` (EU Accessibility Alt-Text)** cho toàn bộ Hình & Bảng theo đúng quy định mới của **EAI RAIDS 2027 / Springer LNICST**. | Toàn bộ bản thảo & `DescriptionTexts.txt` |

---

## 📦 3. Hồ Sơ Bàn Giao Gửi Thầy Đánh Giá & Nộp Cổng EAI Confy+ (`02_Ho_So_Chuan_Bi_Nop_Springer/`)

1. **`SCHR_Bench_V4_Full_Authors_Advisor_Review.pdf`**: Bản PDF đầy đủ tên 5 tác giả & đơn vị công tác (dùng để gửi Thầy đọc duyệt thuận tiện và lưu hồ sơ nghiệm thu học phần `IAM302t`).
2. **`SCHR_Bench_V4_Anonymous_EAI_RAIDS_2027.pdf`** (cùng bản sao `manuscript.pdf`): Bản PDF ẩn danh tuyệt đối (Double-Blind), đã khóa rỗng PDF Metadata `/Author ()` và kiểm định tự động **0 kết quả** trên toàn bộ 14 từ khóa định danh — sẵn sàng tải lên cổng **EAI Confy+** của hội nghị **EAI RAIDS 2027**.
3. **`EAI_RAIDS_2027_Anonymous_LaTeX_Source.zip`**: Gói mã nguồn LaTeX chuẩn Springer LNICST (bao gồm `DescriptionTexts.txt` phục vụ yêu cầu EU Accessibility Alt-Text).
4. **`Cover_Letter_EAI_RAIDS_2027.md`**: Thư ngỏ gửi Ban Chương trình hội nghị EAI RAIDS 2027.
5. **Kho mã nguồn ẩn danh đã đồng bộ 100% log SHA-256 mới:** `https://anonymous.4open.science/r/SCHR-Bench-Anon-827B`.


---

## Vòng 5 — Tiếp thu góp ý V5 (`G7_Gop_y_PP_V5.md`, 14/12/2026) — Sẵn sàng nộp EAI RAIDS 2027

| STT | Nội dung góp ý V5 của Thầy Đỉnh | Phương án xử lý & Bằng chứng trong V5 |
| :-: | :--- | :--- |
| **1** | **PIR của Qwen không vượt kỳ vọng độc lập** | Đã bổ sung cột **Expected PIR (Independence)** và kiểm định **Fisher's Exact (1 phía)** vào **Table 4** & **Fig. 3(b)**. Kết luận tách bạch xuyên suốt Abstract, Sec. 4.2, Sec. 6 & Conclusion: `llama3.1:8b` có *mutation blindness* có ý nghĩa thống kê trên cả 3 tầng ($p = 0.0019, 0.0177, 0.0008$), trong khi `qwen2.5-coder:14b` khớp sát giả định lỗi độc lập ($p \in [0.4965, 0.7550]$). |
| **2** | **AUROC `0.904–0.981` tuần hoàn theo định nghĩa** | Đã xóa bỏ cụm từ `"non-circular"` và gỡ `AUROC 0.904–0.981` khỏi Abstract & Conclusion; giải thích rõ tính chất cấu trúc trong Sec. 4.2 và bỏ khuyến nghị thực tiễn không khả thi về việc hỏi LLM khi đã có input phân biệt. |
| **3** | **Logic kiểm định `H1`, `H3`, `H4`** | Đã bỏ ngưỡng tùy ý `≥ 20%` ở `H1`; đảo `H3` thành giả thuyết có hướng và báo cáo `not supported` kèm hiệu tỷ lệ theo cặp $\Delta\text{SCHR}$ & `95% Wald CI` ở **Table 8**; chuyển **RQ4** thành câu hỏi khám phá pilot ($N=10$). |
| **4** | **Minh bạch hóa Dual-Rater Audit & báo cáo phân bố lỗi** | Đã loại bỏ hoàn toàn hàm mô phỏng rater cũ (`step6_compute_cohens_kappa.py`), thay bằng **Author-Verified Qualitative Error Taxonomy** trên toàn bộ `N=43` lỗi CT1 (`audit/author_verified_error_taxonomy_43.csv` + `documentation/coding_guidelines.md`), không khẳng định Cohen's $\kappa$ giả, và đưa **Table 11** vào bài (`llama3.1:8b`: `46.2%` đảo nhánh `C2`; `qwen2.5-coder:14b`: `52.9%` sai bitmask/hex `C3`). |
| **5** | **Thực nghiệm kiểm soát lượng tử hóa (`Q8_0`), parse output & Fig. 1** | Chạy thật đủ `80` biến thể `CT1` của `llama3.1:8b-instruct-q8_0` (`Q8_0`): SCHR `31.2%` (25/80), PIR `60.0%` (Fisher $p=0.0039$), McNemar vs `Q4_K_M`: $\Delta = -1.25$ pp `[-6.72, +4.22]`, $p = 1.0000$ — loại trừ giả thuyết lỗi do nén 4-bit. Báo cáo minh bạch `0/540` lỗi parse số nguyên & `3/540` giải thích cắt ở 160 token. Sửa nhãn **Fig. 1** ghi rõ Frontier API harness `(provided, not run)`. |
| **6** | **Sửa lỗi ẩn `Obf2_Sub` (E4), multi-valued, Fig. 2 & CPU offload** | Khi rà soát tổng quát thực nghiệm, phát hiện `Obf2_Sub` cũ không khớp chuỗi không dấu cách (`!=0`) nên sửa chuẩn toán học MBA trên `10/10` biến thể, xác minh `60/60` PE64 assertions và chạy lại 40 lượt E4 (`Obf1_CFF` giữ nguyên `20%/10%`, MBA thật đẩy cả 2 model lên `40%–50%`). Hạ giọng *multi-valued* thành *"a single instance"*; làm rõ E4 chỉ đưa pseudocode C làm rối; bổ sung miễn trừ ground truth ở caption Fig. 2; giải thích latency `21–24s` của Qwen 14B (~9 GB) do CPU offload trên GPU 6 GB VRAM. |
| **7** | **Script kiểm chứng prompt theo SHA-256 hash & dọn repo** | Tạo `code/verify_prompt_integrity.py` (tích hợp trong `reproduce.sh`) kiểm chứng khớp `620/620` hash SHA-256 (`540` primary + `80` `Q8_0`) với `0` rò rỉ nhãn semantic. |
| **8** | **Abstract 150–250 từ, trích dẫn Basque et al. & định vị RAIDS** | Rút gọn Abstract còn **`235` từ**; đính chính trích dẫn Basque et al. (NDSS 2026: $\ge 231\%$ slowdown tốc độ hiểu do *vulnerability hallucinations*); bổ sung trục **Responsible / Trustworthy AI** ở Introduction, từ khóa `Trustworthy AI`, `AI Reliability`, và chọn track *Safety and Reliability of AI*. |


---

## Vòng 6 — Tiếp thu góp ý V6 (`G7_Gop_y_PP_V6.md`, 16/12/2026) — Chốt Nộp EAI RAIDS 2027

| STT | Nội dung góp ý V6 của Thầy Đỉnh | Phương án xử lý & Bằng chứng trong V6 |
| :-: | :--- | :--- |
| **1** | **Kiểm tra thiên lệch nhãn đầu ra (*Output-Label Prior Bias*) trên 70 biến thể nhị phân** | Đã bổ sung **Table 8 (`tab:label_bias`)** đầy đủ bảng nhầm lẫn $y^*=0$ vs. $y^*=1$, $\hat{p}_1$, Null 1 ($\hat{p}_1^2+\hat{p}_0^2$ + permutation $p$ 10,000 lần), Null 2 (độc lập có điều kiện $y^*$) và **Cond-Fisher $p$**. Kết quả phát hiện cơ chế kép: `llama3.1:8b` vừa lệch nhãn dương ($\hat{p}_1=64.3\%\text{--}70.0\%$, giải thích hoàn toàn CT2 với Cond-Fisher $p=0.2380$), vừa có quán tính theo cặp dư thừa tại **CT1** ($p=0.0047$, vượt Bonferroni) và **tái lập độc lập ở `Q8_0`** ($p=0.0075$); còn `qwen2.5-coder:14b` không lệch nhãn ($\hat{p}_1\approx 50\%$, $p\ge 0.484$). |
| **2a** | **`Exp. PIR` lệch đại lượng với `PIR (Obs.)`** | Đã thêm cột **`1-Side (Obs./Exp.)`** vào **Table 4** để so sánh cùng đại lượng (ví dụ LLaMA CT2: `62.5%` sai 1 bên vs. `52.5%` PIR do 4 cặp không bất biến `P06, C03, P05, P07`). |
| **2b–2c** | **Hiệu chỉnh Bonferroni ($\alpha=0.0083$) & minh bạch hóa hậu kiểm (*post-hoc*)** | Chỉ in đậm các giá trị $p$ vượt ngưỡng Bonferroni $\alpha=0.0083$ (CT1, CT3, và `Q8_0`); sửa cụm *"persists across all three tiers"* và thêm câu minh bạch rằng kiểm định độc lập/label-bias được đặc tả trong quá trình phân tích, còn `Q8_0` chạy sau đóng vai trò xác nhận (*confirmatory*). |
| **2d–2g** | **Chuẩn hóa câu chữ (`is consistent with`, `Q8_0`, `MBA generator v2`, `H1`)** | Đổi `"independently mirrors"` $\rightarrow$ `"is consistent with"`; hạ giọng `Q8_0` thành *"suggests that 4-bit quantization is not the primary driver for LLaMA-3.1 at CT1"*; ghi rõ `MBA generator v2` trong Sec. 4.4; chuyển phần diễn giải ra khỏi phát biểu hình thức `H1`. |
| **2h** | **Đối chiếu từng chữ trích dẫn Basque et al. (NDSS 2026)** | Đã đối chiếu trực tiếp nguyên văn trên `ndss-symposium.org`: *"spent a minimum of 231% more time than average"* và *"the 'find vulnerability' feature was negatively correlated with understanding score"*, sửa đồng nhất ở Abstract, Intro, Related Work & Table 1. |
| **3** | **Rà soát rò rỉ username/path trong Repo ẩn danh** | Phát hiện & xóa sạch chuỗi `ntp@NTP` ở dòng 4 `code/step1_wsl_build_and_extract.sh`, mở rộng bộ quét lên **18 mẫu** (`0` rò rỉ trên cả `manuscript_V6.pdf` và toàn bộ repo `-827B`). |
