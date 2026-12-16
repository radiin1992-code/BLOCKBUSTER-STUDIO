# Backend
Python 3.11+ and Blender 4.2+ are required.
```bash
pip install -r requirements.txt
export BLENDER_BIN=/path/to/blender
export MONSTERIA_DATA=./data
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
For a public deployment, add authentication, a real queue, object storage, rate limits, worker isolation and HTTPS before accepting untrusted users. Do not expose an OpenAI key in the browser.
