# ISA 0B target metadata: read-only readiness evidence

Audit on 2026-12-10 against ISA plan §13, 0B (`/home/gabcro/Code/Processor_CI/processor_ci_inspector_refactoring_plans/inspector_isa_discovery_implementation_plan.md`) and accepted [ISA 0A corpus audit](isa_test_corpus_audit.md), accepted at Inspector `68ee9449a089cf778abd5b0d643d0167eab4775d`. This is a five-case prerequisite sample, **not** the 0B metadata fixtures, validation, execution, or acceptance. No build, Sail run, simulation, or collection-wide artifact scan was performed.

## Pins and bounds

ProcessorCI Tests: `/home/gabcro/Code/Processor_CI/processor_ci_tests`, branch `riscv-dv_integration`, HEAD `adb5029e0a8be5593b0080f5aebb9f50f54ce089`. The checkout has unrelated pre-existing riscv-dv/doc changes. The sampled `tests/*/basic/package_src/*.S`, `tools/basic_cases.py`, `tools/build_basic_sail.py`, `tools/build_advanced.py`, and `riscv_test_runner/core/{package,serial_package}.py` were clean against HEAD. `build/basic-sail` is ignored; HEAD does **not** pin its outputs. These exact existing JSON/ELF pairs are pinned by SHA-256 below; paths are relative to the Tests root.

| Case (`build/basic-sail/<case>`) | JSON SHA-256 | ELF SHA-256 |
|---|---|---|
| `RV32I-add` | `71d9c668bb7eaf120546e409536fd4b87f665c7df02d0cf8182a56dca24c9ffd` | `602809a199bb629cdf656c29298f9ca3b73453bd5afefe37cc3c7aec11959ab3` |
| `RV32M-div` | `74f8d2abb8e85a49b0cca211ea38066170949a7fa0cc6bc8b87f00e9bcde167d` | `5b755e98c3430fcfea3b357e3d25ce3707d0427d33c664e9bca2a76d45565854` |
| `RV32I-sw` | `911a1c4896630621f059613afdfef7817e05086dccb5603a025a37896c1d0ea8` | `78768cee62dbf5e711b252099cd64af49de8baec35ea6fe3dd7c2f93fbaf43e7` |
| `RV64I-ld` | `3af3fe9582b3f3935144ad9c72d34dc0bbaa30d0d4b6d2c20b54392804359a9b` | `8ff65748297f1ff5bf6a680d50b5a04275aa4c9420f690b8069796d60fd4f767` |
| `RV32C-c.addi` | `b4b861d699b518dd72aae5a35496dd93282d5107cc3376536364f5dfc05b3d07` | `09c4a43694c19ef70f2ad2f68bf003279de2d13a2a602cb9c686b1ac22d72fcb` |

## Field-by-field evidence

The build script compiles each tracked package source with `-Ttext=0x80000000 --no-relax`, selects the **first** disassembly line matching mnemonic and 16/32-bit width, obtains ELF LOAD segments and the `tohost` symbol, and records a Sail-success flag. The JSON omits the matching line's PC, its count, data symbols, and a reset recipe. The following PCs and data addresses were read from the pinned ELFs with `riscv64-elf-objdump -M no-aliases -d` and `riscv32-unknown-elf-nm`; each listed target opcode had one mnemonic-and-opcode match in that ELF disassembly. This is static identity evidence only; dynamic occurrence remains unknown.

| Case / tracked source | Linked target PC; opcode, length | Setup → target → extraction; address evidence | Sentinel / reference / completion |
|---|---|---|---|
| `RV32I-add`, `package_src/add.S` | `0x80000008`; `00730533`, 32 bits | `t1=5`, `t2=7` → `add a0,t1,t2` → compare `a0` with 12; no data operand. | Pre-target `a0` is **not initialized** in source; expected `a0=12` in JSON. `tohost=0x800010a8`; common report writes 1 or 3, then clears upper word. |
| `RV32M-div`, `package_src/div.S` | `0x80000008`; `02734533`, 32 bits | `t1=-13`, `t2=5` → `div a0,t1,t2` → compare with -2. | Pre-target `a0` is **not initialized**; JSON `expected_a0=0xfffffffe`. `tohost=0x800010a8`; same report path. |
| `RV32I-sw`, `package_src/sw.S` | `0x80000010`; `00732023`, 32 bits | `scratch=0x8000104c`, initialized `0x12345678`; load address and `t2=0xdeadbeef` → `sw t2,0(t1)` → `lw a0,0(t1)` and compare. Target effect is four bytes at scratch, but JSON omits that address and expected memory bytes. | Initial scratch differs from target result, so skipping `sw` should fail if the later load works. JSON `expected_a0=0xdeadbeef`; `tohost=0x800010b8`. A failed `lw` or branch also affects the self-check. |
| `RV64I-ld`, `package_src/ld.S` | `0x80000008`; `00033503`, 32 bits | `fp_double=0x80001080`, initialized `0x0123456789abcdef`; `la t1,fp_double` → `ld a0,0(t1)` → compare 64-bit value. | Pre-target `a0` is **not initialized**; JSON expected value is `0x0123456789abcdef`. `tohost=0x800010c0`; RV64 case still reports via two 32-bit stores. |
| `RV32C-c.addi`, `package_src/c.addi.S` | `0x80000002`; `0509`, **16 bits** | `li a0,5` assembles as 16-bit `c.li` at entry → `c.addi a0,2` → compare with 7. Subsequent report starts at `0x80000010`. | Distinct pre-target sentinel 5 and expected 7; `tohost=0x80001098`. This is a compressed, halfword-aligned target; no relocated-target fixture was inspected. |

All five JSON packages say `entry=0x80000000`, `oracle.type=selfcheck_tohost`, `pass_value=1`, failure rule `odd value greater than 1`, `completion.type=tohost_write`, `max_cycles=10000`, `reference_model=Sail 0.13.1`, `reference_validated=true`, and `hardware_execution=pending`. These are artifact claims, not a fresh Sail result. The source report path writes low word at `tohost` (`1` pass, `3` fail), writes zero at `tohost+4`, then loops. The package has sparse physical/virtual LOAD addresses and bytes; the host package parser fills zero bytes through each segment's memory size. `expected_a0` is a source-derived comparison value, not a separately recorded post-execution GPR trace.

`core/package.py` requires `stopped=True` and an eight-byte little-endian tohost value of 1 for `PASS`; zero before stop is inconclusive, odd values above 1 fail, even values are invalid, and timeout/trap are separate outcomes. `core/serial_package.py` requires a flat mapped RAM including entry and tohost, writes the **whole** RAM image to remove stale bytes, checks initial tohost zero, sets a controller stop address at `tohost >> 2`, and qualifies stop with an acknowledged write and status readback. It does not establish an Inspector Cocotb reset sequence or demonstrate independent core state between cases. The build script's mock checks only initial inconclusive and manually set pass status; its Sail claim is tied to the pinned ignored artifact, and no current DUT result is present.

## Contract questions for the coordinator

1. **Static identity:** Which Tests-owned metadata source will emit target PC, exact opcode and width, occurrence candidates, and a source/ELF hash relationship? The existing builder's first-match rule loses PC and silently collapses multiple same-mnemonic instances. A linked-PC fixture can use this sample, but the compressed case shows that `entry + 4*n` is invalid.
2. **Dynamic identity and boundaries:** What shared fetch/acceptance event identifies the target instance and records reset epoch, PC, occurrence, and clock phase? Which events delimit setup, target, self-check, and report stores so an extraction instruction is not timed as the target? A static unique match does not prove execution, and a branch/loop may revisit code.
3. **Expected effects:** Will the contract carry destination GPR and pre-target sentinel, memory access width/address/initial/expected bytes, and the source of each expected value? `add`, `div`, and `ld` lack an initialized destination sentinel; `sw` has a useful initial memory sentinel but its pass path depends on a later `lw`. The tohost status is a program-level oracle, not an independent target effect trace.
4. **Completion and reset:** Does Inspector stop on an acknowledged write to the lower tohost word, on eight-byte status readback, or another event? How are the second store, a missing write, a trap, timeout, and a reset between packages handled? The Tests serial adapter's RAM reload and controller stop do not specify a Cocotb reset/isolation guarantee.
5. **Relocation and fit:** Is the `0x80000000` entry and sparse LOAD layout usable on the intended wrapper, or must Tests relink/rebuild for a different reset PC/memory window and then regenerate all PC/address metadata? No relocated ELF or translated-address fixture is among these five artifacts. The compressed candidate is present; relocation readiness remains an exact gap.
6. **Timing eligibility:** Which validated observer provides GPR write completion for `add`/`div`/`ld`, and which memory-commit observer marks `sw`? If unavailable, these cases may still provide functional self-check evidence, but no target latency endpoint follows from tohost completion alone. A dedicated non-observable timing fixture and invalid-metadata rejection are still required by ISA 0B acceptance.

## Reproduction (read only)

From the Tests root, restrict inspection to the five listed stems; do not invoke `tools/build_basic_sail.py` because it rewrites sources and artifacts.

```sh
git rev-parse HEAD
git status --short --branch
sha256sum build/basic-sail/{RV32I-add,RV32M-div,RV32I-sw,RV64I-ld,RV32C-c.addi}.{json,elf}
riscv64-elf-objdump -M no-aliases -d build/basic-sail/RV32C-c.addi.elf
riscv32-unknown-elf-nm build/basic-sail/RV32I-sw.elf
```

For the other four cases, substitute the listed stem in the last two commands. Inspect `tools/build_basic_sail.py`, `tools/basic_cases.py`, `tools/build_advanced.py`, `riscv_test_runner/core/package.py`, and `riscv_test_runner/core/serial_package.py` at the pinned Tests HEAD to reproduce provenance and semantics. The five ignored outputs are usable only while their hashes match this table.
