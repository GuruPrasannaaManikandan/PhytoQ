# K3 hardware run — runbook (needs the authors' IBM Quantum account)

What it does: evaluates the trained baseline circuit (additive mode) on the held-out leaves of the five folds of the first
repeat by sampling the compiled circuit on an IBM device, 512 shots per input, one measurement setting. No training on the
device. Plan and rules: `44_STAGE_K_PLAN.md` (K3). Script: `scripts/recovery_v2/run_stageK_hardware.py`.

## Size and budget
`--estimate` reports: 2,018 circuits × 512 shots = 1,033,216 shots for all five folds, about 4.3 minutes of device time at
~250 µs per shot (an estimate; IBM reports actual usage). The free Open Plan allows about 10 minutes per 28 days on one
account, so one account is enough. Use one account: the Open Plan is a per-person allowance, and splitting a job across
several accounts to get around it would likely breach IBM's terms. Start with fold `r0f0` alone (441 circuits, about
1 minute), check its usage, then run the other four folds.

## Steps (the token never passes through Claude)
1. Create or sign in to your account at quantum.cloud.ibm.com (you do this yourself).
2. Install the runtime client into the Qiskit environment (Claude asks before downloading it):
   `.venv-qiskit/bin/pip install qiskit-ibm-runtime`
3. Save your credentials **in your own terminal** (not in chat, not in a file in the repo), either with
   `.venv-qiskit/bin/python scripts/recovery_v2/ibm_save_account.py` (hidden prompt; lists your devices afterwards) or:
   ```
   .venv-qiskit/bin/python -c "import getpass; from qiskit_ibm_runtime import QiskitRuntimeService as S; S.save_account(channel='ibm_quantum_platform', token=getpass.getpass('API key (hidden): '), instance=input('instance CRN: '), overwrite=True)"
   ```
   The key is typed at a hidden prompt, so it is neither shown on screen nor kept in the shell history.
   This stores them in `~/.qiskit/qiskit-ibm.json`, outside the repository.
4. Pick a device (Claude can list the ones your plan allows) and run, for example:
   `.venv/bin/python scripts/recovery_v2/run_stageK_hardware.py --backend ibm:ibm_kingston --folds r0f0`
   The job id is written to `runs/recovery_v2/stageK/hardware/pending_*.json` before the script waits for the result.
5. Then the remaining folds: `--folds r0f1,r0f2,r0f3,r0f4`.

Alternative: download IBM's API-key JSON onto this computer and give its path, e.g. `--key_file ~/Downloads/apikey.json`;
the script reads the key at run time and never prints it. `--list_backends` lists the devices the account can use.

## Reporting
Whatever the device returns is reported as it is, labelled post hoc, next to the local exact-sampler dry run and the
simulated depolarizing sweep of Experiment VII. Nothing about hardware enters the manuscript before the run exists.
