# LICENSE-3B README and component-scope class review

Date: 2026-12-10. Inspector base: `49f577dc405ed6456d1d3cee63e5fd116c282eb7`. This is a read-only review of the fixed LICENSE-3B result, not a new collection or a main-ID promotion. The independent audit is `/home/gabcro/Code/Processor_CI/license_audit.csv`, SHA-256 `c502f09cf14834213fdb0f85f8c5fd28dc4d8abcca442f0b8a0b82d63ea096a6`. Current source root is `/home/gabcro/Code/Processor_CI/RV-Bench/cores`. The earlier source-identity verifier at `8d83db6` established equality of all cited survey/current files; this review additionally read the current files.

## Coverage and interpretation

The denominator is **34/34 differing supported rows** in this lane: 26 `readme_notice_unresolved`, four `no_applicable_processor_evidence`, and four `component_document_terms_unresolved`. It is a subset of the plan’s 110 differing supported rows, not the frozen 21-ID M1/M2 denominator or an accuracy rate. Every row below retains `new_main=∅`; current status is shown explicitly. “Safe exact notice candidate” means the current evidence gives a bounded path for a later reviewed matcher or exact notice recognition; it does not certify a changed main ID. “Unsupported rendering” means only a header or prose restriction was cited, with no applicable complete processor file for the current document matcher.

Audit paths below use the exact survey prefix `/run/media/gabcro/cum_starved_beast/RV-Bench-v1-release/rvbench-v1.3/work/_surveys/v1.3.1-checked-container/cores/`; append the displayed `folder/path` to reconstruct each audit `evidence_path`. Semicolon-separated paths are each listed. Hashes are SHA-256 of the corresponding current checkout bytes. README and nearer component paths are supplemental current evidence, not audit citations. All HEADs matched the disposition CSV. All 26 distinct checkouts had clean `git status --porcelain` except `darkriscv`, which had only untracked `obj_dir/`; no tracked changes were reported.

## Evidence groups

| Folder | Exact audit citations and current SHA-256 | Supplemental current notice / scope evidence | Classification and reason |
| --- | --- | --- | --- |
| `Baby-Risco-5` | `Baby-Risco-5/LICENSE` `548ac8343222ee991a06eeabfee0a1010a9bb229343c061819a319f98743090f`; `Baby-Risco-5/LICENSE-CC` `0eb022222f7a20fabfcb24943180ba034f9ae66ac59fb0699d97f6703e049a8e`; `Baby-Risco-5/LICENSE-MIT` `904759378bad179456f24cfddca0b537a58a06ec09114cbf3bdac72818371092` | `Baby-Risco-5/README.md` `4666053430ea3a208f0010c96c406236490fb71643fbcd13ad35be2df2705394` | **safe exact notice candidate**. README 44 assigns CERN-OHL-P-2.0 to project hardware, MIT to software, CC BY-SA 4.0 to documentation; three distinct root texts. |
| `Fuxi` | `Fuxi/LICENSE` `8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903` | `Fuxi/README.md` `1aba6259ab37c2d2c0e74bfb7134f3e4de925033d8f0bda0d2a231e8281563a6` | **unproven reference**. README 100–102 says “License GPLv3” for Fuxi processor; complete GPLv3 terms are present, but the notice does not resolve only versus or-later expression. |
| `Grande-Risco-5` | `Grande-Risco-5/LICENSE` `548ac8343222ee991a06eeabfee0a1010a9bb229343c061819a319f98743090f`; `Grande-Risco-5/LICENSE-CC` `0eb022222f7a20fabfcb24943180ba034f9ae66ac59fb0699d97f6703e049a8e`; `Grande-Risco-5/LICENSE-MIT` `c58649e6342303b635cefe18d8d2d396da5f11d72da1437020784d42d30ce098` | `Grande-Risco-5/README.md` `c81505e790bf77675c7e9832bf578e831a3481447b98d67de3dfadc95039a7ed`; `Grande-Risco-5/README_pt.md` `56b272c68a58d1910b3e3c6c4781a501c97a3c192b464d87f81806be91eebea7` | **safe exact notice candidate**. English README 65–70 and Portuguese README 63–66 assign CERN-OHL-P-2.0 to project hardware, MIT to software, CC BY-SA 4.0 to documentation. |
| `NaxRiscv` | `NaxRiscv/src/main/scala/naxriscv/execute/LoadPlugin.scala` `abf71bc07bfce172ab5e59ef20d24447854cf20631b6c6a3fe39bef7f920e968` | `NaxRiscv/README.md` `6e56befcdb39a870d65a8c1132055e8ee92ae01f98de402ed016853acab15eac` | **unsupported rendering**. Audit cites a selected Scala source header with SPDX-License-Identifier: MIT. No applicable complete processor license file is cited; header-only evidence is outside this document matcher. **No applicable cited complete processor file.** |
| `OpenPiton_Ariane` | `OpenPiton_Ariane/piton/design/chip/tile/ariane/core/include/riscv_pkg.sv` `eff3b3a79ad3656f5586e3d46a26415a9da57ac907e6a3a9b4055f8304f0e921` | `OpenPiton_Ariane/README.md` `033d492ab435e00896c057380d04434e181ef200469a39bfa47c2f038c6d6f07` | **unsupported rendering**. Audit cites selected Ariane riscv_pkg.sv header declaring SHL-0.51; no complete applicable Ariane terms file is cited. README 244 GPLv2 line is captured OpenOCD tool output, not a processor notice. **No applicable cited complete processor file.** |
| `RISC-V-Pipelined-Processor` | `RISC-V-Pipelined-Processor/LICENSE` `a4acc3ee52bb65a3bb5839547b8fde41e26c3f72f4e870df6fc61a79633b6712` | `RISC-V-Pipelined-Processor/README.md` `716d0d6bb282d0135f7fef3b994447b86298ff445261647c35b020b7d1736df7` | **safe exact notice candidate**. README 17–19 says project MIT; its LICENSE.md link is stale, while cited root LICENSE contains MIT text. Exact notice candidate requires resolving that path mismatch. |
| `RISCV_Pipeline_Core` | `RISCV_Pipeline_Core/LICENSE` `949f5e221071c9efc8fdfb038443ca4c0d816534413068cf215ee4192235a9d1` | `RISCV_Pipeline_Core/README.md` `103b167bd18c8986f371cec9b8e2e241dc8a29b56ebf060dc0eeeb6faae31998` | **safe exact notice candidate**. README 1–2 describes processor design files; README 8–22 declares Apache-2.0 and root LICENSE contains full Apache terms. |
| `RISCV_Single_Cycle_Core` | `RISCV_Single_Cycle_Core/LICENSE` `949f5e221071c9efc8fdfb038443ca4c0d816534413068cf215ee4192235a9d1` | `RISCV_Single_Cycle_Core/README.md` `e86d2265237689e6c9e7d0153b2dc0f98f9a525542e45a621ab15e53cd707f4a` | **safe exact notice candidate**. README 1–2 describes processor design files; README 7–19 declares Apache-2.0 and root LICENSE contains full Apache terms. |
| `RV12` | `RV12/LICENSE.md` `46affa5896f09407e9c175d375da96ce4b7ca2c504a63a316087a3077eebd478` | `RV12/README.md` `fac8233b9c8b7ff5c548e0e073a854e5f1f93c66ac2e2f34e2d45f7aec550ac0` | **unproven reference**. README 91–93 names RoaLogic Non-Commercial License and links cited LICENSE.md. The bespoke LicenseRef mapping and its processor applicability require independent reference adjudication. |
| `Risco-5` | `Risco-5/LICENSE` `548ac8343222ee991a06eeabfee0a1010a9bb229343c061819a319f98743090f`; `Risco-5/LICENSE-CC` `0eb022222f7a20fabfcb24943180ba034f9ae66ac59fb0699d97f6703e049a8e`; `Risco-5/LICENSE-MIT` `904759378bad179456f24cfddca0b537a58a06ec09114cbf3bdac72818371092` | `Risco-5/README.md` `20d2bd86f7fffc4fa9168655e78106da0826460d1dd18581dd3a0393df26ab7e`; `Risco-5/README_pt.md` `6488f75a831c57dd56b06f47079d9c8e9d07962b6e8ea54b6a236609817fedc2` | **safe exact notice candidate**. English README 48–50 and Portuguese README 46 assign CERN-OHL-P-2.0 to project hardware, MIT to software, CC BY-SA 4.0 to documentation. |
| `RudolV` | `RudolV/LICENSE` `0506ba997b7ccd99da3906884b441fa4f34517a262ec97746b668c9f9364f14f` | `RudolV/README.md` `4948a47868736680a06ea8e844e012ec5fd3b67541f8e2fa405488a6ec18e570` | **safe exact notice candidate**. README 412–414 says ISC licence for RudolV; root LICENSE has the ISC grant, condition and disclaimer. |
| `SuperScalar-RISCV-CPU` | `SuperScalar-RISCV-CPU/rtl/mul.v` `64d3c22326ea8c3f27615cfe7977e60bdab7a225647ad92bdb761ba0d49434dd` | `SuperScalar-RISCV-CPU/README.md` `89a3159ca4d7dd48bfd8e78b8aadc56444a12b65ce18cf9cc83cc5dc6d73dcda` | **unsupported rendering**. Audit cites rtl/mul.v Apache-2.0 header and says all 11 selected RTL files declare Apache; no applicable complete processor license file is cited. **No applicable cited complete processor file.** |
| `Taiga` | `Taiga/LICENSE` `7469dea44c718c4e87b30bbc4cbfceeba0cd287f49af0d0d52dbd9040829b1c8` | `Taiga/README.md` `3548b7950fef14fc719bfaf7aafeed22eff68bdcbbac33ee6717f3b0fd6fe5f7` | **safe exact notice candidate**. README 19–21 assigns Apache-2.0 to Taiga processor; cited root LICENSE has full Apache terms. |
| `Vicuna` | `Vicuna/LICENSE.txt` `1713b20be65dd99bbd992ff5c07e24171c1cd68b1783d447205c1fb0d5857928` | `Vicuna/README.md` `ee894b31757d1736ae4c2125bf71d61f791d85cf69c702b3c61d088b34d8ef8a` | **safe exact notice candidate**. README 104–115 applies SHL-2.1 by default, while naming Ibex Apache and CV32E40X SHL exceptions. Cited root LICENSE.txt is an SHL-2.1 wraparound requiring Apache text in conjunction; selected Vicuna scope must be preserved. |
| `cva5` | `cva5/LICENSE` `7469dea44c718c4e87b30bbc4cbfceeba0cd287f49af0d0d52dbd9040829b1c8` | `cva5/README.md` `60a98df371efc39645c6d430a07b8fd8e15abda12282f59c493add70f6bddc13` | **unproven reference**. README 18–19 says CVA5 is SHL-2.1 and notes some Apache-2.0 contributions. Audit cites root Apache LICENSE, which cannot by itself establish Apache as the whole processor main. |
| `darkriscv` | `darkriscv/LICENSE` `3c44e0a14c097e8713e0796234c11bef79bd64a9dfc576c1eaf4a13c93638028` | `darkriscv/README.md` `9f2229012993318ec04fcdbd537e5781948220545aaf2fd6e704d70000feabb8` | **safe exact notice candidate**. README 77/102 calls DarkRISCV BSD; root LICENSE has BSD-3-Clause text. Separate src/dhrystone, rtl/lib/spi and board licenses are component exceptions. |
| `drim-s` | `drim-s/LICENSE` `7fc89bf6973da9820465e7ccc70e526fba370c9b4c539f7e60cba195e3b19698` | `drim-s/README.md` `5bffa3842dc3c17fdfe32babc639d88d544d2667c652720dfb3b258e3fca992a` | **safe exact notice candidate**. README 68–69 says project MIT; cited root LICENSE has MIT grant, condition and disclaimer. |
| `dv-cpu-rv` | `dv-cpu-rv/LICENSE` `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986` | `dv-cpu-rv/README.md` `efde88e16d5c1ac4c598fa6cf2810afea73049076810a1bfa5832fabdbfa78b1` | **unproven reference**. README 88–94 says GPLv3.0 but explicitly allows version 3 or any later version; audit main GPL-3.0 must be adjudicated against that expression. |
| `e603_hbird` | `e603_hbird/README.md` `40795070b322062dd83184d23fd67457de8d2d19b849d259144ab9417897f5b7` | `e603_hbird/README.md` `40795070b322062dd83184d23fd67457de8d2d19b849d259144ab9417897f5b7` | **unsupported rendering**. README 8–10 restricts Hummingbird E603 to academic/educational use without a commercial license. It is an applicable restriction, but no complete processor license file is cited or independently mapped to the audit LicenseRef. **No applicable cited complete processor file.** |
| `FemtoRV` | `FemtoRV/LICENSE` `dae852f7354066fe13901a60a49ac4f7e45b9ae16fec901e12e24218da0ea999` | `FemtoRV/README.md` `05da0b06a082b29a7d9c0cfa08d611995d4fd448ecdcb4f5c1179fe63ba870aa`; `FemtoRV/FemtoRV/LICENSE.md` `4caeba424dffe90d86ffa92e9c232a82143181f304f2b48281ea2ff544fea9f7` | **component-terms conflict**. Root BSD-3-Clause text is exact in existing repeated-groups determination, but selected RTL lies under FemtoRV/ with nearer LICENSE.md: placeholder holder and changed liability subject. Root BSD remains other_licenses; no BSD main promotion. |
| `friscv` | `friscv/LICENSE` `195464f3263b03a13c46458925dcbe7edd014120056cea88504b7a1f7d3643fc` | `friscv/README.md` `49e11809e954d98470170ce86250143c948cd1296bedc5620f400402295c876d` | **safe exact notice candidate**. README 123–125 assigns MIT to the IP core; cited root LICENSE has MIT terms. Test and dep licenses cover separate imported material. |
| `minerva` | `minerva/LICENSE.txt` `1228141371f2695eaa231af17002f5ca9a310b6b46a2bbf18684523d352d2e28` | `minerva/README.md` `3f5cdf12d83ef57bcd0dbaada559bce102c21e2b62279862b75c913bdd022235` | **component-terms conflict**. README 63–66 says BSD-2-Clause. Root LICENSE.txt includes BSD-like two conditions plus an additional contribution/otherwise-noted paragraph; exact standard main is not established by the notice alone. |
| `riscv-atom` | `riscv-atom/LICENSE` `4dee0cf6f23eb759576be59dff62d1acbb213a9c96407bc73549862e3c55db01` | `riscv-atom/README.md` `c21c5c5468bacef3ffa18d886e2654d7ecac9bd2203dee3729b0f6bee25b2a44` | **safe exact notice candidate**. README 21 and 32–33 says project MIT; cited root LICENSE has MIT terms. sw/examples/coremark license is a separate software example. |
| `riscv32-cpu-chisel` | `riscv32-cpu-chisel/LICENSE.txt` `03a26b06d224380a02bf100e05fff3b2dfc71b14d4e2fa685ec9963a87563c22` | `riscv32-cpu-chisel/README.md` `e4cf967f472f49bfd266af0e944d5e4ab490a352511c5d951388d1396fbd18af` | **safe exact notice candidate**. README 113–115 says distributed under MIT and points to cited LICENSE.txt; riscv-tests licenses are imported test scope. |
| `simodense` | `simodense/LICENSE.md` `036205c5a52dfc32952f6db40c74972981879c1628f39379a471ba42086b48ea` | `simodense/README.md` `f03a15aa08629a5774bbe5b10a795cd9903582c3aa3ccaf616afbfb011cde00e` | **unproven reference**. README 79–105 applies Simodense Software License v1.0 to source code except other projects such as benchmarks; cited bespoke terms contain noncommercial and model-training restrictions. Exact LicenseRef identity needs independent adjudication. |
| `starsea_riscv` | `starsea_riscv/rtl/core/alu.v` `97434ce41446c7e54ec4a811617fabbd4d1f549b60773ce69f8c1f40580818b1` | `starsea_riscv/README.md` `e4c92b58209569049e657a64d268d9ad6e0aded1e4562ead98169e65537d22b0` | **unsupported rendering**. Audit cites rtl/core/alu.v Apache-2.0 header. No applicable complete processor license file is cited; selected RTL header alone cannot supply a complete document match. **No applicable cited complete processor file.** |

## Every assigned configuration

| Config | Checkout HEAD | Audit reference | Current main / status | Existing class | Review classification |
| --- | --- | --- | --- | --- | --- |
| `Baby-Risco-5` | `d1528b789bbc314b9b6410f4d142c16c1653387d` | `CERN-OHL-P-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `Fuxi` | `8ef5f637cf2e4e5fc78809188a52884c7471b7ba` | `GPL-3.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | unproven reference |
| `Grande-Risco-5` | `81a6084117741fd99558be7c4d5be4d24692194d` | `CERN-OHL-P-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `Grande-Risco-5_complete` | `81a6084117741fd99558be7c4d5be4d24692194d` | `CERN-OHL-P-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `Grande-Risco-5_max` | `81a6084117741fd99558be7c4d5be4d24692194d` | `CERN-OHL-P-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `Grande-Risco-5_min` | `81a6084117741fd99558be7c4d5be4d24692194d` | `CERN-OHL-P-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `NaxRiscv` | `9f452d50560d02fb391bc8039f5453c54e0911af` | `MIT` | `∅` / `undetected` | `no_applicable_processor_evidence` | unsupported rendering |
| `OpenPiton_Ariane` | `1c6bfd2d2ea53ddd7b6f933fa2d439d1a540e207` | `SHL-0.51` | `∅` / `unrecognized` | `readme_notice_unresolved` | unsupported rendering |
| `RISC-V-Pipelined-Processor` | `15e878fc24cbd5c67049bb7b00a2e9c13d82ecb7` | `MIT` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `RISCV_Pipeline_Core` | `4c006ac2a4e5326253f668894e9a237327391e49` | `Apache-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `RISCV_Single_Cycle_Core` | `d7238be3d8d9f840e4a251730e38ab48f16ffcff` | `Apache-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `RV12` | `526bd14da6f6eb0bf04460d5d50519f61bcbc84a` | `LicenseRef-RoaLogic-NonCommercial` | `∅` / `unrecognized` | `readme_notice_unresolved` | unproven reference |
| `Risco-5` | `12a570c7124f5f78f2c9513248f8e6bd85137068` | `CERN-OHL-P-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `RudolV` | `a0817dc11c2964279b28472a8e4344e6211c569a` | `ISC` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `SuperScalar-RISCV-CPU` | `fbfb8bd033a5731f98c0b1d0412bf283f8b124af` | `Apache-2.0` | `∅` / `undetected` | `no_applicable_processor_evidence` | unsupported rendering |
| `Taiga` | `f267becc82245b4d100b8ae752def5b5a9bf1dcf` | `Apache-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `Vicuna` | `debfb03a74b13dc0b212084eb13027345cd5b5f3` | `SHL-2.1` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `cva5` | `2acf79fa87a94869eb8650c9b5805f14a7d3d9f8` | `Apache-2.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | unproven reference |
| `darkriscv` | `c9ae63f758e356457896dc1b7a2eb9d80a2287ed` | `BSD-3-Clause` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `darkriscv_max` | `c9ae63f758e356457896dc1b7a2eb9d80a2287ed` | `BSD-3-Clause` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `darkriscv_min` | `c9ae63f758e356457896dc1b7a2eb9d80a2287ed` | `BSD-3-Clause` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `drim-s` | `d9e9352f68a21be1641a05265660d7b019d47ff5` | `MIT` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `dv-cpu-rv` | `253d2c1fafab0db07ff577ce7c59f790c7e91ff6` | `GPL-3.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | unproven reference |
| `e603_hbird` | `b246aaa5343b195c0e73ab0776871a3a60b29e0d` | `LicenseRef-Nuclei-Academic` | `∅` / `undetected` | `no_applicable_processor_evidence` | unsupported rendering |
| `femtorv_electron` | `5c08c870315c09ccd9ec64ccde20ab3375b3f273` | `BSD-3-Clause` | `∅` / `unrecognized` | `component_document_terms_unresolved` | component-terms conflict |
| `femtorv_gracilis` | `5c08c870315c09ccd9ec64ccde20ab3375b3f273` | `BSD-3-Clause` | `∅` / `unrecognized` | `component_document_terms_unresolved` | component-terms conflict |
| `femtorv_petitbateau` | `5c08c870315c09ccd9ec64ccde20ab3375b3f273` | `BSD-3-Clause` | `∅` / `unrecognized` | `component_document_terms_unresolved` | component-terms conflict |
| `femtorv_quark` | `5c08c870315c09ccd9ec64ccde20ab3375b3f273` | `BSD-3-Clause` | `∅` / `unrecognized` | `component_document_terms_unresolved` | component-terms conflict |
| `friscv` | `5bf6d1d0e63c99278763eb3803e7fc717ea2f1ba` | `MIT` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `minerva` | `6109879ea78c7f026ef42dc8ad7ae7780ab95ca1` | `BSD-2-Clause` | `∅` / `unrecognized` | `readme_notice_unresolved` | component-terms conflict |
| `riscv-atom` | `8596cc01c497ae10f303031f5c359c594df80db3` | `MIT` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `riscv32-cpu-chisel` | `8fbcf8d1433092076998a85637368311793844af` | `MIT` | `∅` / `unrecognized` | `readme_notice_unresolved` | safe exact notice candidate |
| `simodense` | `a4b7ebb910853f077c61ffc2bb17c1fccae439f0` | `LicenseRef-Simodense-1.0` | `∅` / `unrecognized` | `readme_notice_unresolved` | unproven reference |
| `starsea_riscv` | `a44c59d7b92e940ad9a4d4a1cb7bba8c58d87312` | `Apache-2.0` | `∅` / `undetected` | `no_applicable_processor_evidence` | unsupported rendering |

## Short ranked candidate list

1. **Risco family (six configs):** Baby-Risco-5, Risco-5, and the four Grande-Risco-5 configs. README notices explicitly separate processor CERN-OHL-P-2.0, software MIT and documentation CC BY-SA 4.0; the cited full terms exist at each root. A later change must preserve those roles.
2. **Direct project or processor notices with a cited root document:** RISCV_Pipeline_Core, RISCV_Single_Cycle_Core, Taiga, RudolV, drim-s, friscv, riscv-atom and riscv32-cpu-chisel. These have a clear scoped README notice plus a cited root text; any exact correction needs independent whole-text confirmation and substantive-negative tests.
3. **Bounded exceptions:** RISC-V-Pipelined-Processor has a stale README `LICENSE.md` link despite a root `LICENSE`; Vicuna’s SHL-2.1 notice explicitly excludes named submodules and its root wraparound text requires Apache in conjunction; darkriscv has separate component licenses and an untracked build directory. Review those scope edges before a targeted change.

FemtoRV is already determined in `docs/license3b_repeated_groups_review.md`: its root BSD-3-Clause is an exact other-license text, while nearer `FemtoRV/LICENSE.md` has changed operative liability terms. This review does not invent a BSD main. CVA5, GPL expression cases, custom LicenseRefs, and header-only cases are not ranked as safe corrections.

## Exact read-only commands used

```sh
git rev-parse HEAD
git status --short
cat docs/license3b_class_review_plan.md
sha256sum /home/gabcro/Code/Processor_CI/license_audit.csv
head -2 /home/gabcro/Code/Processor_CI/license_audit.csv
head -3 docs/license3b_dispositions.csv
cat docs/license3b_source_identity.md
sed -n '1,90p' docs/license3b_comparison.md
sed -n '1,90p' docs/license3b_repeated_groups_review.md
rg -ni 'license|licence|solderpad|copyright' /home/gabcro/Code/Processor_CI/RV-Bench/cores/OpenPiton_Ariane/README.md
rg -ni 'license|licence' /home/gabcro/Code/Processor_CI/RV-Bench/cores/darkriscv/README.md
sed -n '235,248p' /home/gabcro/Code/Processor_CI/RV-Bench/cores/OpenPiton_Ariane/README.md
sed -n '1,55p' /home/gabcro/Code/Processor_CI/RV-Bench/cores/Vicuna/LICENSE.txt
python - <<'PY'
import csv, hashlib, pathlib, subprocess, collections
root=pathlib.Path('/home/gabcro/Code/Processor_CI/RV-Bench/cores')
audit={r['config']:r for r in csv.DictReader(open('/home/gabcro/Code/Processor_CI/license_audit.csv'))}
rows=[r for r in csv.DictReader(open('docs/license3b_dispositions.csv')) if r['disposition'] in {'readme_notice_unresolved','no_applicable_processor_evidence','component_document_terms_unresolved'}]
print(len(rows), collections.Counter(r['disposition'] for r in rows))
for r in rows:
    p=root/r['folder']; head=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip(); status=subprocess.check_output(['git','-C',str(p),'status','--porcelain'],text=True).strip()
    assert head==r['source_head']; print(r['config'],head,status or 'clean',audit[r['config']]['evidence_path'])
    for cited in audit[r['config']]['evidence_path'].split(';'):
        relative=cited.strip().split('/cores/'+r['folder']+'/',1)[1]
        print(relative,hashlib.sha256((p/relative).read_bytes()).hexdigest())
PY
```

The commands read the pinned artifact and current source checkouts. No full collection rerun, simulator, HDL execution, or broad test suite was run.
