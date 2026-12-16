import os,json,time,uuid,subprocess,threading,shutil
from pathlib import Path
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
BASE=Path(os.getenv("MONSTERIA_DATA","./data"));JOBS=BASE/"jobs";ASSETS=BASE/"assets"
for p in (JOBS,ASSETS):p.mkdir(parents=True,exist_ok=True)
BLENDER=os.getenv("BLENDER_BIN","blender")
app=FastAPI(title="Monsteria AI Studio API",version="0.2.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","*").split(","),allow_methods=["*"],allow_headers=["*"])
class Build(BaseModel):
 prompt:str=Field(min_length=8,max_length=6000)
 detail:str=Field(default="High",pattern="^(High|Very High|Mobile Optimized)$")
 format:str=Field(default="fbx",pattern="^(fbx|glb|blend)$")
def save(i,d):(JOBS/f"{i}.json").write_text(json.dumps(d,ensure_ascii=False))
def read(i):
 p=JOBS/f"{i}.json"
 if not p.exists():raise HTTPException(404,"Job not found")
 return json.loads(p.read_text())
def worker(i,req):
 j=read(i);j.update(status="running",message="Parsing design brief and generating Blender geometry");save(i,j)
 try:
  out=ASSETS/f"{i}.{req.format}";script=Path(__file__).resolve().parents[1]/"blender"/"starter_creature.py"
  cmd=[BLENDER,"--background","--python",str(script),"--","--output",str(out),"--format",req.format,"--prompt",req.prompt,"--detail",req.detail]
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=300)
  if p.returncode:raise RuntimeError((p.stderr or p.stdout)[-3000:])
  if not out.exists() or out.stat().st_size<1000:raise RuntimeError("Blender did not produce a valid asset file")
  j.update(status="completed",message="Prompt-driven Blender geometry generated",asset={"asset_id":i,"filename":out.name,"format":req.format,"size_bytes":out.stat().st_size,"download_url":f"/api/assets/{i}/download"})
 except FileNotFoundError:j.update(status="failed",message="Blender executable missing on worker.")
 except subprocess.TimeoutExpired:j.update(status="failed",message="Model generation exceeded the 5 minute worker limit.")
 except Exception as e:j.update(status="failed",message=str(e)[:3000])
 save(i,j)
@app.get("/")
def root():return {"name":"Monsteria AI Studio","version":"0.2.0","docs":"/docs","health":"/health"}
@app.get("/health")
def health():return {"ok":True,"service":"monsteria-ai-studio","version":"0.2.0","blender_available":bool(shutil.which(BLENDER))}
@app.post("/api/jobs")
def create(req:Build):
 i=str(uuid.uuid4());save(i,{"job_id":i,"status":"queued","message":"Queued","created_at":time.time(),"format":req.format,"prompt":req.prompt})
 threading.Thread(target=worker,args=(i,req),daemon=True).start()
 return {"job_id":i,"status":"queued"}
@app.get("/api/jobs/{i}")
def job(i:str):return read(i)
@app.get("/api/assets/{i}/download")
def download(i:str):
 fs=list(ASSETS.glob(i+".*"))
 if not fs:raise HTTPException(404,"Asset not found")
 return FileResponse(fs[0],filename=fs[0].name)
@app.post("/api/rustudio/prepare")
def prepare(data:dict):
 i=data.get("asset_id");fs=list(ASSETS.glob(str(i)+".*")) if i else []
 if not fs:raise HTTPException(404,"Asset not found")
 return {"message":"Asset manifest prepared. A companion RuStudio importer is required for one-tap transfer.","manifest":{"asset_id":i,"filename":fs[0].name,"format":fs[0].suffix[1:],"size_bytes":fs[0].stat().st_size,"target":"Roblox Studio","confirmation_required":True}}
