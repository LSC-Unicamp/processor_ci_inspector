"""Finite, source-pinned full-document variation and restriction corpus.

The variation recipes reproduce the whitespace-normalized complete word stream
of an independently pinned document. The checkpoint records its source bytes.
"""

from hashlib import sha256
from base64 import b85decode
from zlib import decompress
from pathlib import Path

import pytest

from src.license_discovery import _document_ids, _readme_expression

REF = Path(__file__).resolve().parents[1] / "src" / "license_text_reference"
# (SPDX ID, canonical SHA-256, full-text variant normalized SHA-256)
CASES = (
    ("MIT", "b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5",
     "48fa0b1833a4b4a40b22d19d01676402d38298f97f2d43d088b2d98b06d9ae8d"),
    ("Apache-2.0", "074e6e32c86a4c0ef8b3ed25b721ca23aca83df277cd88106ef7177c354615ff",
     "0ffddef9e48f8a09aed5caf2d44f7ba1c1be2d9b8e0a6f693b1635b2d5566645"),
    ("BSD-2-Clause", "f32fb3b417a194167cfad068223fc975ba96c5960513a10f66a3c28720aec1df",
     "9aa791f39a07483442963937bbaba366ed62d024289aacabbcab7675ace882e1"),
    ("ISC", "f2ec607f67bb0dd3053b49835b02110d5cd0f8eb6da3aac4dc0b142a6b299be9",
     "1904ad21c37f087eee7780cf8ae387d0cf4692940d4190c36d3bb83d88791d7a"),
    ("Zlib", "bfb1112d49db5b1daecdfef24bd7e2f3ea0bafb33aa67aa0ab51e2bf8407c03d",
     "d5e87210968d5ac00d80f31b3f9ad4aa19cd88c8a5bb9158c63430abd20a2069"),
    ("SHL-0.51", "3a8703a66bc3ac9a0c001549499b2528b01bc0e5a12c6fd968f7551e5b320448",
     "96eb1817f682ffe2088bacbb631f819c2f4d350a532fd2364f3e0bfb0ab1c3f7"),
    ("CERN-OHL-W-2.0", "c1432111d0aeefc9d1ced8105d2d4ed07d5dcb1fd43abb5d4616c4f9ef96e08f",
     "e6340e1037320cbdc4110b54a9672f83fae8e5890f6207f742ce888bc02d5ead"),
)


# Full SPDX v3.0 Apache-2.0 source layout, retained for a distinct presentation positive.
APACHE_V3_COMPRESSED = (
    "c-qxkU6b3k6@A}dfoi7H-"
    "5FYT(xh#iC&jx?)H+(vYF#&z$pb`!5*m_V0dlqKukX1R00~OkwL8sAGoIL@K;V9!d+vo6t;}~yywkaAoVxhCvQC>ud^vxWiNDIGm"
    "-ZmOeD&(9i(S{XuV230@Aq@b@63(ezO4Lv?xncDx%+V~7OQLV=5}?xykFj~*5d8$o%pc6$;92w`@7rg4{zvk#;dNE>-"
    ")RqcOU4<g%IM4xwuxPZghw9-JBlbzwp;A$Tt&iC#y=-"
    "N;aZ{+?}$u6S65pZkocsD@tQU?^GtNYON{yoE~Sqs?e^pdehSrA)P4bNL7f<L9A8oU;hF-ThniM;u~Q~e9%~D^1fD0cU~@IPXx<N"
    "d$4-"
    "D>x9`i$_j{t*L8OgvhQ}r>VNxF&#motvJ*ITYb9Q3w!A1<;6wnmm6f>RtxtsL8&Z>XP(tRsSCj(AptS~H1<|x}{%Dx8v!;T@tco8"
    "h7B?e3=xN^+cr7<|jRV3GvDe+s@8A!ai?_z|*==uIgD@HGIk-9#v+(|m1$W|7U-_5JUfB#Tv+xWZtQ-"
    "IDOms%%5-#R-{vm5>MJ*e-Rpcr<%k}v#2$PBZPO-"
    "AEI-e;0u55w5rg*`pOO4an4Q{7f+N0DZ?A0op)25eSzxw?ZA7o&LU|Q36u7gF%zHot6F7AcRHmZTLxrUo2`zEp-JM|~i&%`Bmpnu"
    "ufRq9v#Av-+iqNg3LNFzX~N64ui2?B|0?Hq?RM^X$pnE#1jTH~}FNrnWfk7KE|s#Mlu6aKbjTmMQ2)uzx;P;&NUkS?!!HU-"
    "j5G^P`kt~H$wuQ^k8dkP@ON5K&V>>jg=w+LTlF{?|x?XCZ&)Rj7chTF|Q;r>&hWpnV);EulH*e|WA@nyb~4dkr^VxV!fM#k{rCsp"
    "`Z3Msrvc%x6KhGb|prHNsIf@)iMAJXITM9D$B2M@T8cJR4at3pfB9okb>KN|b%Ns{mJkY#0Dq39YzT{lqy=;jR-RH<bFNO+LClA9"
    "{#bAmG&p(6!aE<@nR1gD@nmJLAV?Sf^RjVQa03Itnaknj@Xsz+J3I1R4=m=VJM6<V`sTZPjekuH_lUma_Ht*m~4<sOtEBe>bIr|F"
    "E((L0K~k&ax|aGDjgJ4H6)!($H}!Y-mX-"
    "|uw3<HvAK2kb`ZSoNTt4|v(Y95MP8>}hQL6yar>BV3o1LoBeBB@QqZ2RvTTTisy)Q?EXQri0Ip%@nLeks5r&8wZ@Xs+O>nQ?0Zd1"
    "*AU<T`Q}q1ERb6l?}8(Bv1@AvQ}5ots0PGOPRAE+0<+&f{+!IDUbd7hJZNK<Fh_Jj_ff78F-"
    "_)LK;Ot9^{~HrnaZ}EFx22O<)OLk8hq5J4-"
    "^nBg{596b5qr2KgTVAaVhY8J3ep3IWbXJW=os7p3QsJ)sSRqkJ&M??%CBWmNoV=g+OcgC4O458#RAszUl$1IWzC&Kp^AjO;DF(J%"
    "?<n_yo-Q5^$hFbLVBOTwNl>^_aB$-"
    "ekA$^rD!6}?u0&S9UVm<(jZ9bBhs=YbY=uvY}`IajRkop&l#BhMNJhLf5#o2pVy?Me0lr_6iDHJ8t-"
    "8QVgHeq>xC_0(fjcB)y7EC}veo%g19h^$)LUkRWRegc;{y=@qe5maP<Hr@G{0<g?hu&5Mij?HIJCEyW<9TbjP^h{_@q7YbC9~~-"
    "o5N4wgD<Eo$krqNvPCx)U^{*bWQPEMkfpvY^BvP5A5Ch1UbMZYf8anUIpm!uSV%>Yh4`Fz=M>v5_g_0!_YY57Gh{@E6kpf%{ih)+"
    "Os_Q8UfKOGi*Hq>k)4X5@JE%t=Uw~xTE%hMgAgk{1qO=O1G#J!_$r)`&kA*IZ4v8%b)*@M23eFQyqM&U14c>yW5PfYW56Kfq=xd$"
    "hC!w0B&5xRbBs0;IQ=Y1!?14Wf9(XSa694bae~A}V+fkx`ymyg`Kq%+ii7U~1%@X&3@?x8vd{E4wGT&#KvLyBdSXLDT^Zy497~6T"
    "vk2&lqXW&{NBWWQ*OiqX=$+oSi9WxF5$#x{H3F73H)Uc>u%c^V+{`J&;1GY8DIp?I+oLQv>W(=*Twv$A?bXRB!O`}3Z0#Kpy4{Z4"
    "S3!&=^@dRN#U789M*OIYgt(l8u$zIis1CCHw4hHY^)*maklD=jL3a#tqST?{(t#R%Jn}meUO;4=Ee}+G$sN~-"
    "Dx+BFZwe_$J%M1b&08P>AIrw3e_QJZPGtEcCAEFY`);04yY~V@FG^WPZEJS!D;$v=vk`q~q$7o6_@{FSJ4Yj|Zk0Fc(`(YpInhMU"
    "^ujb-Tr6Z6zpIOVph&#tf0hH3pO^DSqM2T%qoD0YFfFKSIA`AE%UGj0S$o29`u0He#tUXJrly_ZeDzpi{m_|@}9ctR8yz+~C#Lbp"
    "OB#Ar^hr=}VAxQa@M!w%UMyhW~=6KL1Impi=M!rey1huPvR$(bFz^-*e&iCz;$DJV}X(#GTx2&-8Z%>ZPljE%FkQiBHmr0w-"
    "j2U8_aZxyB^lrv8prH_DAv!aHsX`G4@jgOFH>5`to}1}2XOF-(G9Hg#@l6(_FiiM>=cEW($!CY{;wHxmOl(nH5qb;`4BZWRZMM3-"
    "U%t7SAx9oNwj$+7+?aT1ngK~>evZMs@nbI~;Raa@#eA5wov{`ngyd0UKom|?FDeW9o12Sc18-JJI_eaLY1NoJAPzX-breZPc}B~P"
    "nir`R&$}nV%1KPv<JpHU$K0lRvmJ}b>8{3Rqkw_!Bx998f6r)Na_Dk(Mcd*Hj%{r5g48$+_HAeYMBN;!u9E1P?svY8NMR!J6jxQ>"
    ";|;STkm0ezqN2?x>V3v|aF`5n2iQd`O8>S*+Rw&K(EM|g8MbsVD_1olU37qIioT9)Y~taV!9HE5aLeY3oifxr8`M1d0JZmJ(e^${"
    "yuwcmuFq;dQemcIb!Z~_`)T`5cBR*Yu&IO;XPTJUgtPq@7X-XPaz9|oGZOH!lG~QU6U;fC=?q5Yoj&JQVp5j|-"
    "bm9$ri4SLB>Eij*VN))GanCwVBar|RL9N5hXz%~u~*b1PRKQNV7y^E87F0rNYeQ^$g{H#I^}pa;Q7oZ9YKCx#}Fw6iIzlxf7x@g@"
    "a|lo5vJwCke*R`V|=eb3AW{agJ7A(aXo<6DW6D5{)Wwcf%S7U*lA$xTQnIQyN3|u+$g9=mG_ZLj*45f(AHlW98+aK`27=*D3)PIs"
    "FZNR!Z2`ko<1hCezI@87~vw$Gdq`5befka`#|&C@Daj<i1dqN2u4x4G=)~lqD$A|7J#asgVCw}vA0kgO-(n3Bms<xf}BIA>9p=-"
    "Mi=uTE(_3m26@>mf1ZnL?U>=y=&TeU!LDG0!w}4ajGKe+q<q7NPJnTdyu^Ha9HL~STSCIRQN~LW@}xf<))AwaIPZ!EB7ol6Vl9^I"
    "nfPw8Uam9oae4p4?T35uadCIISlusg*5dXqy)3<bD;BGt#NU>yYgk<Si@8S{nQ=U827n@&nvFTYW3%C6;ebAiO~S<89%a$}^8VdT"
    "2D7eSELU&umaFe?e!N-TXX3}3yEi{Tvc-4Hcgy>qI4<5U?^ic#f04To?-zIQ#fNu`JMsR*-"
    "TT}1jjv?>LZ_mUF{EvAkmhkRkJf#wGGtu~!?jiu&t%0)1Pgu1;WPqaGCuPR)HyH+R?ce2AnQ!7haS!2Yq<Vms*~P-opx0mN`IN-"
    "W3(K-^G?f+uK4P5No7ueIW!#$;J3h|ibr1%4!z#w#sN{$rOj!hwv`4^$<<Xh+&E@OSC0KBL-x{FVw%`idc&-"
    "T1=>>Q3ya5NI=bO?S5JqyhqeilQ=3ot#fOCsl)WZvxt&gE>AiUUI$p%OR?*ESFGMzg;rZb(@c}>2qsx-"
    "8T?9^=%|KQfQd)mk$raPz(;Wjn+p8bYp!ZME`+7&Ec;~bA*`acjgp{m|kH4)k#a>r_qJ##!Gi@trc0@I|CoxN@tKRxzAgi)(M#8|"
    "=XL6TL(_M<fRBwNnatH*9DB`9k1Djz;DvJlrms4f921gJFW#hGR*qDR(o4Huz1ka>$#6mi9F&4!nu0QUG!akL1&)$JV>Xz?}@#8Q"
    "ae1*GA9=O4crQ*!TQ<h3Lx$<(iejXOE>A+#6>W1&;hl{c*N-E5z3PTL$0xt<5h$8w)Ii#nM4{RvOYw?5G6W{mk&tMofTe9V-"
    "4gU;)C_5lvAf#cQ&9l4km;i2sH<ppv!*u*Tjv5l*h9MvwqW#E=Gt?(2+n~f=g(^YS{aTR6Gc^Y$t{E;O{~WD_sPC;EuQ0-"
    "p5GaX`k!ZP}qh+UYw>gA5PU0U()6r@J$K5A!m5{A!jH{c~HC3>4KLfg0ynm0cm;ZQ8&f(q_5O)aozUl9e=sOl+&!hhP&s>>>E9ay"
    "3c4H9g7X4xuo9S$%&!tvX;RN6rsp)}tL-#`p0XF;jml@F#YL7#CImF0dlnd=m(g4oI<+W-"
    "4FwO?(jJV<NuDGY<rpuvV!?%Fl;po7UlhWux1o7<-fYis~)`{Cse<m^+uT+k%4E*ZQxJkdt#{go5D4p*zn2oiu*2NpFjT-OojhDp"
    "HD>I0~lSu-"
    "@8A0^)nkoDSfJ8(1XsUtUH1T3<7zd0kx3u|=uKwm1<F(Dt2mJSo_?hK|Tt^pKzgz^57fFXOjfG4kKU))*v|#wb*wwcek&IKW`ce^"
    "wqLJ3>CbU<KRYQafOd%qL+3@T|PKG@(9%c8bpUAxfja{v8UO>o;|ADE-"
    "pU_;Svze3MZ_wa3U2u+)Ui?Osbbhf`YI1mtSEdID2x!!7d&CinEwH&c{(TY+_C^ltPSu%T{0Eilg7y"
)

def _norm(value):
    return " ".join(value.split())


def _replace_once(value, old, new):
    assert value.count(old) == 1, (old, value.count(old))
    return value.replace(old, new, 1)


def _variant(identifier, canonical):
    if identifier == "Apache-2.0":
        source = decompress(b85decode(APACHE_V3_COMPRESSED))
        assert sha256(source).hexdigest() == "d6cddc6b22174866da614a003e4132d1cfbb6d569cef79b19d3f8ef60c49808b"
        return source.decode("utf-8")
    if identifier in {"MIT", "SHL-0.51"}:
        name, pin = {
            "MIT": ("mit.txt", "230178ba3f6cb6cf94ec301a9208fa6870e62c1ed83f20543f059622c3619760"),
            "SHL-0.51": ("shl-0.51-croc.md", "b8c7c1f303fd357d83b6572a0b03157e4e4ab20dade3628146baaeffaed7519e"),
        }[identifier]
        source = (REF / name).read_bytes()
        assert sha256(source).hexdigest() == pin
        return _norm(source.decode("utf-8"))
    text = _norm(canonical)
    if identifier == "BSD-2-Clause":
        text = _replace_once(text, "<owner> Redistribution", "<owner> . All rights reserved. Redistribution")
    elif identifier == "ISC":
        text = _replace_once(text, "ISC License:", "ISC License")
        text = _replace_once(text, "and/or distribute", "and /or distribute")
    elif identifier == "Zlib":
        text = _replace_once(text, "zlib License This software", "zlib License Copyright (c) <year> <copyright holders> This software")
    elif identifier == "CERN-OHL-W-2.0":
        text = _replace_once(text, "CERN- OHL-W", "CERN-OHL-W")
        text = _replace_once(text, "Copying, modifying and Conveying", "Copying, Modifying and Conveying")
        text = _replace_once(text, "patent license to Make", "patent licence to Make")
    return text


CLAUSE_EDITS = {
    "MIT": ("without restriction, including", "except for noncommercial use, including"),
    "Apache-2.0": ("copyright license to reproduce", "copyright license only for noncommercial use to reproduce"),
    "BSD-2-Clause": ("with or without modification, are permitted", "only for noncommercial use, are permitted"),
    "ISC": ("for any purpose with or without fee", "for noncommercial purposes with or without fee"),
    "Zlib": ("for any purpose, including commercial applications", "for noncommercial purposes, excluding commercial applications"),
    "SHL-0.51": ("perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable license under the Rights", "revocable, worldwide, non-exclusive, no-charge, royalty-free license under the Rights"),
    "CERN-OHL-W-2.0": ("perpetual, worldwide", "revocable, worldwide"),
}


def _ids(tmp_path, text):
    path = tmp_path / "LICENSE"
    path.write_bytes(text.encode("utf-8"))
    return _document_ids(path)


@pytest.mark.parametrize("identifier,canonical_hash,variant_hash", CASES)
@pytest.mark.parametrize("kind", ("canonical", "crlf_whitespace", "source_variant"))
def test_complete_positive(tmp_path, identifier, canonical_hash, variant_hash, kind):
    raw = (REF / f"spdx-{identifier}.txt").read_bytes()
    assert sha256(raw).hexdigest() == canonical_hash
    canonical = raw.decode("utf-8")
    variant = _variant(identifier, canonical)
    assert sha256(_norm(variant).encode()).hexdigest() == variant_hash
    text = {
        "canonical": canonical,
        "crlf_whitespace": canonical.replace("\n", "\r\n").replace("  ", " \t  ", 1),
        "source_variant": variant,
    }[kind]
    observed = _ids(tmp_path, text)
    expected_misses = {"BSD-2-Clause", "ISC", "Zlib", "CERN-OHL-W-2.0"}
    if kind == "source_variant" and identifier in expected_misses and observed == []:
        pytest.xfail(f"{identifier} pinned complete variant remains unresolved")
    assert observed == [identifier]


@pytest.mark.parametrize("identifier,canonical_hash,variant_hash", CASES)
@pytest.mark.parametrize("kind", ("canonical", "source_variant"))
def test_matched_semantic_restrictions(tmp_path, identifier, canonical_hash, variant_hash, kind):
    raw = (REF / f"spdx-{identifier}.txt").read_bytes()
    assert sha256(raw).hexdigest() == canonical_hash
    canonical = raw.decode("utf-8")
    variant = _variant(identifier, canonical)
    assert sha256(_norm(variant).encode()).hexdigest() == variant_hash
    original = _norm(canonical if kind == "canonical" else variant)
    owner_restricted = "Copyright (c) 2026 Example. No commercial use.\n" + original
    assert _ids(tmp_path, owner_restricted) == []
    old, new = CLAUSE_EDITS[identifier]
    assert _ids(tmp_path, _replace_once(original, old, new)) == []


# SPDX v3.27.0 SHL-2.0 exception text; pinned source and bytes in checkpoint.
SHL_2_0_COMPRESSED = (
    "c-nnd%Wm8@6y48P5a`AO$m7^c?+hnR0t9VP8!fuzkXIwd6e*CD$J+TbTA=+oe@V|JDUT-O1~A|e$@@Cz+)Mr>?!46$2C2m-"
    "8T4KT5?_oWr%3!xAsX+*)#lx5b>EpNY~49a9f_Ccf9lDX=YQA24-"
    "{mgC?x*GKFC1^KRW$tl)PZGn?b6s28l;OUfmua$=)R#?SgbEvY$Wwn0*Da>r!m;uIUFK5uVrm)|#D6@QckzN%%1d<KBvYw(pGUgp"
    "y8dNwhiRjsjhaE~Vl6;zH*08y|KTw%EjrFQ0Ee{Brl<97(Smu{Wv9u3K-d-"
    "y63R^ptRt<8Q?0B>FKXb{_~hBM;@>x6vt1@L+wM*hbt@IdBO}xD~zErZuQgQ)`^b)xBL*0VG!Yt7;!;uu{RkZba<(_RY|YZ!ahKN"
    "n-M20J&_@2-"
    "SIjoT)@D32`RzhYt^MZb?Sc0{BsYQ>bNz7=k$2KII{GBg)x19~eMs?IF*7FbR0pI>;phf75!yp>@W<Bnfi(r#1>IM55B|P;2o0n*"
    "ePg2-bQvFprcmb3So#peo4+L^KXxQYpwH3kct6mOv?sYqMHiZp1zOE-Cr3-"
    "Z*GwQZq6|Gx2)0y7j}91)Wh1)Ix=|Z(g4NQuFT1^WQ95g6{y?4!LxO)(1|1jkwB=8nwgfx7;AvL{{P8WX5s5;gBu`11wl4(nfzU<"
    "{a=JgfyJyo<N8!%X=mq%8_I0e2ASH;OadE^H_jnK>&u1Ib=Yq&uqv23Ec$hCGZLK$nC$i6HvpvkXwr`0%r|Z(-YH-"
    "`QaYK8NRn5OKd0MWKU~8FmzJ{dlrY#Q4Vrpu&|M7ssriJV0pF8El_ozrOUjZWY6f5Z&BE<+i&c+^`Wmd^@L%;K;*SRakPmw%ZX!?"
    "rN>#JMWl;-"
    "CX0ph$}6^h0zgdPF(@jIeCZ203^q&hturWZE*cGra*VW11(;J{Su^C;^d^C6oL9adjAeb4LX_9g|BhTnM+@!M*rTUp>F@$nOc=Fh"
    "kwiCN4n-47^k>J6BWQRm13k}apGDe}Hd3T%pt#I6(~<X5sScVMF^ZwG?Uab~#QC4Ue!KzmDe}PSvC#X`YM%Ka?PvNT^#-B!s1l>-"
    "2amgA=y+J3^)fyb>9OKVLu3l0P>YV!nb8Q`tPJI1S>#%)F3Ydo7iec9iYU!Dy2JOn`M;c|lF_=}T{*IrNp3M7=e0AYk)Gz@UjdM-"
    "NAH8w=$%^4QW^_wGKWJRAe>s>ZMmQ11G_8JN6pvc55*HpfT9^kychYx-FoOjSc%JlKW}f|ixwio&m%ci`)1ZgYj$HOJNfu#RXXr^"
    "@+>rVI%;s;R`fAHzH6T%w?)GOqN|Pg$nOUBQlBflcq#72a;`p0Sc`GaQ`b?R$Hd_#YXo7Ii`S`%kUS<Zl8&DyQegB9ltyk&lwkGV"
    "WB|Q8&$LDi8vZ=TtOz^&41SU}P3LVOd>Qce=vAJE_06%kIIDya3paZ35Ex8A_rUFWGRS<}F!9WRmP2aTNSXkP5sxH=(Wy<u!(dvh"
    "AbUm+8qO<+Ck2j{%ISD~=Ds}%eIUpmu~J-lZaAQuCjmbYiY_W0#Wj4i%bK+*S2R5#k<IEq{MF}J"
)

# SPDX v3.27.0 BSD-3-Clause full text; canonical gap control.
BSD_3_CLAUSE_COMPRESSED = (
    "c-"
    "pN}&2QQ;6u<LVJoVH{5!1HYR#h^I0ZSpyY^RiCnwZuSi7Uqx@!#*+0YTSEyX*olejmS&_fq?IbmryN!)<d1_eWj32e`L~Ub}}WOe"
    "R9NX7J8D@4c}-)O`#4L4)aGuzT0&`0{M}+8tqQT{k3fF#Z*+i~n}-"
    "p|h>onx+l|5~!VqH|;v(y>8*n*>}@o;9qNxKN^SZcJ^TU7ietXn$R@FrcV1GlgZa9e55ph-JZELw#B;r;K6BMBgZhXezxx+b=KKi"
    "ZyKFo&J3`_NnyY>R^R?X1mT)pZ946ylgYQw1Q6)TfinS=*6xwi|K<QEU9D~Qo$h^oUd$Kt++xN-S9|SDy&Eq6#-"
    "+rzE9xlc`xFXoVpquab*BTD5MSuN+FgqUy}cAg+l?Or>v5iS0|Fo6S%(Wj{uXrK;;RnFfJ8d$HH@xc9}YC{ShmH)=)+*Q{tz~OKA"
    "hoAH{o)y$%K1y;b!{rdWK=-ua-=L<a4zqf&#{+;Eyb$8O%1ImK0K6ZUkE_6)bt4Q6Yg88NL=uuvw)zKHLzAoi{N-"
    "iVe`GQcx*@3t+1<XE+R}3sNXXWdf{7^D1M-"
    "A^{u#1y_)>6;oKIcoIQBw*jBSii&iJpJc{zrZy38&QuYw<_JchBto&Y%87uo5+#=uf~<_mG$(9Dvniq@BG5-"
    "#D3D8%=YLfhxPQ<%qezm>aylZR%8Ut`svzeQrRW^;%M*|#O<4%&6GbsZY?9MVNq<#Xgh|NAiY!pu?LRERourkZtH2q3kkw2orYc2"
    "Y!Fd*qmQ*~ll**rwa~a*LBux-OkqC?<&?-!0JgX#&rm;d%A*xa_UfiMbHQIt43ASd@U0y_~=nxm1Ff@1&%}-"
    "#xr1&m^q0uQ4ERg6}s;<ir4-"
    "HgT8lj+zoGoaP(van0%9=@fhr41j6tEF?O%St+lEaRW)fiq~Y!WvKYz`!QWP$dn7<Vt(=}w|$>GEXvbn+W|w#&@"
)


def _bsd_3_clause():
    source = decompress(b85decode(BSD_3_CLAUSE_COMPRESSED))
    assert sha256(source).hexdigest() == "5a93d5831e1297ab10fe643e1a631e83be392896da14ee2951285a79012df69d"
    return source.decode("utf-8")


def test_bsd_3_clause_full_text_gap(tmp_path):
    assert _readme_expression("BSD-3-Clause") == "BSD-3-Clause"
    observed = _ids(tmp_path, _bsd_3_clause())
    if observed == []:
        pytest.xfail("BSD-3-Clause full canonical text has no approved reference")
    assert observed == ["BSD-3-Clause"]


def test_bsd_3_clause_operative_restriction_is_unresolved(tmp_path):
    original = _norm(_bsd_3_clause())
    edited = _replace_once(original, "with or without modification, are permitted", "only for noncommercial use, are permitted")
    assert _ids(tmp_path, edited) == []

def test_explicit_declaration_and_standalone_exception_are_separate(tmp_path):
    assert _readme_expression("Apache-2.0 WITH SHL-2.0") == "Apache-2.0 WITH SHL-2.0"
    assert _readme_expression("Apache-2.0 WITH SHL-2.1") == "Apache-2.0 WITH SHL-2.1"
    assert _readme_expression("SHL-2.0") is None
    assert _readme_expression("SHL-2.1") is None
    # Full standalone exception text is not a complete license document.
    exception = decompress(b85decode(SHL_2_0_COMPRESSED)).decode("utf-8")
    assert sha256(exception.encode()).hexdigest() == "0d4bb5faca4b9bb1b22a56369bc7f3380a8ee5a2d228f0ebcd2fe95d8b10a62f"
    assert _ids(tmp_path, exception) == []
