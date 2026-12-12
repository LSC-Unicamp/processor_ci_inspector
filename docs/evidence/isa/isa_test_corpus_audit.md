# ISA 0A: ProcessorCI Tests basic corpus audit

Read-only inventory on 2026-12-10 for ISA plan §13, 0A (`/home/gabcro/Code/Processor_CI/processor_ci_inspector_refactoring_plans/inspector_isa_discovery_implementation_plan.md`). This is asset evidence, not an execution result, ISA support assertion, or timing measurement.

## Revision and scope

- Inspector worktree `gabcro/inspector-isa0a-audit` began clean at `ebdbbccdab5093bbbb55892767997b3dc45e731a`. This document is its only intended change; the final audit commit is recorded by the worktree history.
- ProcessorCI Tests at `/home/gabcro/Code/Processor_CI/processor_ci_tests`: branch `riscv-dv_integration`, HEAD `adb5029e0a8be5593b0080f5aebb9f50f54ce089`, ahead of upstream by two commits. Its working tree had **31 pre-existing changes** (modified docs and riscv-dv code, untracked examples/reports). This audit did not modify it. Counts below read the working tree; they are reproducible at this snapshot, but HEAD alone does **not** pin those dirty files. The counted `tests/*/basic` files and `tools/basic_cases.py` appeared unchanged in `git status --short`; ignored `build/basic-sail` artifacts are outside the revision pin.
- Scope: `tests/RV*/basic/{src,memory,reference,package_src}` plus read-only runner/build documentation. Other test levels, ACT4, riscv-dv, and third-party trees are excluded.

## Reproduce the inventory

From the Tests root, run the following read-only commands. A *word* means a nonblank, non-comment line; a *paired* legacy case has at least one word in both hex files with the same filename. This is a structural gate, not proof that the program or expected value is correct.

```sh
git rev-parse HEAD
git status --short --branch
python - <<'PY'
from pathlib import Path
for b in sorted(Path('tests').glob('RV*/basic')):
    def files(folder, pattern): return sorted((b/folder).glob(pattern))
    src, mem, ref, pkg = files('src','*.s'), files('memory','*.hex'), files('reference','*.hex'), files('package_src','*.S')
    if not (src or mem or ref or pkg): continue
    def words(p): return [x.strip() for x in p.read_text().splitlines() if x.strip() and not x.lstrip().startswith('#')]
    paired = sum(bool(words(m)) and bool(words(b/'reference'/m.name)) for m in mem)
    print(b.parent.name, len(src), len(mem), len(ref), paired, len(pkg))
PY
```

Columns below are source `.s`, instruction memory `.hex`, reference `.hex`, nonempty memory/reference pairs, and dedicated package source `.S`. The filename stem after the numeric prefix is the identifiable legacy instruction form; package sources use the target mnemonic directly. Counts are individual assets, not operand-case coverage or specification completeness.

| XLEN / group | src | memory | reference | paired | package source | Identifiable legacy forms |
|---|---:|---:|---:|---:|---:|---|
| RV32I | 43 | 43 | 43 | 40 | 38 | addi, sw, slti, sltiu, xori, ori, andi, slli, srli, srai, lui, auipc, jal, jalr, beq, bne, blt, bge, bltu, bgeu, lb, lh, lw, lbu, lhu, sb, sh, add, sub, sll, slt, sltu, xor, srl, sra, or, and, fence, ecall, ebreak; timeout, forwarding, forwarding-lw are scenarios rather than forms |
| RV32M | 8 | 8 | 8 | 8 | 8 | mul, mulh, mulhsu, mulhu, div, divu, rem, remu |
| RV32A | 11 | 11 | 11 | 0 | 11 | lr.w, sc.w; nine `amo*.w` forms (swap, add, xor, and, or, min, max, minu, maxu) |
| RV32C | 20 | 20 | 20 | 20 | 34 | c.addi, li, lw, sw, j, jal, jr, jalr, and, or, andi, mv, sub, add, slli, srli, srai, lui, beqz, bnez (legacy filenames omit the dot) |
| RV32F / D | 20 / 20 | 20 / 20 | 20 / 20 | 0 / 0 | 26 / 26 | FP load/store, arithmetic, sign, min/max, convert, move, compare/class forms; many legacy stems omit the mnemonic dot |
| RV32Zicsr | 6 | 6 | 6 | 0 | 6 | csrrw, csrrs, csrrc, csrrwi, csrrsi, csrrci |
| RV32Zba / Zbb / Zbc / Zbkb / Zbs | 0 | 0 | 0 | 0 | 3 / 18 / 3 / 5 / 8 | package source only; examples `sh1add.S`, `andn.S`, `clmul.S`, `pack.S`, `bset.S` |
| RV32Zve32f / 32x / 64d / 64f / 64x | 0 | 0 | 0 | 0 | 66 / 259 / 29 / 6 / 11 | package source only; filename identifies vector operation and operand form, e.g. `vadd.vv.S` |
| RV64I | 12 | 12 | 12 | 0 | 12 | addiw, slliw, srliw, sraiw, addw, subw, sllw, srlw, sraw, lwu, ld, sd; RV64 deltas, not a copy of RV32I |
| RV64M | 5 | 5 | 5 | 0 | 5 | mulw, divw, divuw, remw, remuw; RV64 word forms only |
| RV64A | 11 | 11 | 11 | 0 | 11 | lr.d, sc.d; nine `amo*.d` forms |
| RV64F / D | 4 / 6 | 4 / 6 | 4 / 6 | 0 / 0 | 4 / 6 | 64-bit integer convert/move forms |
| RV64Zve64x | 0 | 0 | 0 | 0 | 4 | package source only; 64-bit vector indexed load/store forms |
| **Total (23 groups)** | **166** | **166** | **166** | **68** | **599** | |

All 166 legacy src/memory/reference filenames match within their group, with no missing counterpart or duplicate stem. That does **not** imply 166 usable tests: 87 memory files and 95 reference files have no hex words; 65 legacy sources have no assembly instructions beyond comments. RV32I has three empty memory files (`fence`, `ecall`, `ebreak`); RV32A has 11 nonempty memories but placeholder references; all RV64 legacy memories are placeholders. RV32C and RV32M account for 28 of the 68 paired cases, RV32I for 40. Identical reference bytes occur across different forms (for example `RV32I/basic/reference/007-slli.hex` and `029-sll.hex`); identical expected values are not duplicate instruction coverage. A separate package source sometimes targets the same mnemonic as a legacy case, but has a distinct oracle and must not be counted as a second form.

## Formats and runner coupling

- Legacy `src/NNN-name.s` is human-readable assembly. `memory/NNN-name.hex` contains one 32-bit instruction word per line; `reference/NNN-name.hex` contains expected 32-bit memory words, with no address field. Example `RV32I/basic/src/027-add.s` sets `a1`, executes `add`, then stores to `60(zero)`; its memory has three words and reference is `0000000a`. The legacy source has no machine-readable target address, target occurrence, setup classification, or completion metadata.
- `riscv_test_runner/core/runner.py` sorts and zips memory/reference filenames after checking **only list lengths**, loads words from address zero through configured breakpoint, calls `execute_until_stop`, then reads reference words backward from the breakpoint. `config.json` sets `basic_breakpoint: 60` for the configured groups. `ProcessorCITest` requires the serial `ProcessorCIInterface`, module sync, accumulator load, and a connected implementation. Consequently a same-count mispair is possible, empty reference can report a vacuous pass, and the legacy runner is coupled to its board/stop/memory contract. It does not establish independent reset isolation between cases; the integration phase must test reset or fresh-process behavior.
- `package_src/<mnemonic>.S` is a separate self-checking program. It initializes operands, compares a result, writes pass `1` or failure `3` to `tohost`, and loops. `tools/basic_cases.py` supplies `(group, target, march, expected, body)` cases. `tools/build_basic_sail.py` describes compilation, target-opcode matching in ELF disassembly, Sail validation, and generation of `build/basic-sail/*.json` packages with entry, segments, ISA, target mnemonic/opcode, oracle, completion and cycle bound. Existing `build/basic-sail` packages (599 JSON files observed) are ignored generated artifacts, not tracked revision-pinned assets. The package source count of 599 is therefore a source inventory, not independently validated runnable package coverage at this pin. No linked target PC/instance is present in the source; ISA 0B must derive and verify it from compiled artifacts.

## Manual samples and limits

| Sample | Target and setup/extraction | Sentinel/reference and address evidence |
|---|---|---|
| `tests/RV32I/basic/src/027-add.s` | `addi a1,zero,5`, then `add a1,a1,a1`; trailing `sw` extracts result. | `reference/027-add.hex` is `0000000a`; store address `60(zero)` is explicit, target PC is not. `package_src/add.S` instead checks `a0` against 12 and writes `tohost`; these are separate operand cases. |
| `tests/RV32I/basic/src/001-sw.s` | Setup `addi a1,zero,10`; `sw a1,60(zero)` is target and observable effect. | Reference is `0000000a`; write address 60 is explicit, but no target-instance metadata. Package `sw.S` checks scratch memory with a later `lw`, so extraction depends on another instruction. |
| `tests/RV32M/basic/src/004-div.s` | `li a1,20`, `li a2,3`, `div a3,a1,a2`, then `sw a3,60(zero)`. | Reference `00000006`; `memory/004-div.hex` has instruction words, but no target PC. Package `div.S` uses -13/5, checks -2 in `a0`, then writes tohost. |
| `tests/RV64I/basic/src/010-ld.s` and `package_src/ld.S` | Legacy source is comment-only and memory is empty; package loads from `fp_double` into `a0` and compares with `0x0123456789abcdef`. | Legacy reference is comment-only. Package has a meaningful 64-bit self-check and tohost sentinel, but source has no linked target PC or physical address of `fp_double`/`tohost`. |
| `tests/RV64M/basic/src/000-mulw.s` and `package_src/mulw.S` | Legacy source has `li`, `mulw`, store but memory/reference are empty; package checks 6×7 = 42 and tohost. | A target mnemonic and setup are identifiable, but legacy pair is unusable; target address requires linking. |

The samples show why the form name alone is insufficient: an `add` result may be observed by a later store, while `sw` needs a later load or memory observation; package self-checks add branch, report-store, and tohost requirements. An ignored target instruction can sometimes leave a stale register/memory value matching a weak expected result; sentinel adequacy and independent reference truth need case-level verification. No simulation, build, or full test compilation was run for this audit.

## Remaining decisions

- **ISA 0B:** choose target-instance metadata and setup/extraction boundaries; derive linked PCs and data/tohost addresses from pinned ELF artifacts; define completion and reference decoding for both legacy words and package self-checks; cover memory effects, compressed/relocated instructions, and cases without an observable timing endpoint. Define reset/isolation requirements in the runner contract.
- **ISA 0C:** choose initial eligible integer groups, specification versions, and exact mandatory instruction forms/conditions. Decide whether RV32I base plus RV64 deltas and RV32M plus RV64 word forms share form membership; resolve M versus Zmmul and cross-group aliases without double counting. Classify package-only bit manipulation and vector groups, placeholders, and privileged/FP dependencies explicitly. This inventory supplies no completeness proof for any extension.
