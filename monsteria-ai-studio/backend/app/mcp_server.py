import os, uuid, json, asyncio, urllib.request, urllib.error
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from mcp.server.fastmcp import FastMCP

ACCESS_TOKEN=os.getenv("MCP_ACCESS_TOKEN","").strip()
OWNER_ID=str(uuid.uuid5(uuid.NAMESPACE_URL,ACCESS_TOKEN or "monsteria-mcp-owner"))
API_BASE=os.getenv("MONSTERIA_API_BASE","http://127.0.0.1:8000").rstrip("/")
mcp=FastMCP("Monsteria 3D Studio", instructions="Create Roblox-ready creature models with Blender, check build progress, list previous builds, and retrieve download details. Ask before creating or downloading assets.")

class MCPAuthMiddleware(BaseHTTPMiddleware):
 async def dispatch(self,request,call_next):
  if request.url.path.startswith("/mcp"):
   if not ACCESS_TOKEN:
    return JSONResponse({"error":"MCP_ACCESS_TOKEN is not configured on the server"},status_code=503)
   supplied=request.headers.get("authorization","")
   if supplied != "Bearer "+ACCESS_TOKEN:
    return JSONResponse({"error":"Unauthorized MCP connection"},status_code=401)
  return await call_next(request)

def api(method,path,payload=None):
 data=json.dumps(payload).encode() if payload is not None else None
 req=urllib.request.Request(API_BASE+path,data=data,method=method,headers={"Content-Type":"application/json","X-Monsteria-Owner":OWNER_ID})
 try:
  with urllib.request.urlopen(req,timeout=25) as response:
   raw=response.read()
   return json.loads(raw.decode()) if raw else {"ok":True}
 except urllib.error.HTTPError as exc:
  detail=exc.read().decode(errors="replace")[:1200]
  raise RuntimeError(f"Monsteria API returned HTTP {exc.code}: {detail}")
 except Exception as exc:
  raise RuntimeError(f"Cannot reach Monsteria build engine: {exc}")

@mcp.tool()
async def generate_creature(prompt:str, detail:str="Very High", format:str="fbx")->dict:
 """Generate a detailed creature model and start a Blender build. Formats: fbx, glb, blend."""
 if detail not in ("High","Very High","Mobile Optimized"): raise ValueError("Unsupported detail level")
 if format not in ("fbx","glb","blend"): raise ValueError("Format must be fbx, glb, or blend")
 if len(prompt.strip())<8 or len(prompt)>3000: raise ValueError("Prompt must be 8-3000 characters")
 return await asyncio.to_thread(api,"POST","/api/jobs",{"prompt":prompt,"detail":detail,"format":format})

@mcp.tool()
async def get_build_status(job_id:str)->dict:
 """Check whether a creature build is queued, running, completed, or failed."""
 return await asyncio.to_thread(api,"GET","/api/jobs/"+job_id)

@mcp.tool()
async def list_recent_builds(limit:int=10)->dict:
 """List recent creature builds created through this MCP connection."""
 limit=max(1,min(int(limit),30))
 return await asyncio.to_thread(api,"GET",f"/api/jobs?limit={limit}")

@mcp.tool()
async def get_asset_download_info(asset_id:str)->dict:
 """Get verified download metadata for a completed model. The web app can download the asset using its private device session."""
 job=await asyncio.to_thread(api,"GET","/api/jobs/"+asset_id)
 if job.get("status")!="completed" or not job.get("asset"):
  return {"ready":False,"status":job.get("status"),"message":job.get("message")}
 asset=job["asset"]
 return {"ready":True,"asset_id":asset_id,"filename":asset.get("filename"),"format":asset.get("format"),"size_bytes":asset.get("size_bytes"),"web_app":"https://monsteria-ai-studio.onrender.com","instruction":"Open the web app with the same device session to preview and download this private asset."}

@mcp.tool()
async def monsteria_status()->dict:
 """Check the Blender engine and optional AI and persistent-storage configuration."""
 return await asyncio.to_thread(api,"GET","/health")
