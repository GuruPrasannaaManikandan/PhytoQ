"""Save the user's IBM Quantum credentials locally (~/.qiskit/qiskit-ibm.json). The API key is read at a hidden prompt and is
never printed. After saving, lists the devices the account can use (names only) to confirm that the credentials work."""
import getpass
from qiskit_ibm_runtime import QiskitRuntimeService

print("Paste your IBM Quantum API key at the hidden prompt (nothing will show as you paste), then press Enter.")
key = getpass.getpass("API key (hidden): ").strip()
crn = input("Instance CRN (press Enter to leave empty and let IBM pick your default instance): ").strip() or None
QiskitRuntimeService.save_account(channel="ibm_quantum_platform", token=key, instance=crn, overwrite=True, set_as_default=True)
del key
svc = QiskitRuntimeService()
names = sorted(b.name for b in svc.backends(operational=True, simulator=False))
print("Saved. Devices available to this account:", ", ".join(names) if names else "(none listed)")
print("You can close this tab now; tell Claude it is done.")
