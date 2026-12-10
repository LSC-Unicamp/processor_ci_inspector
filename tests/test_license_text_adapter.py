"""Pinned offline license-text safety corpus for the installed matcher."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from licenseclassifier import identify_license

from src.license_discovery import _TEXT_REFERENCES, _document_ids, _readme_expression, discover_licenses

REFERENCE_DIR = Path(__file__).resolve().parents[1] / "src" / "license_text_reference"
NEW_CANONICAL_IDS = (
    "ISC", "Zlib", "CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "SHL-0.5",
    "CERN-OHL-1.1", "CERN-OHL-1.2", "CERN-OHL-P-2.0", "CERN-OHL-W-2.0",
    "CERN-OHL-S-2.0", "TAPR-OHL-1.0",
)


def _official_text(identifier):
    return (REFERENCE_DIR / f"spdx-{identifier}.txt").read_text(encoding="utf-8")

MIT_TEXT = """MIT License

Copyright (c) 2016 Spinal HDL contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""

APACHE_TEXT = """                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.

================================================================================
"""

BSD_TEXT = """Copyright (C) 2011-2020 M-Labs Limited.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON
ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
"""


def _ids(tmp_path, text):
    path = tmp_path / "LICENSE"
    path.write_text(text, encoding="utf-8")
    return _document_ids(path)


def test_canonical_texts(tmp_path):
    assert _ids(tmp_path, MIT_TEXT) == ["MIT"]
    assert _ids(tmp_path, APACHE_TEXT) == ["Apache-2.0"]
    assert _ids(tmp_path, BSD_TEXT) == ["BSD-2-Clause"]


def test_independent_texts_and_unknown(tmp_path):
    assert _ids(tmp_path, MIT_TEXT + "\n" + BSD_TEXT) == ["BSD-2-Clause", "MIT"]
    assert _ids(tmp_path, "A note about hardware, unrelated to licensing.") == []


def test_appended_restriction_is_unresolved(tmp_path):
    modified = MIT_TEXT + "\nUse of this software for military purposes is prohibited.\n"
    assert [match.id for match in identify_license(modified)] == ["MIT"]
    assert _ids(tmp_path, modified) == []
    inserted = MIT_TEXT.replace(
        'THE SOFTWARE IS PROVIDED "AS IS"',
        'Use of this software for military purposes is prohibited.\n\n'
        'THE SOFTWARE IS PROVIDED "AS IS"',
    )
    assert _ids(tmp_path, inserted) == []


def test_unmatched_metadata_wording_cannot_hide_restrictions(tmp_path):
    for extra in (
        "Copyright restrictions: No commercial use.",
        "Additional restriction on use of this license",
    ):
        modified = MIT_TEXT + "\n" + extra + "\n"
        assert [match.id for match in identify_license(modified)] == ["MIT"]
        assert _ids(tmp_path, modified) == []


def test_copyright_backfill_cannot_hide_restriction(tmp_path):
    for prefix in (
        "Copyright restrictions: No commercial use.",
        "Copyright policy: Military use is forbidden.",
        "Copyright notice: No commercial use.",
        "Copyright 2026 Example: No commercial use.",
    ):
        modified = prefix + "\n" + MIT_TEXT
        matches = identify_license(modified)
        assert [match.id for match in matches] == ["MIT"]
        assert matches[0].start == 0
        assert _ids(tmp_path, modified) == []


def test_benign_copyright_owner_variation(tmp_path):
    modified = MIT_TEXT.replace(
        "Copyright (c) 2016 Spinal HDL contributors",
        "Copyright (c) 2026 Example contributors",
    )
    assert _ids(tmp_path, modified) == ["MIT"]


@pytest.mark.parametrize("old,new", [
    ("Copyright (c) 2016 Spinal HDL contributors",
     "Copyright (c) 2016 Spinal HDL contributors; military use is prohibited"),
    ("Copyright (c) 2016 Spinal HDL contributors",
     "Copyright (c) 2016 Spinal HDL contributors\n"
     "Copyright 2026 Example. No commercial use."),
])
def test_copyright_line_restrictions_must_be_unresolved(tmp_path, old, new):
    modified = MIT_TEXT.replace(old, new)
    assert [match.id for match in identify_license(modified)] == ["MIT"]
    assert _ids(tmp_path, modified) == []


def test_operative_mit_clause_change_is_unresolved(tmp_path):
    modified = MIT_TEXT.replace("without restriction", "subject to no military use")
    assert _ids(tmp_path, modified) == []


def test_pinned_hardware_documents_and_semantic_mutations(tmp_path):
    from pathlib import Path

    references = Path(__file__).resolve().parents[1] / "src" / "license_text_reference"
    for name, expected in (("mit.txt", "MIT"),
                           ("shl-0.51-cv32e40x.txt", "SHL-0.51"),
                           ("shl-0.51-croc.md", "SHL-0.51")):
        original = (references / name).read_text(encoding="utf-8")
        assert _ids(tmp_path, original) == [expected]
        assert _ids(tmp_path, original + "\nUse for military purposes is prohibited.") == []
    shl = (references / "shl-0.51-cv32e40x.txt").read_text(encoding="utf-8")
    assert _ids(tmp_path, shl.replace("without limitation", "subject to no military use", 1)) == []
    assert _ids(tmp_path, MIT_TEXT.replace(
        'THE SOFTWARE IS PROVIDED "AS IS"',
        'No commercial use is permitted.\n\nTHE SOFTWARE IS PROVIDED "AS IS"')) == []


def test_whitespace_and_unknown_copyright_variant(tmp_path):
    assert _ids(tmp_path, MIT_TEXT.replace("\n", "\r\n")) == ["MIT"]
    assert _ids(tmp_path, MIT_TEXT.replace("Spinal HDL contributors", "Unknown contributors")) == []


def test_modified_root_document_does_not_select_main(tmp_path):
    (tmp_path / "LICENSE").write_text(MIT_TEXT.replace(
        "Spinal HDL contributors",
        "Spinal HDL contributors; military use is prohibited"), encoding="utf-8")
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] is None
    assert result["other_licenses"] == []
    assert result["license_status"] == "unrecognized"
    assert result["license_evidence"]["unrecognized_paths"] == ["LICENSE"]


@pytest.mark.parametrize("identifier", NEW_CANONICAL_IDS)
def test_new_official_full_text_requires_correct_nomination(tmp_path, identifier):
    text = _official_text(identifier)
    assert _TEXT_REFERENCES[identifier][0] == f"spdx-{identifier}.txt"
    assert [match.id for match in identify_license(text)] == [identifier]
    assert _ids(tmp_path, text) == [identifier]


@pytest.mark.parametrize("identifier,old,new", [
    ("ISC", "for any purpose with or without fee is hereby granted",
     "for any purpose except military use with or without fee is hereby granted"),
    ("Zlib", "for any purpose, including commercial applications",
     "for any purpose except military use, including commercial applications"),
    ("CC0-1.0", "irrevocably and unconditionally waives",
     "irrevocably and unconditionally waives, except that military use is prohibited"),
    ("CC-BY-4.0", "royalty-free, non-sublicensable",
     "royalty-free only for non-military purposes, non-sublicensable"),
    ("CC-BY-SA-4.0", "royalty-free, non-sublicensable",
     "royalty-free only for non-military purposes, non-sublicensable"),
    ("SHL-0.5", "perpetual", "revocable"),
    ("CERN-OHL-1.1", "without limitation in time", "only for noncommercial use"),
    ("CERN-OHL-1.2", "without limitation in time", "only for noncommercial use"),
    ("CERN-OHL-P-2.0", "perpetual", "revocable"),
    ("CERN-OHL-W-2.0", "perpetual", "revocable"),
    ("CERN-OHL-S-2.0", "perpetual", "revocable"),
    ("TAPR-OHL-1.0", "any legal purpose without limitation",
     "noncommercial purposes only"),
])
def test_new_official_substantive_clause_changes_are_unresolved(tmp_path, identifier, old, new):
    text = _official_text(identifier)
    assert old in text
    assert _ids(tmp_path, text.replace(old, new, 1)) == []


@pytest.mark.parametrize("identifier", NEW_CANONICAL_IDS)
def test_new_official_restriction_notice_is_unresolved(tmp_path, identifier):
    text = _official_text(identifier)
    assert [match.id for match in identify_license(text + "\nNo commercial use is permitted.")] == [identifier]
    assert _ids(tmp_path, text + "\nNo commercial use is permitted.") == []
    assert _ids(tmp_path, "Copyright (c) 2026 Example. No commercial use.\n" + text) == []


def test_isc_whitespace_and_owner_boundary(tmp_path):
    text = _official_text("ISC")
    assert _ids(tmp_path, text.replace("\n", "\r\n")) == ["ISC"]
    assert _ids(tmp_path, text.replace("Permission to use", "Permission  to  use")) == ["ISC"]
    assert _ids(tmp_path, text.replace(
        "Copyright (c) 2004-2010 by Internet Systems Consortium, Inc. (\"ISC\")",
        "Copyright (c) 2004-2010 by Internet Systems Consortium, Inc. (\"ISC\"); military use is prohibited",
    )) == []
    assert _ids(tmp_path, text.replace("Internet Software Consortium", "Another owner")) == []


@pytest.mark.parametrize("identifier", ("CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0"))
def test_trimmed_creative_commons_tail_is_unresolved(tmp_path, identifier):
    text = _official_text(identifier)
    assert _ids(tmp_path, text[:len(text) // 2]) == []


@pytest.mark.parametrize("identifier", ("CC-BY-4.0", "CC-BY-SA-4.0"))
def test_creative_commons_missing_final_tail_is_unresolved(tmp_path, identifier):
    text = _official_text(identifier)
    assert len(text) > 946
    assert _ids(tmp_path, text[:-946]) == []


def test_no_tapr_alias_or_gnu_version_guess(tmp_path):
    assert "TAPR-OHL" not in _TEXT_REFERENCES
    assert _readme_expression("TAPR-OHL") is None
    assert all(not name.startswith(("GPL-", "LGPL-")) for name in _TEXT_REFERENCES)
    # The exact SPDX TAPR text is accepted only under its actual versioned ID.
    assert _ids(tmp_path, _official_text("TAPR-OHL-1.0")) == ["TAPR-OHL-1.0"]
    for identifier in ("GPL-2.0-only", "GPL-2.0-or-later", "GPL-3.0-only",
                       "GPL-3.0-or-later", "LGPL-2.1-only", "LGPL-2.1-or-later",
                       "LGPL-3.0-only", "LGPL-3.0-or-later"):
        assert identifier not in _TEXT_REFERENCES


@pytest.mark.parametrize("raw_ids", [
    ("GPL-2.0",),
    ("GPL-3.0", "GPL-3.0-or-later"),
    ("LGPL-2.1",),
    ("LGPL-3.0", "GPL-3.0", "GPL-3.0-or-later"),
    ("TAPR-OHL",),
])
def test_ambiguous_gnu_and_unversioned_tapr_nominations_stay_unresolved(
    tmp_path, monkeypatch, raw_ids,
):
    # The GNU nomination shapes were observed for official full texts; the
    # unsupported TAPR alias is a guard against an invalid raw nomination.
    monkeypatch.setattr("src.license_discovery.identify_license",
                        lambda text: [SimpleNamespace(id=identifier) for identifier in raw_ids])
    assert _ids(tmp_path, "GNU or TAPR complete license terms") == []


def test_two_new_verified_texts_still_remain_separate(tmp_path):
    assert _ids(tmp_path, _official_text("ISC") + "\n" + _official_text("Zlib")) == ["ISC", "Zlib"]


@pytest.mark.parametrize("identifier", ("ISC", "CC-BY-4.0", "CERN-OHL-P-2.0", "TAPR-OHL-1.0"))
def test_new_canonical_root_selection(tmp_path, identifier):
    (tmp_path / "LICENSE").write_text(_official_text(identifier), encoding="utf-8")
    result = discover_licenses(tmp_path, None)
    assert result["main_license"] == identifier
    assert result["license_status"] == "inferred"
