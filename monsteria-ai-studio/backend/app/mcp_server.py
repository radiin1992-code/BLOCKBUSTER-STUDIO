import os, uuid, json, asyncio, urllib.request, urllib.error
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from mcp.server.fastmcp import FastMCP, Context

ACCESS_TOKEN=os.getenv("MCP_ACCESS_TOKEN","").strip()
OWNER_ID=str(uuid.uuid5(uuid.NAMESPACE_URL,ACCESS_TOKEN or "monsteria-mcp-owner"))
API_BASE=os.getenv("MONSTERIA_API_BASE","http://127.0.0.1:8000").rstrip("/")
mcp=FastMCP("Monsteria 3D Studio", instructions="Build Roblox-ready creature models with Blender. Use generate_creature to start a build, get_build_status to check it, list_recent_builds for this connection's history, and get_asset_download_info for completed exports. Ask before starting a build.")

class MCPAuthMiddleware(BaseHTTPMiddleware):
 async def dispatch(self,request,call_next):
  if request.url.path.startswith("/mcp") and ACCESS_TOKEN:
   if request.headers.get("authorization","") != "Bearer "+ACCESS_TOKEN:
    return JSONResponse({"error":"Unauthorized MCP connection"},status_code=401)
  return await call_next(request)

def session_owner(ctx):
 return str(uuid.uuid5(uuid.NAMESPACE_URL,"monsteria-mcp-session:"+str(ctx.session_id)))

def api(method,path,payload=None,owner=None):
 data=json.dumps(payload).encode() if payload is not None else None
 req=urllib.request.Request(API_BASE+path,data=data,method=method,headers={"Content-Type":"application/json","X-Monsteria-Owner":owner or OWNER_ID})
 try:
  with urllib.request.urlopen(req,timeout=30) as response:
   raw=response.read()
   return json.loads(raw.decode()) if raw else {"ok":True}
 except urllib.error.HTTPError as exc:
  detail=exc.read().decode(errors="replace")[:1200]
  raise RuntimeError(f"Monsteria engine HTTP {exc.code}: {detail}")
 except Exception as exc:
  raise RuntimeError(f"Cannot reach Monsteria engine: {exc}")

@mcp.tool()
async def generate_creature(prompt:str, detail:str="Very High", format:str="fbx", ctx:Context=None)->dict:
 """Generate a creature model using Blender. Formats: fbx, glb, blend."""
 if detail not in ("High","Very High","Mobile Optimized"): raise ValueError("Unsupported detail level")
 if format not in ("fbx","glb","blend"): raise ValueError("Format must be fbx, glb, or blend")
 if len(prompt.strip())<8 or len(prompt)>3000: raise ValueError("Prompt must be 8-3000 characters")
 return await asyncio.to_thread(api,"POST","/api/jobs",{"prompt":prompt,"detail":detail,"format":format},session_owner(ctx))

@mcp.tool()
async def get_build_status(job_id:str, ctx:Context)->dict:
 """Check the status and design summary of a build started in this MCP session."""
 return await asyncio.to_thread(api,"GET","/api/jobs/"+job_id,None,session_owner(ctx))

@mcp.tool()
async def list_recent_builds(limit:int=10, ctx:Context=None)->dict:
 """List recent builds created in this MCP session."""
 limit=max(1,min(int(limit),30))
 return await asyncio.to_thread(api,"GET",f"/api/jobs?limit={limit}",None,session_owner(ctx))

@mcp.tool()
async def get_asset_download_info(asset_id:str, ctx:Context)->dict:
 """Get verified download details for a completed export."""
 job=await asyncio.to_thread(api,"GET","/api/jobs/"+asset_id,None,session_owner(ctx))
 if job.get("status")!="completed" or not job.get("asset"):
  return {"ready":False,"status":job.get("status"),"message":job.get("message")}
 asset=job["asset"]
 return {"ready":True,"asset_id":asset_id,"filename":asset.get("filename"),"format":asset.get("format"),"size_bytes":asset.get("size_bytes"),"web_app":"https://monsteria-ai-studio.onrender.com","instruction":"Open the Monsteria web app using the same device session to preview and download this private asset."}

@mcp.tool()
async def monsteria_status(ctx:Context)->dict:
 """Check Blender availability and optional AI planner and persistent-storage status."""
 return await asyncio.to_thread(api,"GET","/health",None,session_owner(ctx))
