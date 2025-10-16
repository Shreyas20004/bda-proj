# bda-proj — Streamlit app

This repo is ready to deploy on Streamlit Community Cloud. It includes:

- `main.py` — your Streamlit app entrypoint
- `requirements.txt` — Python dependencies used by Streamlit Cloud during deploy
- `requirements.toml` — optional TOML mirror of dependencies (not used by Streamlit Cloud)
- `.streamlit/config.toml` — basic Streamlit configuration
- `.streamlit/secrets.toml.example` — template for secrets; copy to `.streamlit/secrets.toml` locally or add via Streamlit Cloud settings

## Run locally

On Windows PowerShell:

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
streamlit run main.py
```

If you use secrets, copy the example file and fill in your values:

```powershell
New-Item -ItemType Directory -Force -Path .streamlit | Out-Null
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml -Force
# edit .streamlit/secrets.toml with your values
```

## Deploy to Streamlit Community Cloud

1) Push this repo to GitHub, GitLab, or Bitbucket.

2) Visit https://streamlit.io/cloud and create a New app.

3) Select your repo/branch and set Main file path to `main.py`.

4) Click Deploy. Streamlit Cloud will install from `requirements.txt` and start your app.

### Secrets in the Cloud

If your app needs secrets (API keys, etc.), go to the app's Settings → Secrets and paste TOML content like:

```
[api]
token = "YOUR_TOKEN"
```

Locally, store the same content in `.streamlit/secrets.toml` (this file is gitignored).

### Notes on dependencies and Python version

- Streamlit Cloud reads only `requirements.txt` for Python packages. The provided `requirements.toml` is informational for local tooling.
- If the build fails because a pinned version is unavailable on the Cloud image, relax or update the pin in `requirements.txt` and redeploy.
- You can change your app's Python version in the app's Advanced settings on Streamlit Cloud if needed.

## Configuration

The default `.streamlit/config.toml` sets headless mode (default in Cloud) and a light theme. Adjust as desired.

Common tweaks:

```
[server]
maxUploadSize = 200
cookieSecret = "set-via-secrets-in-cloud"

[theme]
primaryColor = "#6c6cff"
base = "light"
```

## Project structure

```
.
├─ main.py
├─ requirements.txt
├─ requirements.toml
└─ .streamlit/
   ├─ config.toml
   └─ secrets.toml.example
```
