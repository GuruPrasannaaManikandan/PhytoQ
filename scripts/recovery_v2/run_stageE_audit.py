"""recovery_v2 Stage E (doc 13): read-only repository / provenance / artifact audit. Writes only runs/recovery_v2/stageE/.
No file is moved, modified or deleted outside that folder.

E2  re-hash every raw file listed in the three download manifests and compare with the recorded sha256
E4  sha256 manifest of every file under runs/recovery_v2 (stages 3-8, B, C, D) and of the processed inputs
E1  static checks: py_compile of all recovery_v2 code, import of src.recovery_v2 modules, third-party imports vs
    requirements.txt, hard-coded absolute paths, git tracked / untracked inventory, large tracked files
"""
from pathlib import Path
import sys, json, hashlib, subprocess, py_compile, importlib, ast, re, time, platform
from concurrent.futures import ThreadPoolExecutor
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
OUT = ROOT / "runs/recovery_v2/stageE"; OUT.mkdir(parents=True, exist_ok=True)


def sha(p, n=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(n), b""): h.update(b)
    return h.hexdigest()


res = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "python": sys.version.split()[0], "platform": platform.platform()}
# ---------------- E2 dataset verification
man = ["data/raw/recovery_v1_download_manifest.json", "data/raw/recovery_v1_download_manifest_images.json", "data/raw/recovery_v2_download_manifest_extra_leaves.json"]
ent = {}
for m in man:
    d = json.load(open(ROOT / m))
    for f in d["files"]: ent[f["path"].replace("\\", "/")] = (f["sha256"], f["bytes"], m)
def chk(item):
    p, (h, b, m) = item; fp = ROOT / p
    if not fp.exists(): return p, m, "missing"
    if fp.stat().st_size != b: return p, m, "size_mismatch"
    return p, m, ("ok" if sha(fp) == h else "hash_mismatch")
with ThreadPoolExecutor(8) as ex: rows = list(ex.map(chk, ent.items()))
import pandas as pd
R = pd.DataFrame(rows, columns=["path", "manifest", "status"]); R.to_csv(OUT / "E2_raw_checksum_verification.csv", index=False)
res["E2_raw_files"] = dict(listed_unique=len(R), **R.status.value_counts().to_dict())
raw_all = [p for p in (ROOT / "data/raw").rglob("*") if p.is_file() and not p.name.endswith(".json")]
res["E2_raw_files_on_disk_not_in_manifest"] = sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in raw_all if str(p.relative_to(ROOT)).replace("\\", "/") not in ent)[:50]
# ---------------- E4 artifact manifest
art = []
for base in ["runs/recovery_v2", "data/processed/metadata", "data/processed/recovery_v2", "data/processed/weather"]:
    for p in sorted((ROOT / base).rglob("*")):
        if p.is_file() and "stageE" not in p.parts and "__pycache__" not in p.parts: art.append((p, p.stat().st_size))
def h2(x): p, s = x; return str(p.relative_to(ROOT)).replace("\\", "/"), s, sha(p)
with ThreadPoolExecutor(8) as ex: A = pd.DataFrame(list(ex.map(h2, art)), columns=["path", "bytes", "sha256"])
A.to_csv(OUT / "E4_artifact_manifest.csv", index=False)
A["area"] = A.path.str.extract(r"^(runs/recovery_v2/[^/]+|data/processed/[^/]+)")[0]
res["E4_artifacts"] = dict(files=len(A), total_MB=round(A.bytes.sum() / 1e6, 1), by_area=A.groupby("area").bytes.agg(["count", "sum"]).assign(MB=lambda x: (x["sum"] / 1e6).round(1))[["count", "MB"]].to_dict("index"))
# ---------------- E1 static checks
code = sorted(list((ROOT / "src/recovery_v2").glob("*.py")) + list((ROOT / "scripts/recovery_v2").glob("*.py")) + list((ROOT / "tests/recovery_v2").glob("*.py")) + list((ROOT / "src/recovery").glob("*.py")))
comp = {}
for p in code:
    try: py_compile.compile(str(p), doraise=True, cfile=str(OUT / "pyc_tmp.pyc")); comp[str(p.relative_to(ROOT))] = "ok"
    except Exception as e: comp[str(p.relative_to(ROOT))] = f"error: {e}"
(OUT / "pyc_tmp.pyc").unlink(missing_ok=True)
res["E1_py_compile"] = dict(files=len(comp), errors={k: v for k, v in comp.items() if v != "ok"})
imp = {}
for m in ["src.recovery_v2." + p.stem for p in sorted((ROOT / "src/recovery_v2").glob("*.py")) if p.stem != "__init__"] + ["src.recovery.r1"]:
    try: importlib.import_module(m); imp[m] = "ok"
    except Exception as e: imp[m] = f"error: {type(e).__name__}: {e}"
res["E1_imports"] = imp
third = set()
for p in code:
    for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import): third |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module: third.add(n.module.split(".")[0])
std = set(sys.stdlib_module_names) | {"src", "run_stageC_models", "run_stageB_architectures", "run_stage8_lambda_nested", "run_stage6b_models", "run_stage7_quantum", "audit_recompute", "run_stageD", "run_stageC_analysis", "run_stage6_fusion", "run_stage5_baselines", "cohort_survival_structure", "run_image_features", "run_stageB_analysis", "verify_stageC", "verify_stageB", "make_reference", "run_stage6e_confounding"}
third = sorted(t for t in third if t not in std and not t.startswith("run_") and not t.startswith("verify_"))
req = {re.split(r"[<>=]", l.strip())[0].lower() for l in (ROOT / "requirements.txt").read_text().splitlines() if l.strip() and not l.startswith("#")}
alias = {"sklearn": "scikit-learn", "PIL": "pillow", "yaml": "pyyaml", "cv2": "opencv-python"}
vers = {}
for t in third:
    try: vers[t] = getattr(importlib.import_module(t), "__version__", "?")
    except Exception as e: vers[t] = f"NOT IMPORTABLE ({type(e).__name__})"
res["E1_third_party"] = {t: dict(installed=vers[t], in_requirements_txt=alias.get(t, t).lower() in req) for t in third}
hard = {}
for p in code:
    for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if re.search(r"['\"][A-Za-z]:[\\/]|['\"]/(home|Users|mnt)/", l): hard.setdefault(str(p.relative_to(ROOT)), []).append(i)
res["E1_hardcoded_abs_paths"] = hard
g = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout
res["git"] = dict(head=g("rev-parse", "HEAD").strip(), branch=g("rev-parse", "--abbrev-ref", "HEAD").strip(), n_commits=len(g("log", "--oneline").splitlines()),
                  remote_branches=g("branch", "-r").split(), tracked_files=len(g("ls-files").splitlines()),
                  status_porcelain=g("status", "--porcelain").splitlines(), ignored_top=sorted({l.split("/")[0] for l in g("status", "--porcelain", "--ignored").splitlines() if l.startswith("!!")}))
tr = [(l, (ROOT / l).stat().st_size) for l in g("ls-files").splitlines() if (ROOT / l).exists()]
res["git"]["tracked_MB"] = round(sum(s for _, s in tr) / 1e6, 1); res["git"]["tracked_over_5MB"] = sorted([(l, round(s / 1e6, 1)) for l, s in tr if s > 5e6], key=lambda x: -x[1])
res["git"]["runs_recovery_v2_tracked"] = sum(1 for l, _ in tr if l.startswith("runs/recovery_v2"))
res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
json.dump(res, open(OUT / "stageE_audit.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in res.items() if k not in ("git",)}, indent=1, default=str)[:6000]); print("git:", {k: v for k, v in res["git"].items() if k != "status_porcelain"})
