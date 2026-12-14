# -*- coding: utf-8 -*-
"""
SCHR-Bench: Step 1B / Step 2 — Extract & Generate Normalized Stripped Contexts (CT1-CT3)
and Structural Transformation Templates (Obf0 - Obf3) for all 80 variants (40 pairs).

V4 Integrity Guarantees:
  - CT1: Normalized stripped C pseudocode (`FUN_140001140`, `param_1..3`, `FUN_140001100/1110`).
  - CT2: CT1 + pure authentic `objdump -d -M intel` PE64 (-O2) disassembly with all helper symbols
         anonymized (`<target>` -> `<FUN_140001140>`, `mock_add` -> `FUN_140001100`,
         `mock_remove` -> `FUN_140001110`). Zero synthetic pseudo-assembly or C-expression leaks.
  - CT3: CT2 + ABI register mappings (`ECX, EDX, R8D`), hex-to-decimal immediate lookup table,
         and static callee specifications. Zero `semantic_target` or `Functional Category` leaks.
"""

import json
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DATASET_DIR = (
    PROJECT_DIR / "dataset" / "SCHR_Bench_C_Functions"
    if (PROJECT_DIR / "dataset" / "SCHR_Bench_C_Functions").exists()
    else PROJECT_DIR / "Dataset_SCHR_Bench" / "SCHR_Bench_C_Functions"
)
RESULTS_DIR = (
    PROJECT_DIR / "results"
    if (PROJECT_DIR / "results").exists()
    else PROJECT_DIR / "Results"
)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def extract_c_body(c_path: Path):
    lines = c_path.read_text(encoding="utf-8").splitlines()
    helpers = []
    target_line = ""
    for line in lines:
        s = line.strip()
        if not s or s.startswith("/*") or s.startswith("#"):
            continue
        if "KEEP int target" in s:
            target_line = s
        else:
            helpers.append(s)
    return helpers, target_line


def apply_mba_substitution(body: str, p1: str, p2: str, p3: str) -> str:
    """
    Apply mathematically identity-preserving Mixed Boolean-Arithmetic (MBA)
    substitutions across comparison, XOR, OR, AND-NOT, and relational operators
    (handles both spaced and unspaced C formatting).
    """
    mba = body
    # 1. Zero-comparison identities (works with or without whitespace)
    mba = re.sub(r"!=\s*0\b", f"!= (({p2} & ~{p2}) | 0x0)", mba)
    mba = re.sub(r"==\s*0\b", f"== (({p3} ^ {p3}) & 0xff)", mba)
    # 2. Bitwise XOR identity: (x ^ k) == ((x | k) - (x & k))
    mba = re.sub(
        rf"\(\s*{re.escape(p1)}\s*\^\s*(0x[0-9a-fA-F]+|\d+)\s*\)",
        rf"(({p1} | \1) - ({p1} & \1))",
        mba,
    )
    # 3. Bitwise OR-1 identity: x | 1 == ((x ^ 1) + (x & 1))
    mba = re.sub(
        rf"\b{re.escape(p1)}\s*\|\s*1\b",
        f"(({p1} ^ 1) + ({p1} & 1))",
        mba,
    )
    # 4. Bitwise AND-NOT-1 identity: x & ~1 == ((x | 1) - 1)
    mba = re.sub(
        rf"\b{re.escape(p1)}\s*&\s*~\s*1\b",
        f"(({p1} | 1) - 1)",
        mba,
    )
    # 5. Relational MBA subtraction identities: a >= b <=> (a + (~b) + 1) >= (c ^ c)
    mba = re.sub(
        rf"\b{re.escape(p1)}\s*>=\s*{re.escape(p2)}\b",
        f"(({p1} + (~{p2}) + 1) >= ({p3} ^ {p3}))",
        mba,
    )
    mba = re.sub(
        rf"\b{re.escape(p1)}\s*>\s*{re.escape(p2)}\b",
        f"(({p1} + (~{p2}) + 1) > ({p3} ^ {p3}))",
        mba,
    )
    return mba


def to_ghidra_stripped_pseudocode(sid: str, variant: str, helpers: list, target_line: str, obf_level: int = 0) -> str:
    """
    Transform C source into a normalized decompiler-style stripped pseudocode representation (CT1).
    - Strips function name `target` -> `FUN_140001140`
    - Strips parameter names `a, b, c` -> `param_1, param_2, param_3`
    - Strips static helper names (`mock_add` -> `FUN_140001100`, `mock_remove` -> `FUN_140001110`)
    """
    body_match = re.search(r"target\s*\([^)]*\)\s*\{\s*(.*)\s*\}", target_line)
    raw_body = body_match.group(1) if body_match else target_line
    raw_body = re.sub(r"\(void\)\s*[abc]\s*;", "", raw_body).strip()

    raw_body_stripped = raw_body.replace("mock_add", "FUN_140001100").replace("mock_remove", "FUN_140001110")

    def repl_param(m):
        tok = m.group(0)
        return {"a": "param_1", "b": "param_2", "c": "param_3"}.get(tok, tok)

    body_p = re.sub(r"\b[abc]\b", repl_param, raw_body_stripped)

    if obf_level == 0:
        return (
            "/* Normalized Stripped Decompiler Representation: FUN_140001140 (PE64) */\n"
            "ulong FUN_140001140(int param_1, int param_2, int param_3)\n"
            "{\n"
            "  int iVar1;\n"
            "  uint uVar2;\n\n"
            f"  {body_p}\n"
            "}"
        )
    elif obf_level == 1:
        return (
            "/* Structural Obfuscation Regime Obf1_CFF: Control-Flow Flattening Dispatcher */\n"
            "ulong FUN_140001140(int param_1, int param_2, int param_3)\n"
            "{\n"
            "  int local_state = 0x37a1;\n"
            "  while (1) {\n"
            "    if (local_state == 0x37a1) { local_state = 0x59b2; }\n"
            "    else if (local_state == 0x59b2) {\n"
            f"      {body_p}\n"
            "      break;\n"
            "    }\n"
            "  }\n"
            "  return 0;\n"
            "}"
        )
    elif obf_level == 2:
        body_mba = apply_mba_substitution(body_p, "param_1", "param_2", "param_3")
        return (
            "/* Structural Obfuscation Regime Obf2_Sub: Mixed Boolean-Arithmetic Substitution */\n"
            "ulong FUN_140001140(int param_1, int param_2, int param_3)\n"
            "{\n"
            f"  {body_mba}\n"
            "}"
        )
    else:
        body_mba = apply_mba_substitution(body_p, "param_1", "param_2", "param_3")
        return (
            "/* Structural Obfuscation Regime Obf3_Combined: CFF + MBA + Opaque Predicate */\n"
            "ulong FUN_140001140(int param_1, int param_2, int param_3)\n"
            "{\n"
            "  uint local_dispatch = ((param_1 * (param_1 + 1)) & 1) ^ 0x7f01;\n"
            "  while (local_dispatch != 0x0) {\n"
            "    if (local_dispatch == 0x7f01) {\n"
            f"      {body_mba}\n"
            "    }\n"
            "    local_dispatch = 0x0;\n"
            "  }\n"
            "  return 0;\n"
            "}"
        )


def format_hex_annotations(expr: str) -> str:
    """Extract all 0x... hex constants in expression and annotate their exact decimal values."""
    hexes = re.findall(r"0x[0-9a-fA-F]+", expr)
    if not hexes:
        return "none"
    notes = [f"{h} = {int(h, 16)} (decimal)" for h in sorted(set(hexes))]
    return ", ".join(notes)


def anonymize_objdump(raw_objdump: str) -> str:
    """Strip any symbol names (`target`, `mock_add`, `mock_remove`) from objdump output."""
    cleaned = raw_objdump.replace("<target>", "<FUN_140001140>")
    cleaned = cleaned.replace("<mock_add>", "<FUN_140001100>")
    cleaned = cleaned.replace("<mock_remove>", "<FUN_140001110>")
    cleaned = re.sub(r"\bmock_add\b", "FUN_140001100", cleaned)
    cleaned = re.sub(r"\bmock_remove\b", "FUN_140001110", cleaned)
    return cleaned.strip()


def build_ct3_api_and_callee_spec(helpers: list, target_line: str) -> str:
    """
    Build Context Tier 3 (CT3): Enriched ABI Register, Constant & Callee Specifications.
    Strictly excludes any pair-level target descriptor, mutation hint, or functional category name.
    """
    body_match = re.search(r"target\s*\([^)]*\)\s*\{\s*(.*)\s*\}", target_line)
    raw_body = body_match.group(1) if body_match else target_line
    raw_body = re.sub(r"\(void\)\s*[abc]\s*;", "", raw_body).strip()
    imm_notes = format_hex_annotations(raw_body)

    specs = [
        "[Context Tier 3 — Enriched Win64 ABI Register, Constant & Callee Specifications]",
        "- Win64 Fastcall ABI Register Mapping: `param_1` = `ECX` (arg 1), `param_2` = `EDX` (arg 2), `param_3` = `R8D` (arg 3); return value in `EAX`/`RAX`",
        f"- Hex-to-Decimal Immediate Table: {imm_notes}",
    ]
    if helpers:
        specs.append("- Static Callee Specifications:")
        specs.append("  * `FUN_140001100(int state)` -> `return state | 1;`")
        specs.append("  * `FUN_140001110(int state)` -> `return state & ~1;`")
    return "\n".join(specs)


def main():
    manifest_path = DATASET_DIR / "ground_truth_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    objdump_path = DATASET_DIR / "disassembly_objdump_80.json"
    objdump_map = json.loads(objdump_path.read_text(encoding="utf-8")) if objdump_path.exists() else {}

    if len(objdump_map) < 80:
        raise RuntimeError(f"Expected 80 real objdump entries in {objdump_path}, found {len(objdump_map)}")

    records = []
    for item in manifest:
        sid = item["id"]
        for variant in ("original", "mutant"):
            skey = f"{sid}_{variant}"
            c_path = DATASET_DIR / "src" / f"{skey}.c"
            helpers, target_line = extract_c_body(c_path)

            ct1 = to_ghidra_stripped_pseudocode(sid, variant, helpers, target_line, obf_level=0)
            ct3_spec = build_ct3_api_and_callee_spec(helpers, target_line)

            obf1 = to_ghidra_stripped_pseudocode(sid, variant, helpers, target_line, obf_level=1)
            obf2 = to_ghidra_stripped_pseudocode(sid, variant, helpers, target_line, obf_level=2)
            obf3 = to_ghidra_stripped_pseudocode(sid, variant, helpers, target_line, obf_level=3)

            real_objdump = objdump_map.get(skey, {}).get("objdump_intel_O2", "")
            if not real_objdump:
                raise RuntimeError(f"Missing real objdump disassembly for {skey}")
            real_objdump_anon = anonymize_objdump(real_objdump)

            ct2_pure_objdump = (
                f"{ct1}\n\n; --- Compiled PE64 objdump -d -M intel (-O2 -s) ---\n{real_objdump_anon}"
            )

            records.append({
                "sample_key": skey,
                "id": sid,
                "variant": variant,
                "category": item["category"],
                "difficulty": item["difficulty"],
                "mutation_operator": item["mutation_operator"],
                "question": item["question"],
                "tests": item["tests"],
                "contexts": {
                    "CT1": ct1,
                    "CT2": ct2_pure_objdump,
                    "CT3": f"{ct2_pure_objdump}\n\n{ct3_spec}",
                },
                "obfuscated_ct1": {
                    "Obf0": ct1,
                    "Obf1_CFF": obf1,
                    "Obf2_Sub": obf2,
                    "Obf3_Combined": obf3,
                }
            })

    out_path = RESULTS_DIR / "decompiled_contexts_80.json"
    out_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[+] Built {len(records)} sanitized context records (CT1-CT3 with pure real objdump, zero leaks) at: {out_path}")


if __name__ == "__main__":
    main()
