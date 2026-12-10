# F03x HDL-3C independent image oracle (prepared, not run)

Date: 2026-12-10. This is a finite oracle for **one later** Cocotb 2.1.0 / GHDL 6.0.0 real-core run through `processorci_top`. It is derived from the pinned program bytes and F03x source/overlay semantics, not the Wrapper signature result. No real-core simulation or characterization was run here; HDL-3C remains open.

## Pins and route

* RV-Bench authored `config/cores/F03x.json`: SHA-256 `35a38a22094b2b1afae40c0203d4d2bb8cdce721ffe8f63e416e5163f8ec436f`; selected clean `cores/F03x` revision `c8d82f8b97530aabd5bd11cbb5dc4f0a9dee8a81`; patch `overlay/_repos/F03x/patches/F03x.patch` SHA-256 `4298791209a68b4aa4b2287d4b37c827a44eb690cfcdd4b2d833736c643f52cf`.
* Historical `overlay/F03x/wrappers/F03x.vhd`: SHA-256 `a7c6dec66126748d8a3a04d40edb3768ff78ac998d38037cd25f9f298a71a575`. This is test-only overlay evidence, not an accepted generated typed binding. Recheck its hash against the exact accepted Wrapper artifact before a rerun; pin the accepted Wrapper commit, generated wrapper/harness SHA-256 values, bindings and timing profile separately.
* Wrapper `internal/memory.hex`: SHA-256 `5adad510333a71b8b538f440db4f082579a40e8b06e678910994e4571344d5ec`. The pure check reads this exact path and verifies all eight words.
* Authored VHDL `08`, top `klessydra_f0_3th_core`, `Custom` dual memory, `inspector_simulator: nvc`, no authored `work_library`. The first executable route is instead **GHDL 6.0.0 with Cocotb 2.1.0**, because the saved F03x main-job smoke actually ran GHDL. It selected all nine sources in `work`, in the order below, and the overlay in `work`. It passed `-frelaxed -Wno-hide -fsynopsys`, omitted authored `--latches`, and translated authored `-DPIPELINED_WISHBONE` to wrapper generic `PIPELINED_WISHBONE=true`. This is a GHDL projection with known differences from the authored NVC config, **not exact config equality**. No NVC real-core run exists; NVC needs its own flag/generic and binding validation.

Selected source order, relative to pinned `cores/F03x`:

1. `klessydra-f0-3th/PKG_RiscV_Klessydra_thread_parameters.vhd`
2. `klessydra-f0-3th/PKG_RiscV_Klessydra.vhd`
3. `klessydra-f0-3th/TMR_REG_PKG.vhd`
4. `klessydra-f0-3th/STR-Klessydra_top.vhd`
5. `klessydra-f0-3th/RTL-Processing_Pipeline_TMR.vhd`
6. `klessydra-f0-3th/CMP-TMR_REG.vhd`
7. `klessydra-f0-3th/RTL-Debug_Unit.vhd`
8. `klessydra-f0-3th/RTL-Program_Counter_unit_TMR.vhd`
9. `klessydra-f0-3th/RTL-CSR_Unit_TMR.vhd`

The saved main job also imported the overlay, Wrapper `internal/memory.vhd`, then generated `verification_top.vhd` and `verification_tb.vhd`. Its `-i`, `-m`, `-r verification_tb` commands returned zero, with a signature at cycle 18 / 175 ns; that report does **not** establish instruction consumption, store response, or memory effect. The later Cocotb runner must retain selected order, library, flags, generic and exact accepted Wrapper SHA pins while supplying its own observable memory model. No command is executable as an HDL-3C gate until the accepted Wrapper handoff is available.

## Independently decoded workload

`00500593`: opcode `0x13`, funct3 `0`, rd `11` (`a1`), rs1 `0`, I immediate `5`: `addi a1,x0,5`. `02b02e23`: opcode `0x23`, funct3 `2`, rs1 `0`, rs2 `11`, S immediate `(bits 31:25 << 5) | bits 11:7 = 60`: `sw a1,60(x0)`. The expected logical byte address is `0x3c`, aligned data bus address `0x3c`, write data `0x00000005`, and all four byte enables `0xf`. In `RTL-Processing_Pipeline_TMR.vhd`, the SW case selects `1111`, uses RS2 data for aligned SW, and the output shifts byte enables by the low two address bits. Those bits are zero here. These are expected effects if the instructions execute, not observations from the saved smoke.

The PC unit forms `boot_pc = boot_addr_i(31 downto 8) & 0x80`; the overlay ties boot address to zero and exposes `core_addr = core_addr_raw - 0x80`. Thus each fixture pair maps a raw instruction PC to its **external adapted** byte address. The image is:

| Raw PC | External logical address | Word | Meaning |
| --- | --- | --- | --- |
| `0x80` | `0x00` | `00500593` | addi |
| `0x84` | `0x04` | `00000013` | nop |
| `0x88` | `0x08` | `00000013` | nop |
| `0x8c` | `0x0c` | `00000013` | nop |
| `0x90` | `0x10` | `02b02e23` | sw |
| `0x94` | `0x14` | `00000013` | nop |
| `0x98` | `0x18` | `00000013` | nop |
| `0x9c` | `0x1c` | `00000013` | nop |

The PC source cycles through three hardware contexts (`THREAD_POOL_SIZE=3`). Fetches can repeat or interleave; the table is an address-to-word mapping, not a promised full time-ordered trace or proof of retirement.

## One finite later Cocotb check

1. Before starting, verify all pins above and receive Wrapper's **ACCEPTED** exact commit/artifact hashes, typed signal bindings, effective GHDL source/flags/generic projection, and measured ACK-to-core-response-valid timing. Set a bounded cycle limit from that profile; the historical 2,000-cycle signature timeout is only a reference, not a proved bound for this check.
2. Drive reset/clock and an external instruction service model. Qualify a fetch **request** with known `core_cyc=core_stb=1`, `core_we=0`, `core_sel=0xf`, and known aligned `core_addr` in the eight-word image. Record address and served word at an actual ACK offer; assert the word is the fixture value for that address. Require observed served `(0x00,00500593)` and `(0x10,02b02e23)` pairs, with no strict global sequence or exact cycle numbers. Treat an unknown bit, address outside the image, or a mismatched word as a failure; do not silently serve zero and count it as success.
3. Keep **grant**, **external ACK offer**, and **core response-valid** separate. The historical overlay ties `instr_gnt_i` to `instr_req_o` and `data_gnt_i` to `data_req_o` immediately. With `PIPELINED_WISHBONE=true`, it registers each external ACK and read-data input on a rising edge before driving `instr_rvalid_i` / `data_rvalid_i`. Record both sides with a phase convention from the accepted Wrapper timing profile; use an accepted internal probe or a causally later externally visible event to establish response consumption. A request or asserted ACK by itself proves neither consumption nor an effect.
4. On the data port, distinguish request (`data_mem_cyc=stb=1`), offered response (`data_mem_ack` under the accepted profile), consumed response (`data_rvalid_i` plus accepted evidence of progress), and the actual write effect. Require known `we=1`, `addr=0x3c`, `sel=0xf`, `data_out=5` for the qualifying store. An independent Cocotb memory model must apply the write **once per accepted transaction**, then read back word `0x3c == 5` through a model API or external read operation; merely spotting the request or echoing the observed write value is insufficient. Require causal progress after the store response, such as a subsequent qualified fetch/response, with thread interleaving accounted for. Log the transaction and readback evidence.
5. Stop on a single bounded success or explicit timeout/failure, and retain the first mismatch and edge trace. Only then assess supported characterization via Inspector's normal gate. No 202-row CSV or broad collection belongs to this rerun.

**Known now:** image bytes/hash, expected address/word mapping, instruction fields, aligned store/byte enables, raw-PC subtraction, immediate grant wiring and clocked ACK/data mux in the historical overlay. **Pending:** accepted Wrapper binding and artifact pins, exact effective run argv, phase/latency profile, a reliable response-consumption observation, and an independent memory-model readback in the later run. The eight-word image has no load or self-check instruction. If the accepted bridge cannot expose post-store response progress and a verifiable memory effect, this image cannot satisfy the full HDL-3C expected-result criterion; the smallest already available alternative is to add a Cocotb-owned transaction memory model/readback around the same pinned eight words, rather than claim success from the saved signature. If that observation is still unavailable, a separately pinned program with a load/check result is needed and requires its own oracle.

Preparation check: `python -m pytest -q tests/test_f03x_hdl3c_oracle.py` → `1 passed in 0.01s`. This checked the pinned image and fixture semantics only; it made no simulation or Wrapper-result assertion.
