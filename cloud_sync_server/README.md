# ENDO-TWIN NEXUS — Cloud Sync & Server-Compute Backend

Completely isolated inside `cloud_sync_server/` (zero external pip packages required; safe to remove or restore without affecting any existing project files).

## Run Locally (1 command)
```bash
python3 cloud_sync_server/app.py --port 8787
```

## Deploy Free on Render (No Credit Card)
1. Push `cloud_sync_server/` to GitHub.
2. Go to **https://render.com** → **New → Web Service** → connect your repo.
3. Set:
   - **Root Directory:** `cloud_sync_server`
   - **Runtime:** Python 3
   - **Build Command:** *(leave empty)*
   - **Start Command:** `python3 app.py --host 0.0.0.0 --port $PORT`
   - **Instance Type:** Free
4. Click **Create Web Service** → copy your live `https://endo-twin-cloud-sync.onrender.com` URL!

## API Endpoints
- `GET  /health` — Server health check
- `POST /api/auth/register` — Register patient or doctor account (`username`, `password`, optional `doctor_username` & initial `baseline`)
- `POST /api/auth/login` — Log in from Android App, Patient PC, or Doctor PC (returns Bearer `token` + `baseline`)
- `GET  /api/twin/baseline` — Fetch patient's PC self-learned baseline
- `PUT  /api/twin/baseline` — Update patient's self-learned baseline
- `POST /api/twin/sync` — Upload cycle logs, symptoms, or ESP32-S3 wearable readings
- `POST /api/compute/branch` — Run server-side 5-branch screening using the patient's self-learned Z-scores
- `GET  /api/twin/summary` — Fetch synced twin summary (strictly patient-isolated)
- `GET  /api/doctor/patients` — Doctor workstation remote view (returns only linked patients)
- `POST /api/doctor/link` — Link a patient account to a doctor's username

## Run Tests
```bash
.venv/bin/pytest cloud_sync_server/test_cloud_sync.py -v
```
