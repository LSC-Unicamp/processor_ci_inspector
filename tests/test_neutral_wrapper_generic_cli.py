"""The normal CLI preflight admits core-config/v1 1.2.0 integration.wrapper.

These tests drive ``_run_neutral_core`` in process with a fake frontend and a
monkeypatched ``make``, so a valid wrapper selection reaches Makefile planning
without any real core build. The evidence under test is the generated
Makefile (wrapper SHA comment plus the ``-g`` arguments) and the report
labels (static findings surviving failures, plus actual ``frontend_invocations``
argv recorded through the captured frontend launcher).
"""

import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from processor_ci_configuration_contracts import ContractError

import main as inspector_main
from neutral_input import read_neutral_core
from neutral_workflow import NeutralRun


SOURCE_VHD = "entity core is end; architecture rtl of core is begin end;\n"

# The wrapper declares ENABLE and COUNT but instantiates the core without a
# generic map, so only wrapper-local (not core-forwarded) generics apply.
FORWARDING_WRAPPER = (
    "entity processorci_top is\n"
    "  generic (ENABLE : boolean := false; COUNT : integer := 0);\n"
    "end entity processorci_top;\n"
    "architecture rtl of processorci_top is begin\n"
    "  cpu : entity work.core;\n"
    "end architecture;\n"
)

# A wrapper that neither declares nor forwards any generic; a selected core
# generic can never pass the direct-forwarding guard against this wrapper.
BARE_WRAPPER = (
    "entity processorci_top is\n"
    "end entity processorci_top;\n"
    "architecture rtl of processorci_top is begin\n"
    "  cpu : entity work.core;\n"
    "end architecture;\n"
)

PASSING_RESULTS = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<testsuites><testsuite name="sample" tests="1">'
    '<testcase name="smoke" classname="sample"/></testsuite></testsuites>\n'
)


def _document(**overrides):
    document = {
        "kind": "core-config", "schema_version": "1.2.0",
        "config_key": "sample", "name": "Sample", "folder": "sample",
        "repository": "https://example.invalid/sample", "source_revision": "abc123",
        "source_sets": {"files": ["core.vhd"]},
        "elaboration": {"top": "core"},
    }
    document.update(overrides)
    return document


def _replay_make(argv, captured, real_run):
    """Stand in for ``make regression`` without compiling anything.

    Record the planned Makefile, replay its selected frontend argv through
    the capturing launcher so the report sees actual invocations, then publish
    a passing Cocotb results file.
    """
    makefile = Path(argv[argv.index("-f") + 1])
    text = makefile.read_text(encoding="utf-8")
    captured["makefile"] = text
    results = Path(next(arg for arg in argv
                        if arg.startswith("COCOTB_RESULTS_FILE=")).split("=", 1)[1])
    command = shlex.split(next(line for line in text.splitlines()
                               if line.startswith("override CMD :=")).split(":=", 1)[1].strip())
    sim_args = next((line for line in text.splitlines()
                     if line.startswith("override SIM_ARGS +=")), None)
    extra = shlex.split(sim_args.split("+=", 1)[1]) if sim_args else []
    if command:
        real_run([*command, *extra], check=True)
    results.write_text(PASSING_RESULTS, encoding="utf-8")
    return subprocess.CompletedProcess(argv, 0, "", "")


class _NeutralCheckout:
    """One prepared neutral checkout plus the CLI worker boundary."""

    def __init__(self, tmp_path, document, *, wrapper=FORWARDING_WRAPPER):
        self.source = tmp_path / "prepared" / "checkout"
        self.source.mkdir(parents=True)
        (self.source / "core.vhd").write_text(SOURCE_VHD, encoding="utf-8")
        self.wrappers = tmp_path / "wrappers"
        self.wrappers.mkdir()
        self.wrapper = self.wrappers / "sample.vhd"
        self.wrapper.write_text(wrapper, encoding="utf-8")
        self.config = tmp_path / "sample.json"
        self.config.write_text(json.dumps(document), encoding="utf-8")
        self.output = tmp_path / "output"
        self.workdir = tmp_path / "workdir"
        self.workdir.mkdir()
        binaries = tmp_path / "bin"
        binaries.mkdir()
        frontend = binaries / "ghdl"
        frontend.write_text(
            "#!/bin/sh\n"
            "case \"$1\" in\n"
            "  --version) echo 'GHDL 5.0.1 wrapper-preflight fixture';;\n"
            "  *) exit 0;;\n"
            "esac\n",
            encoding="utf-8",
        )
        frontend.chmod(0o755)
        self.binaries = binaries
        self.core = read_neutral_core(self.config)
        self.labels_path = self.output / "sample" / "sample_labels.json"
        self.labels_path.parent.mkdir(parents=True)
        # Mirror the initial neutral labels file written before the worker.
        self.labels_path.write_text(json.dumps({
            "sample": {
                "inspection_input": {
                    "schema_version": "1.0.0",
                    "core_digest": self.core.core_digest,
                    "execution_defaults_version": inspector_main.NEUTRAL_EXECUTION_POLICY_VERSION,
                },
                "simulation": {"state": "running", "phase": "source_preparation",
                               "frontend": "ghdl"},
            },
        }), encoding="utf-8")

    def labels(self):
        return json.loads(self.labels_path.read_text(encoding="utf-8"))["sample"]

    def execute(self, monkeypatch, *, catalog=None):
        monkeypatch.setenv("PATH", f"{self.binaries}:{os.environ['PATH']}")
        neutral = NeutralRun(self.core, "ghdl", "abc123", catalog, None)
        captured = {}
        real_run = subprocess.run

        def fake_run(argv, *args, **kwargs):
            if argv and Path(str(argv[0])).name == "make":
                return _replay_make(argv, captured, real_run)
            return real_run(argv, *args, **kwargs)

        monkeypatch.setattr(subprocess, "run", fake_run)
        succeeded = inspector_main._run_neutral_core(
            str(self.source), str(self.output), str(self.wrappers), False,
            neutral=neutral, workdir=self.workdir,
        )
        return succeeded, captured


def test_v12_wrapper_boolean_reaches_makefile_planning(tmp_path, monkeypatch):
    document = _document(integration={"wrapper": {"vhdl_generics": {"ENABLE": True}}})
    checkout = _NeutralCheckout(tmp_path, document)
    succeeded, captured = checkout.execute(monkeypatch)

    assert succeeded is True
    makefile = captured["makefile"]
    digest = hashlib.sha256(checkout.wrapper.read_bytes()).hexdigest()
    assert f"# PROCESSOR_CI_WRAPPER_SHA256 {digest}\n" in makefile
    assert "override SIM_ARGS += -gENABLE=true\n" in makefile
    # Only the selected generic is forwarded; the declared-but-unselected
    # COUNT is never inferred from its default.
    assert "-gCOUNT" not in makefile
    assert (checkout.workdir / "Makefile").read_text(encoding="utf-8") == makefile

    labels = checkout.labels()
    assert labels["main_hdl"] == "VHDL"
    simulation = labels["simulation"]
    assert simulation["state"] == "completed"
    assert simulation["frontend_version"] == "GHDL 5.0.1 wrapper-preflight fixture"
    assert any("-gENABLE=true" in call["argv"]
               for call in simulation["frontend_invocations"])


def test_v11_wrapper_selection_is_rejected_by_contract(tmp_path):
    document = _document(schema_version="1.1.0",
                         integration={"wrapper": {"vhdl_generics": {"ENABLE": True}}})
    config = tmp_path / "sample.json"
    config.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ContractError) as error:
        read_neutral_core(config)
    assert error.value.code == "schema"
    assert "integration" in error.value.path


def test_unknown_integration_key_is_rejected_by_inspector(tmp_path, monkeypatch):
    # clocks is schema-valid in 1.2 but not an Inspector-supported field;
    # the wrapper key beside it must not mask the rejection.
    document = _document(integration={
        "clocks": {"cpu": "100MHz"},
        "wrapper": {"vhdl_generics": {"ENABLE": True}},
    })
    checkout = _NeutralCheckout(tmp_path, document)
    succeeded, captured = checkout.execute(monkeypatch)

    assert succeeded is False
    assert captured == {}
    labels = checkout.labels()
    assert labels["main_hdl"] == "VHDL"
    assert labels["analysis"]["state"] == "partial"
    simulation = labels["simulation"]
    assert simulation["state"] == "failed"
    assert simulation["phase"] == "build_plan"
    assert simulation["error_type"] == "ValueError"
    assert "unsupported Inspector integration fields: clocks" in simulation["reason"]
    assert "wrapper" not in simulation["reason"]
    assert simulation["frontend_invocations"] == []


def test_nonempty_integration_bindings_still_fail_makefile_planning(tmp_path, monkeypatch):
    document = _document(integration={"bindings": {"core": {"ENABLE": "1"}}})
    checkout = _NeutralCheckout(tmp_path, document)
    succeeded, captured = checkout.execute(monkeypatch)

    assert succeeded is False
    assert captured == {}
    labels = checkout.labels()
    assert labels["main_hdl"] == "VHDL"
    simulation = labels["simulation"]
    assert simulation["state"] == "failed"
    assert "do not support integration bindings" in simulation["reason"]
    assert simulation["frontend_invocations"] == []


def test_core_direct_generic_forwarding_guard_remains(tmp_path, monkeypatch):
    catalog = {"parameters": [{
        "name": "ENABLE_PIPE",
        "type": "bool",
        "application": {"kind": "vhdl_generic", "target": "ENABLE"},
    }]}
    document = _document(design={"family": "sample_family",
                                 "selected_values": {"ENABLE_PIPE": True}})
    checkout = _NeutralCheckout(tmp_path, document, wrapper=BARE_WRAPPER)
    succeeded, captured = checkout.execute(monkeypatch, catalog=catalog)

    assert succeeded is False
    assert captured == {}
    labels = checkout.labels()
    assert labels["main_hdl"] == "VHDL"
    simulation = labels["simulation"]
    assert simulation["state"] == "failed"
    assert "does not directly forward selected VHDL generic 'ENABLE'" in simulation["reason"]
    assert simulation["frontend_invocations"] == []
