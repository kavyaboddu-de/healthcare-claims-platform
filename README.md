# Healthcare Claims Intelligence Platform
A local batch ETL portfolio project using synthetic insurance claims. No employer data or actual AWS deployment.

## Architecture
```mermaid
flowchart TD
 A[CSV sources] --> B[Bronze / S3 equivalent]
 B --> C[Python validation / Glue equivalent]
 C --> D[Silver Parquet]
 C --> E[Quarantine CSV]
 D --> F[DuckDB warehouse / Redshift equivalent]
 F --> G[SQL marts and Streamlit]
 C --> H[JSON quality report]
```
## Run
Python 3.11 recommended. In Windows PowerShell:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.pipeline
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```
The deterministic demo generates 1,001 rows including five rejected rows. Full-refresh reruns replace warehouse tables; this is not incremental ingestion. Validation checks identifiers, duplicates, dates, amounts and statuses. The JSON report is intended for reuse by a future AI pipeline assistant. AWS services are architectural mappings only; orchestration is a sequential Python script. No real PHI, production security or compliance certification is implied.
