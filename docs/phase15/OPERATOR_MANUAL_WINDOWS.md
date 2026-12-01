# PhytoQ Field Experiment Execution — Windows PowerShell Operator Manual

Run all commands from the repository root (`C:\Users\CH.SC.U4CSE24138\PhytoQ`) using `.venv\Scripts\python.exe`.

```powershell
# 1. Initialize & lock provisional experiment design
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store init-experiment --experiment-id EXP_2027 --project-id PHYTOQ_FIELD

# 2. Generate 5x6x3 (90-plot) RCBD layout + SVG/PDF field maps
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store generate-layout --season 2027 --year 2027 --seed 2027 --out-dir data/field_store/layout

# 3. Register camera & weather station
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store register-camera --camera-id CAM_R10 --model EOS_R10
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store register-weather-station --station-id WX1 --field-id F1 --station-name ATMOS41

# 4. Daily data ingestion
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store import-rgb --input rgb_manifest.json --base-dir raw_images
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store import-weather --input weather.csv --station-id WX1 --tz Europe/Zurich
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store import-iot --input iot_measurements.json
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store import-biology --input qpcr_assays.json

# 5. End-of-day validation, QC, central dashboard & daily plan
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store validate
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store qc --season 2027
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store cross-qc --season 2027
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store central-dashboard --season 2027 --out-dir data/field_store/central_dashboard
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store daily-plan --season 2027 --out-dir data/field_store/daily_ops
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store dataset-acceptance --season 2027
.venv\Scripts\python.exe -m src.field_data.cli --store-dir data/field_store manifest --season 2027 --out data/field_store/reproducibility_manifest.json
```
