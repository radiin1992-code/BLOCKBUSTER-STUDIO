import os,json,time,uuid,subprocess,threading,shutil
from pathlib import Path
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
BASE=Path(os.getenv("MONSTERIA_DATA","./data"));JOBS=BASE/"jobs";ASSETS=BASE/"assets"
for p in (JOBS,ASSETS):p.mkdir(parents=True,exist_ok=True)
BLENDER=os.getenv("BLENDER_BIN","blender")
app=FastAPI(title="Monsteria AI Studio API",version="0.1.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","*").split(","),allow_methods=["*"],allow_headers=["*"])
class Build(BaseModel):
 prompt:str=Field(min_length=8,max_length=6000)
 detail:str="High"
 format:str=Field(default="fbx",pattern="^(fbx|glb|blend)$")
def save(i,d):(JOBS/f"{i}.json").write_text(json.dumps(d))
def read(i):
 p=JOBS/f"{i}.json"
 if not p.exists():raise HTTPException(404,"Job not found")
 return json.loads(p.read_text())
def worker(i,req):
 j=read(i);j.update(status="running",message="Blender is generating scene");save(i,j)
 try:
  out=ASSETS/f"{i}.{req.format}";script=Path(__file__).resolve().parents[1]/"blender"/"starter_creature.py"
  p=subprocess.run([BLENDER,"--background","--python",str(script),"--","--output",str(out),"--format",req.format],capture_output=True,text=True,timeout=240)
  if p.returncode:raise RuntimeError((p.stderr or p.stdout)[-2500:])
  j.update(status="completed",message="Blender asset created",asset={"asset_id":i,"filename":out.name,"format":req.format,"download_url":f"/api/assets/{i}/download"})
 except FileNotFoundError:j.update(status="failed",message="Blender executable missing; install Blender on the worker.")
 except Exception as e:j.update(status="failed",message=str(e)[:2500])
 save(i,j)
@app.get("/health")
def health():return {"ok":True,"service":"monsteria-ai-studio","blender_available":bool(shutil.which(BLENDER))}
@app.post("/api/jobs")
def create(req:Build):
 i=str(uuid.uuid4());save(i,{"job_id":i,"status":"queued","message":"Queued","created_at":time.time(),"format":req.format})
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
 return {"message":"Export manifest prepared; a paired RuStudio companion bridge is still required for direct import.","manifest":{"asset_id":i,"filename":fs[0].name,"format":fs[0].suffix[1:],"target":"Roblox Studio","confirmation_required":True}}
