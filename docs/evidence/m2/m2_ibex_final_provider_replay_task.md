# Frozen M2-OBS final-code Ibex provider replay

**Base:** clean Inspector commit `4ed29fd`. The Ibex reader profile at `c8aa81a` passed one real conversion before its final bounded saved-VCD read edit. The final code passed pure controls, but its real public provider path is pending. M2-OBS remains Open with fixed 21 IDs and 17 License nulls.

Own only new `docs/m2_ibex_final_provider_replay_checkpoint.md`. Do not change production, tests, fixtures, ledger or checklist. Use `/tmp/orca-fixed orchestration ...` for worker_done and commit the owned document. No simulator or Verilator preprocessing.

Rehash the exact accepted source, FST, saved VCD, converter and `src/fst_observation_reader.py` bytes before execution. Run exactly one focused final-code `python -m pytest -q tests/test_m2_ibex_fst_provider.py -k one_counted`, which already counts and limits actual `fst2vcd` subprocesses to one. Record the command, test result, exact count, source/trace/converter/code pins, selected source/path/ID/width/bits/known mask/time, and waveform-only ReadOnly refusal. The one counted test must pass with one conversion; no other conversion-capable test is authorized. Run syntax/diff check on the new document only. If the replay fails, retain exact failure and keep final-code execution unsupported; do not edit code or rerun the converter in this task.

This replay can establish only the saved fixture's settled 0x80 value at 5,000 ps through public `observe`; saved VCD parsing already checks 15,000 ps without another conversion. The constant address, physical alias, waveform ReadOnly/delta, broader source mapping, consumers, ISA/signature and production format default remain unresolved. Preserve earlier pre-final result and M2-OBS Open.
