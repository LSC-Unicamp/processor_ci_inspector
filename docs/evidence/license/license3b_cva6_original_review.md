# CVA6 original processor notice

Date: 2026-12-11. The pinned cva6 config selects generated integration top
`cva6_processorci`, so ordinary top declaration discovery is unresolved before
preparation. Its original 117-source list includes `core/cva6.sv`, whose
`module cva6` is instantiated by the integration patch. That processor module
has a complete leading SHL-0.51 notice. The project root also has distinct
`LICENSE.Berkeley` and `LICENSE.SiFive` documents; those remain separate
inventory evidence and are not treated as the selected processor notice.

| Pinned input | SHA-256 / revision |
| --- | --- |
| cva6 checkout | `c62515de1a624d0c10a8bf4592028464dfe76b83` |
| Published config | `61f125a69b3eb6e236f134cbfda1a12901ecf5699e6f606731f3eb46200a6c18` |
| Original `core/cva6.sv` | `29dc885c1291aab2ac11c2437957010266ed49b27a5f4f45fc1f8440c36be2b9` |
| Integration patch introducing `cva6_processorci` and instantiating `cva6` | `77295313c55b5e8fdea780c26b7fd73f485e26a898129ba31dba599e4d09f5bc` |
| Root `LICENSE`, `LICENSE.Berkeley`, `LICENSE.SiFive` | `b41106a9d0de1cf6ab4ea56bedf677503085c0570248f37fe2cdf657a5e72601`, `54c5a8c0be80052cb17867634ec02ec06700b7bb4517ae189cc780aba2cc7c9c`, `63b453c2c3f5e5d31007f55eaacc2b72e8b7a40e6ab33eae6972ba010fa7acc4` |

`b9c70b1` recognizes that exact original source notice only with the pinned
checkout revision, 117-source/320-simulation-file ordered profile, unresolved
generated top and all four exact local file digests. The generated adapter is
not itself asserted to carry the notice. The complete notice is the stronger
processor-specific evidence; the three root documents are still inventoried.
Changed operative words, a changed peer document, a different source profile
or revision, and a different generated top leave the main unresolved.

The bundled fixture is SHA-256
`89196b9f97a5a230c9703a58745a8029ca269eab47d4fb091d8edbe5579164f4`.
The affected 17 focused tests passed. `docs/license3b_cva6_targeted.json`
reruns only cva6 at the pinned HEAD and selects `SHL-0.51` with method
`pinned_original_processor_notice`, zero evaluation errors and
`scan_complete=false` because unprepared external Bender files are missing.
This is an original-processor attribution, not a claim that every dependency
or the generated adapter uses SHL-0.51. The survey reference agrees for this
row; no 202-config collection or simulator was rerun.
