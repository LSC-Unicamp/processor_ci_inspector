"""Pure controls for the two recorded Verilator -E outputs; no HDL tools run here."""
import base64
from dataclasses import replace
import hashlib
import re
from pathlib import Path
import zlib

import pytest

from src.observation_binding_admission import (LivePath, Pins, ReviewedIdentity,
                                               TraceDeclaration, admit_binding)
from src.observation_sv_source_binding import (PROFILES, VERILATOR_SHA256, WRAPPER_ROOT,
                                               PreprocessRecord, extract_source_selection,
                                               inspect_selected_text)

ROOT = Path('/home/gabcro/Code/Processor_CI')
DATA = {}


def inputs(case):
    profile = PROFILES[case]
    core = (ROOT / 'RV-Bench/cores' / case / profile.core_file).read_bytes()
    wrapper = (ROOT / 'wrappers' / profile.wrapper_file).read_bytes()
    config = (ROOT / 'RV-Bench/config/cores' / f'{case}.json').read_bytes()
    selected = zlib.decompress(base64.b85decode(DATA[case]))
    record = PreprocessRecord(('/usr/bin/verilator', '-E', *profile.defines,
                               f'{WRAPPER_ROOT}/{profile.wrapper_file}'),
                              VERILATOR_SHA256, profile.preprocessed_sha256,
                              profile.preprocessed_size, 0, b'')
    return core, wrapper, config, selected, record


def extract(case, parts=None, **pins):
    profile = PROFILES[case]
    return extract_source_selection(case, *(parts or inputs(case)),
                                    core_pin=pins.get('core_pin', profile.core_sha256),
                                    wrapper_pin=pins.get('wrapper_pin', profile.wrapper_sha256),
                                    config_pin=pins.get('config_pin', profile.config_sha256))


@pytest.mark.parametrize('case', ('ibex', 'picorv32'))
def test_exact_records_and_independent_admission(case):
    selected = extract(case)
    assert selected.reason is None
    source = selected.selection
    assert source is not None and source.width == 32 and source.index is None
    assert not hasattr(source, 'source_verified')
    p = PROFILES[case]
    assert (source.logical_path, source.instance, source.port) == (
        f'Processor.{p.port}', 'processorci_top.Processor', p.port)
    pins = Pins(p.core_sha256, p.wrapper_sha256, 'a' * 64, 'b' * 64, 'c' * 64, 'fst')
    missing = admit_binding(source.logical_path, None, 32, pins, (source,), (), (), None)
    assert missing.binding is None and missing.reason == 'missing_evidence'
    path = f'processorci_top.Processor.{p.port}'
    live = LivePath(source.logical_path, p.core_sha256, p.wrapper_sha256,
                    pins.run_sha256, pins.excerpt_sha256, path, None, 32)
    trace = TraceDeclaration(source.logical_path, p.core_sha256, p.wrapper_sha256,
                             pins.run_sha256, pins.trace_sha256, pins.excerpt_sha256,
                             'fst', path, ('D',), None, 32)
    unresolved = admit_binding(source.logical_path, None, 32, pins,
                               (source,), (live,), (trace,), None)
    assert unresolved.binding is None and unresolved.reason == 'identity_unreviewed'
    review = ReviewedIdentity(True, True, source.logical_path, source.instance,
                              source.port, None, 32, path, path, ('D',))
    admitted = admit_binding(source.logical_path, None, 32, pins,
                             (source,), (live,), (trace,), review)
    assert admitted.reason is None and admitted.binding.source_verified is True


@pytest.mark.parametrize('case', ('ibex', 'picorv32'))
def test_digest_and_preprocessing_provenance(case):
    core, wrapper, config, selected, record = inputs(case)
    assert extract(case, (core + b' ', wrapper, config, selected, record)).reason == 'core_digest_mismatch'
    changed = wrapper.replace(b'core_addr', b'other_addr', 1)
    assert extract(case, (core, changed, config, selected, record),
                   wrapper_pin=hashlib.sha256(changed).hexdigest()).reason == 'wrapper_digest_mismatch'
    changed = config + b' '
    assert extract(case, (core, wrapper, changed, selected, record),
                   config_pin=hashlib.sha256(changed).hexdigest()).reason == 'config_digest_mismatch'
    assert extract(case, (core, wrapper, config, selected,
                          replace(record, argv=record.argv + ('-DOTHER',)))).reason == 'preprocess_argv_or_tool_mismatch'
    assert extract(case, (core, wrapper, config, selected,
                          replace(record, executable_sha256='0'*64))).reason == 'preprocess_argv_or_tool_mismatch'
    # Rehashing a forged -E stream does not tie it to the measured raw wrapper.
    forged = selected.replace(b'(core_addr)', b'(other_addr)', 1)
    assert extract(case, (core, wrapper, config, forged,
                          replace(record, output_sha256=hashlib.sha256(forged).hexdigest(),
                                  output_size=len(forged)))).reason == 'preprocess_output_mismatch'


@pytest.mark.parametrize('case', ('ibex', 'picorv32'))
def test_structural_adversaries(case):
    core, _, _, selected, _ = inputs(case)
    core_text, text = core.decode(), selected.decode()
    port = PROFILES[case].port
    def check(raw, pp):
        return inspect_selected_text(case, raw, pp).reason
    assert check(core_text.replace('module ' + PROFILES[case].top,
                                   'module renamed_top', 1), text) == 'core_top_count'
    assert check(re.sub(r'\[31:0\](\s+)' + port, r'[30:0]\1' + port, core_text, count=1), text) == 'core_port_width_or_direction'
    assert check(core_text, text.replace(f'{PROFILES[case].top} Processor (',
                                         f'{PROFILES[case].top} Missing (')) == 'processor_instance_count'
    assert check(core_text, text.replace(f'{PROFILES[case].top} Processor (',
                                         f'{PROFILES[case].top} Processor (', 1).replace(
                                             'endmodule', f'{PROFILES[case].top} Processor (.x());\nendmodule', 1)) == 'processor_instance_count'
    assert check(core_text, text.replace(f'.{port}', '.wrong_port', 1)) == 'selected_port_count'
    assert check(core_text, text.replace(f'.{port}', f'.{port}(core_addr), .{port}', 1)) == 'selected_port_count'
    for target in ('other_addr', 'core_addr[31:0]', '{core_addr}', 'core_addr + 1'):
        assert check(core_text, text.replace('(core_addr)', f'({target})', 1)) == 'wrong_association_target'
    assert check(core_text, text.replace('output logic [31:0] core_addr',
                                         'output logic [30:0] core_addr', 1)) == 'wrapper_port_width_or_direction'
    assert check(core_text, text.replace('output logic [31:0] core_addr,',
                                         'output logic [31:0] core_addr, output logic [31:0] core_addr,', 1)) == 'wrapper_port_declaration_count'
    assert check(core_text, text.replace('endmodule', 'assign core_addr = 32\'b0;\nendmodule', 1)) == 'extra_core_addr_driver'
    assert check(core_text, text.replace('endmodule', 'logic [31:0] core_addr;\nendmodule', 1)) == 'duplicate_core_addr_declaration'
    assert check(core_text, text + '\n`ifdef UNKNOWN\n') == 'unresolved_preprocessor_branch'
    # Identifiers in comments cannot satisfy a missing port or instance.
    assert check(core_text, text.replace(f'.{port}', '.wrong_port', 1) +
                 f'\n// .{port}(core_addr) {PROFILES[case].top} Processor (') == 'selected_port_count'


def test_unknown_profile():
    assert inspect_selected_text('other', '', '').reason == 'unsupported_profile'

DATA['ibex'] = (
    'c-pO5!E&QG5WVvi+Br;|Dpzc5$C<?Is;!;V9JY4usVPN(j9FvEARH!_`Sz6r0!bk3$RUYC=+~{*>sHfJUeYAPzz3gZdve6H7zJTL'
    'W?xB!XWt7FVoFH?zkZul1<G?=&{-1TUw8EN6Y#y4GC5)zqLdlPD3}31r=IsBEG``^&ON}sq=g4Z3yu1tt9qmFFPsb<Npxa-<PsMq'
    'up~K{cz|6=mY+(Hk~j$geWNf;4^seoqJow%oARfvGi$fm2pjE3_gmUs_|A3>i`EeyK5B$Ev##`+oXU>s<_bxHVfYqK)gi4wS_YQ^'
    'D=cxH_wJF@hIw8-&3{OLaBBDGdFgYc0HP==rk4OCR3gZvdUo1?iAYvC!<Bn{v|&^tQFxddM6Q-sE(!HhC&HgE1iS4bhHMqbc>xO?'
    'Q~t3_QVd@cTurU<2fDUYs*0q<5N9Yz@qqI4N<?*3Sp?A<zEM>kEy>@#e+7T`d5eTN;-gqi=TUqqokvxJT-7U}GsRYcm6jGY&Rz>^'
    '7l1YWbtqc`)(q~(4iBE1!fW>w_HH*`JqUY;K)yz%;<dr=Hta2iC{5z56@smN-)y8vqM7Koc;Re3uY31ivAC4Vt>1Xcx4xFYEL^*V'
    'cMsUM2P@|W1?bn<-(FwfU5M^I^}vYXLDjZ<@aI>B(-_vX`09a6o_X&x`fmK_(*Z5d6*U^=vww8KSw4PHZ#R5*Zjq?-?wa3ww-u>X'
    'NT_xQvRpM6l&^JOtaL52u$r1`Io&88yEgnNtq`k?yB+vzk`s!f7`Juv76dp>vbwbIz(f{J^|>}3@aGozH^F>kh?==@@p941aTWob'
    'Qaol&A<AY^=eaTL@gGUfgL47!>b#J4+^gn?(5%LOfNC>!E~MMEs%O}!^?tGr(f?(ACH>OSqwl<{RgAc8$@s0<%eKg7S9{09nDi^|'
    'qz!M~8{LUEqYs??ZsXkmOUxeN%rrWgOTZo#B}^haARwd^y`B!~07*tm-q8PqMEAMb3F^2wD-A>K8Z`{QqEz$C1{A)L-pKs1VX@Av'
    '-q20L4T7^WZZymZ<HE{_Q0)-{CTd5oVSA)7*VLt>8#aj<16SB^Lh+))8Z;PzvK@hj?QyPPRpM(O>Mg(^Sndu66a@E;)<kE(45Z3{'
    '5lvO03#J*YUNF^g7e65-yRt$oR}u?=pWoS62m|0>B`z|QS}p7lEk}LGj=j>*0ccpDBijkX1Ac>Df>;2_n1zgFVK>nMfS%c1XmD_f'
    'h0sC+)2DkFosPMl46Olj;^uegl$I>xSk)q$e22?$-|YC+DTs2KAL6H{Z|v@$)8EOzZTL}&S$#Vu8PW1}V#v{dOwRJ74iOoa2PfLg'
    '$NJPL#n>_@8lnvLtF=<7`TkR$@VOrNXnkMP{b`36bdMrZ@sk&-jONyYd_?<UbB;FxH{(49H{1GnSL}F+s{-)(v-w!mC?@%13+`{C'
    '`K{^0m><uBrhfGHL(E+rS=X-s;xMe^&~-h$jX66m3tX?$QX8Pfy;}p+995h@hXdP@%o(yWbRGvxT6l;qQRhVWlpFRh(dYDo3u4mJ'
    'xn5lNzmdgybxl09BVy+Ge4|M!tUXiD`oLB@Ak_70xop4;8BUpObrbmP>WYEmzJ{e{{ePOykQ<}_18=;<>H'
)

DATA['picorv32'] = (
    'c-pO4OOv875WeSEWaqM4WetL_aVbx8+S}fzwh$rZrUrpcP|C~v_6<lUgolen#&V$h<LgeRyOX$&XiTt;U#vgLiC9Pf5U|90PeNk-'
    'Vo5+aPnh@q)5@8jri5`Tr9r|j3+I(zUa*b!89fmm_>mxqIkvE!a)kCJ>tZD99AWVXEE@wB;IQYTNlr<47K2Lx8&EGxQanLeTr^J4'
    '8IF=84KTlQFNi*87`If6XI?xjq|%|~_)(QS@=N`f+*>2=25X-cXZ1`glJyC`C+AFszPbdGc)>N8)y?(-d3G2E%n9J+2o`2DtC{*('
    '{Fwg+pGeg2)5pRtkR{L$LpB=%4E@aagjUbkJ|Ha<SdP+co-|YSfcn8_GoVY`uvCC&Va9_S^>Fv8uZSA>s*WoUS7sifsf%tA6>Z2X'
    '!Z|BDPjTmpX6SQHkFiwZ9keVLRDc$$ud-*k2+1D0HjiKT4XS<gsoyvzE6Bq}!R*`8XyL;6PKM~usI5Q)(YP<wIv+Y;RjcFtIi=B9'
    'noz&9_hslY(ueVPrD#x*qrt6U!0hyLzyujCi%oC4?*3OWTE9};nDG^=tutPIp@BA5T^_6qE@~Dmc(FC>6R1BJLzK#q_4q=nTCg0f'
    '=)r2-nzD)#0A$dV7smbTX#v@+O%fOB$@XR&9R(!K$~b3L%8G57tC+{1Rp1dzbaljd6$`Wq?*vxw>FlOugp(`=?H8=zpw5Ij^)g6L'
    '<m6rah=w=HYRg;K(wJwg^$sI`crB$eP3!7n=ZO_%@mN>qMW!k>Y(F)KuzIK&5Yg4_O9rhH>X67Uy=*uxq&cG*X-RJ`x3Hz1mb7$E'
    'O4A^vGK#uXL@&lIDdRTok~$sIoK;gc*TG?@IQMDRg|4Pci7ESA%Oxo$3B~O!5xEl(7-2(NO~hncY&zlWW*Z&Vfn;miLaURR=#Mgq'
    '@V6aaem~5`<!Uf-BosJX7Zxw<I_leT#&3a19NvCOkX+-N^gpu|w%-'
)
