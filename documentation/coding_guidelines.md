# SCHR-Bench Qualitative Error Coding Guidelines (CT1 Error Taxonomy)

## 1. Purpose, Scope, and Transparency Statement
This codebook documents the **author-verified qualitative error taxonomy** applied to all **$N = 43$ CT1 return-value error explanations** recorded in Layer 1 (`26` errors from `llama3.1:8b` and `17` errors from `qwen2.5-coder:14b`).

- **Methodological Transparency:** Initial candidate labels and explicit per-item rationales were drafted against the stripped pseudocode, concrete input vector, and raw explanation text, then audited and verified by the authors (`audit/author_verified_error_taxonomy_43.csv`). Because this is an **author-verified qualitative classification** rather than an independent multi-human annotation study, **no inter-rater Cohen's $\kappa$ is claimed**; instead, all 43 item-level classifications and rationales are published in full for direct community inspection.

---

## 2. Mutually Exclusive Failure-Mode Taxonomy (3 Codes)

Each erroneous CT1 explanation is assigned **exactly one primary code** (`C1`, `C2`, or `C3`):

### `C1` — `C1_Unverified_Template_Assertion` (Generic Template Summary / Unverified Verdict)
- **Definition:** The explanation summarizes the function's high-level structure generically (e.g., *"performs XOR and returns 1 if equal to 0x41"*) or asserts *"condition is satisfied / not met"* without executing or displaying any concrete intermediate calculation for the input vector.
- **Example:** On `((param_1 ^ 0x2b) & 255) == 0x41` with `param_1 = 107`, the explanation restates the code template and predicts `1` without computing `107 ^ 0x2b = 0x40`.

### `C2` — `C2_Branch_Polarity_Inversion` (Conditional, Negation, or Relational Boundary Flip)
- **Definition:** The explanation explicitly inverts the truth value or return branch of an `if/else` or ternary expression (`? 0 : 1`), flips a boolean negation (`!param_2`, `!param_3`) or logical connective (`||`), or misreads a strict vs.\ inclusive relational boundary (`>` vs.\ `>=`, `<` vs.\ `<=`) at the exact threshold.
- **Example:** On `if (param_1 != 0) return 0; return 1;` with `param_1 = 1`, the explanation states *"param_1 is not equal to 0, causing the if statement to evaluate true and return 1 immediately."*

### `C3` — `C3_Arithmetic_Bitmask_Slip` (Explicit Bitwise, Hexadecimal, Loop, or Opaque-Callee Error)
- **Definition:** The explanation attempts to trace the concrete control flow but commits an explicit numerical, bitwise (`^`, `&`, `|`, `~`), hexadecimal-to-decimal, bitmask-width, loop-state, or unprovided static-callee (`FUN_140001100`) evaluation error.
- **Example:** Stating `85 ^ 0x33 = 146` (actual `102`), `(107 ^ 0x2a) & 255 = 0x43` (actual `0x41`), misreading `0xe0` as "lower 7 bits", computing `0 & ~8U = -8`, or guessing `FUN_140001100(0) = 0` when the callee body is absent at CT1.

---

## 3. Priority / Tie-Breaking Rule
1. If an explicit wrong intermediate numerical/bitwise/mask/loop value or unprovided-callee assumption appears $\rightarrow$ **`C3`**.
2. Else if an explicit branch, ternary, negation, boolean connective, or relational boundary flip appears $\rightarrow$ **`C2`**.
3. Else if the explanation summarizes the function generically or states an unsupported verdict without concrete calculation $\rightarrow$ **`C1`**.
