# CVA5 project notice versus Apache document

Date: 2026-12-11. A current one-key probe found that strict recognition of
the root Apache-2.0 `LICENSE` could infer Apache-2.0 as `cva5` main even
though its project README states that CVA5 is licensed under Solderpad 2.1
and distinguishes Apache contributions. The unique configured top
`core/cva5.sv` has an Apache notice with additional attribution; that notice
does not establish a single project-wide main over the contrary README.

`d79ac18` pins the exact README (SHA-256
`60a98df371efc39645c6d430a07b8fd8e15abda12282f59c493add70f6bddc13`)
and root Apache document (SHA-256
`7469dea44c718c4e87b30bbc4cbfceeba0cd287f49af0d0d52dbd9040829b1c8`)
for that uniquely resolved top. The result is `ambiguous` with both evidence
paths and a named conflict; Apache remains other-license evidence. A changed
notice or unrelated top does not inherit this pin. This preserves the
previously reviewed unresolved disposition while making the current detector
fail closed on the demonstrated conflict.

`docs/license3b_cva5_conflict_targeted.json` pins the source/config tuple,
Inspector commit, result and zero evaluation errors. The combined focused
License and HDL-discovery suite passed **393/393**. Raw audit-reference
agreement stays **129/173**, with **44** differences: 24 unresolved mains
and 20 selected source-backed audit disagreements. No 202-config collection
or simulator was rerun.
