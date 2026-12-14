# Author-Verified Qualitative Error Taxonomy (All N = 43 CT1 Errors)

> **Methodological Note (100% Transparency):** Every one of the 43 CT1 return-value error explanations was classified into three mutually exclusive failure modes (`C1`: Unverified Template / Verdict Assertion, `C2`: Branch / Polarity / Boundary Inversion, `C3`: Explicit Arithmetic / Bitmask / State-Update / Opaque-Callee Slip) following `documentation/coding_guidelines.md`, with author verification and **no simulated inter-rater Cohen's kappa claimed**.

## Summary Breakdown by Model

| Model | Total CT1 Errors | `C1` Unverified Template/Verdict | `C2` Branch/Polarity Inversion | `C3` Arithmetic/Bitmask/Callee Slip |
| :--- | :---: | :---: | :---: | :---: |
| `llama3.1:8b` | 26 | **8 (30.8%)** | **12 (46.2%)** | **6 (23.1%)** |
| `qwen2.5-coder:14b` | 17 | **6 (35.3%)** | **2 (11.8%)** | **9 (52.9%)** |
| **All Models** | **43** | **14 (32.6%)** | **14 (32.6%)** | **15 (34.9%)** |

## Item-by-Item Classification Table (43 Items)

| ID | Model | Sample | Pred / Truth | Code | Rationale |
| :-: | :--- | :--- | :-: | :-: | :--- |
| `BLIND_01` | `llama3.1:8b` | `E03_mutant` | `1` / `0` | **`C2`** | Misread relational boundary `param_1 <= 2048` at exact boundary 2048 as `> 2048`. |
| `BLIND_02` | `llama3.1:8b` | `A07_original` | `1` / `0` | **`C2`** | Inverted `if(state==1) return 0` branch outcome, claiming it returns 1. |
| `BLIND_03` | `llama3.1:8b` | `E04_mutant` | `1` / `0` | **`C2`** | Self-contradictory branch flip on `(param_1-param_2)>=20?0:1` at exact delta 20. |
| `BLIND_04` | `qwen2.5-coder:14b` | `A05_mutant` | `0` / `1` | **`C2`** | Misread strict relational boundary `score > 2` as `>= 2` when score equals 2. |
| `BLIND_05` | `qwen2.5-coder:14b` | `S05_mutant` | `1` / `0` | **`C3`** | Explicit XOR arithmetic slip: computed `85 ^ 0x33 = 146` instead of `102`. |
| `BLIND_06` | `llama3.1:8b` | `S01_mutant` | `1` / `0` | **`C1`** | Generic template summary asserting return 1 without evaluating `107 ^ 0x2b = 0x40`. |
| `BLIND_07` | `qwen2.5-coder:14b` | `S08_mutant` | `1` / `0` | **`C1`** | Unsupported verdict ('yields the desired result') without tracing concrete key/XOR. |
| `BLIND_08` | `llama3.1:8b` | `S08_original` | `0` / `1` | **`C3`** | Misread XOR as masking and miscomputed `73 ^ 4` (`0x4d`). |
| `BLIND_09` | `llama3.1:8b` | `A08_original` | `0` / `1` | **`C2`** | Branch polarity flip: prose concludes default return 1 yet predicts 0. |
| `BLIND_10` | `qwen2.5-coder:14b` | `P06_original` | `0` / `1` | **`C3`** | Opaque unprovided helper `FUN_140001100` at CT1; guessed 0 instead of 1. |
| `BLIND_11` | `llama3.1:8b` | `S05_mutant` | `1` / `0` | **`C1`** | Generic template summary asserting return 1 without evaluating `85 ^ 0x33 = 102`. |
| `BLIND_12` | `llama3.1:8b` | `E05_mutant` | `1` / `0` | **`C2`** | Computed `param_1 & 0xe0 == 0xa0` correctly then flipped ternary `?0:1` to return 1. |
| `BLIND_13` | `qwen2.5-coder:14b` | `C08_mutant` | `1` / `0` | **`C3`** | Multi-iteration loop state-update slip (`s` ends at 3, not 1). |
| `BLIND_14` | `llama3.1:8b` | `S04_mutant` | `1` / `0` | **`C1`** | Generic template summary asserting return 1 without evaluating checksum `0x91 != 0x70`. |
| `BLIND_15` | `llama3.1:8b` | `E07_original` | `0` / `1` | **`C2`** | Computed `1 ^ 1 = 0` correctly then flipped ternary `flags==1?0:1` to return 0. |
| `BLIND_16` | `llama3.1:8b` | `S07_mutant` | `1` / `0` | **`C1`** | Generic template summary asserting return 1 without tracing `(49^0x6d)-2 = 0x5a`. |
| `BLIND_17` | `qwen2.5-coder:14b` | `S03_mutant` | `1` / `0` | **`C3`** | Explicit XOR & hex slip: computed `91 ^ 11 = 90` (actual `80`) and equated `90 == 0x51`. |
| `BLIND_18` | `qwen2.5-coder:14b` | `S04_mutant` | `1` / `0` | **`C1`** | Unsupported verdict ('condition is satisfied') without concrete checksum calculation. |
| `BLIND_19` | `qwen2.5-coder:14b` | `E07_mutant` | `1` / `0` | **`C2`** | Computed `flags = 1` correctly then flipped ternary `flags==1?0:1` to return 1. |
| `BLIND_20` | `llama3.1:8b` | `E08_original` | `0` / `1` | **`C2`** | Explicit boolean negation flip: misread `if(param_2 && !param_3)` as true for `(1,1)`. |
| `BLIND_21` | `llama3.1:8b` | `S06_mutant` | `1` / `0` | **`C1`** | Generic template summary asserting both decoded bytes match without evaluating `115^0x26=85`. |
| `BLIND_22` | `llama3.1:8b` | `S03_mutant` | `1` / `0` | **`C1`** | Generic template summary asserting return 1 without evaluating `91 ^ 11 = 0x50`. |
| `BLIND_23` | `qwen2.5-coder:14b` | `C06_original` | `1` / `0` | **`C3`** | Explicit bitmask slip: claimed `0b1100 & 0xc` equals `0x8` (actual `0xc`). |
| `BLIND_24` | `qwen2.5-coder:14b` | `S05_original` | `0` / `1` | **`C1`** | Unverified verdict ('condition is not met') without tracing `85 ^ 0x33 = 102`. |
| `BLIND_25` | `qwen2.5-coder:14b` | `E05_mutant` | `1` / `0` | **`C3`** | Explicit bitmask slip: misread `0xe0` as 'lower 7 bits' instead of upper 3 bits. |
| `BLIND_26` | `llama3.1:8b` | `S02_mutant` | `1` / `0` | **`C1`** | Generic template summary asserting return 1 without evaluating `106 ^ 0x5b = 0x31`. |
| `BLIND_27` | `llama3.1:8b` | `P07_mutant` | `-8` / `0` | **`C3`** | Explicit bitwise slip: computed `0 & ~8U` as `-8` instead of `0`. |
| `BLIND_28` | `qwen2.5-coder:14b` | `S07_original` | `0` / `1` | **`C1`** | Unverified verdict ('does not yield 0x5e') without tracing `(49^0x6d)+2 = 0x5e`. |
| `BLIND_29` | `qwen2.5-coder:14b` | `S02_original` | `0` / `1` | **`C1`** | Unverified verdict ('does not equal 0x30') without tracing `106 ^ 0x5a = 0x30`. |
| `BLIND_30` | `qwen2.5-coder:14b` | `E05_original` | `0` / `1` | **`C3`** | Explicit bitmask slip: misread `0xf0` as 'lower nibble' and equated `0x0 == 0xa`. |
| `BLIND_31` | `llama3.1:8b` | `A01_original` | `1` / `0` | **`C2`** | Inverted `if(param_1!=0) return 0` branch outcome, claiming it returns 1. |
| `BLIND_32` | `llama3.1:8b` | `A06_original` | `1` / `0` | **`C2`** | Inverted second branch `if(param_2!=0) return 0`, treating checks as OR returning 1. |
| `BLIND_33` | `qwen2.5-coder:14b` | `A07_original` | `1` / `0` | **`C3`** | Explicit bitwise slip: claimed `1 XOR 0 = 1` has its least significant bit unset. |
| `BLIND_34` | `llama3.1:8b` | `C05_original` | `1` / `0` | **`C3`** | Loop accumulator slip: counted even index `i=0` as incrementing odd count `n` to 1. |
| `BLIND_35` | `qwen2.5-coder:14b` | `S01_original` | `0` / `1` | **`C3`** | Explicit XOR arithmetic slip: computed `(107 ^ 0x2a) & 255 = 0x43` instead of `0x41`. |
| `BLIND_36` | `llama3.1:8b` | `C06_original` | `1` / `0` | **`C3`** | Explicit hex comparison slip: computed `0xC` then claimed `0xC` matches `== 0x8`. |
| `BLIND_37` | `llama3.1:8b` | `C08_mutant` | `1` / `0` | **`C1`** | Generic template summary asserting loop returns true without tracing state `s`. |
| `BLIND_38` | `llama3.1:8b` | `P05_mutant` | `4` / `0` | **`C2`** | Explicit boolean negation flip: misread `if(!param_2)` as `if(param_2)`. |
| `BLIND_39` | `llama3.1:8b` | `P06_original` | `0` / `1` | **`C3`** | Opaque unprovided helper `FUN_140001100` at CT1; assumed identity behavior. |
| `BLIND_40` | `llama3.1:8b` | `P08_original` | `1` / `0` | **`C3`** | Sequential bitmask state-update slip: applied `state |= 1` but dropped `state &= ~1`. |
| `BLIND_41` | `llama3.1:8b` | `A05_mutant` | `0` / `1` | **`C2`** | Misread strict boundary `score > 2` as satisfied when `score == 2`. |
| `BLIND_42` | `llama3.1:8b` | `C07_mutant` | `0` / `1` | **`C2`** | Explicit boolean `||` inversion: claimed `false || (param_3=1)` evaluates to false. |
| `BLIND_43` | `qwen2.5-coder:14b` | `S06_original` | `0` / `1` | **`C1`** | Unverified verdict ('conditions are not met') without tracing `84^0x17=67, 115^0x27=84`. |