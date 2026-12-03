from __future__ import annotations
import argparse, hashlib, json, mimetypes, os, re, stat, sys, time, urllib.parse, zipfile
from datetime import datetime,timezone
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

PLUGIN=Path(__file__).resolve().parents[2]
WEB=PLUGIN/"runtime"/"web"
RUNTIME=WEB/"vendor"/"runtime"/"dist"
LIB_ROOT=PLUGIN/"runtime"/"h5p"/"libraries"
SERVER_ID="h5p-copilot-docente-local-viewer-v1"
CSP=("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
     "img-src 'self' data: blob:; media-src 'self' blob:; font-src 'self' data:; "
     "connect-src 'self'; frame-src 'self' blob:; worker-src 'self' blob:; "
     "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'self'")
class Blocked(Exception): pass
def sha(data): return hashlib.sha256(data).hexdigest()
def file_sha(p):
 h=hashlib.sha256()
 with Path(p).open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
 return h.hexdigest()
def reject_links(p):
 p=Path(p).absolute()
 for x in (p,*p.parents):
  if x.exists() and (x.is_symlink() or getattr(x,"is_junction",lambda:False)()): raise Blocked("REPARSE_POINT_BLOCKED")
def safe_name(n):
 if not isinstance(n,str) or not n or n.startswith("/") or "\\" in n or "\x00" in n: raise Blocked("UNSAFE_PATH")
 parts=n.rstrip("/").split("/")
 if any(x in {"",".",".."} or x.endswith((" ",".")) or re.search(r'[\x00-\x1f<>:"|?*]',x) for x in parts): raise Blocked("UNSAFE_PATH")
 return "/".join(parts)
def load_json(data):
 def pairs(items):
  out={}
  for k,v in items:
   if k in out: raise Blocked("DUPLICATE_JSON_KEY")
   out[k]=v
  return out
 try:return json.loads(data.decode("utf-8-sig"),object_pairs_hook=pairs)
 except Exception as e:raise Blocked("INVALID_JSON") from e
def scan_refs(obj,content_files):
 refs=[]
 def walk(x):
  if isinstance(x,dict):
   for k,v in x.items():
    if k=="path" and isinstance(v,str) and v:
     if v.startswith(("http://","https://","data:")): continue
     path=safe_name(v)
     ref="content/"+path
     # ZIP paths are compared case-insensitively only after duplicate-case paths are rejected.
     if ref.casefold() not in content_files: raise Blocked("MEDIA_REFERENCE_MISSING:"+path)
     refs.append(ref)
    else: walk(v)
  elif isinstance(x,list):
   for v in x:walk(v)
 walk(obj);return refs
def candidate_info(path,expected,index):
 p=Path(path);reject_links(p)
 if not p.is_file() or not re.fullmatch(r"[0-9a-fA-F]{64}",str(expected)) or file_sha(p)!=expected.lower(): raise Blocked("CANDIDATE_HASH_MISMATCH")
 if p.stat().st_size>512*1024*1024: raise Blocked("CANDIDATE_SIZE_LIMIT")
 try:z=zipfile.ZipFile(p)
 except Exception as e:raise Blocked("INVALID_H5P_ZIP") from e
 with z:
  infos=z.infolist()
  if len(infos)>10000:raise Blocked("ZIP_ENTRY_LIMIT")
  names=set();expanded=0
  for i in infos:
   name=safe_name(i.filename)
   if i.is_dir():continue
   key=name.casefold()
   if key in names:raise Blocked("DUPLICATE_ZIP_PATH")
   names.add(key);expanded+=i.file_size
   if expanded>1024*1024*1024 or i.file_size>512*1024*1024:raise Blocked("ZIP_EXPANSION_LIMIT")
   mode=stat.S_IFMT(i.external_attr>>16)
   if mode not in (0,stat.S_IFREG):raise Blocked("UNSAFE_ZIP_ENTRY")
  if z.testzip() is not None:raise Blocked("ZIP_CRC_ERROR")
  if "h5p.json" not in names or "content/content.json" not in names:raise Blocked("H5P_REQUIRED_FILES_MISSING")
  h5p=load_json(z.read("h5p.json"));content=load_json(z.read("content/content.json"))
  if not isinstance(h5p,dict) or not isinstance(content,dict):raise Blocked("H5P_STRUCTURE_INVALID")
  main=h5p.get("mainLibrary")
  if not isinstance(main,str) or not main.startswith("H5P."):raise Blocked("MAIN_LIBRARY_INVALID")
  deps=h5p.get("preloadedDependencies")
  if not isinstance(deps,list):raise Blocked("DEPENDENCIES_INVALID")
  lib_records={ (x.get("machine_name"),int(x.get("majorVersion",-1)),int(x.get("minorVersion",-1))):x for x in index.get("libraries",[]) if isinstance(x,dict)}
  libs=[]
  for d in deps:
   if not isinstance(d,dict):raise Blocked("DEPENDENCY_ENTRY_INVALID")
   key=(d.get("machineName"),int(d.get("majorVersion",-1)),int(d.get("minorVersion",-1)))
   record=lib_records.get(key)
   if record is None:raise Blocked("LIBRARY_NOT_IN_LOCAL_RUNTIME:"+str(key))
   folder=record["folder"]
   if (folder+"/library.json").casefold() not in names:raise Blocked("PACKAGE_LIBRARY_MISSING:"+folder)
   lib=load_json(z.read(folder+"/library.json"))
   if lib.get("machineName")!=record["machine_name"] or int(lib.get("majorVersion",-1))!=key[1] or int(lib.get("minorVersion",-1))!=key[2]:raise Blocked("PACKAGE_LIBRARY_VERSION_MISMATCH:"+folder)
   part=LIB_ROOT/"parts"/(folder+".h5p")
   if not part.is_file() or file_sha(part)!=record.get("sha256"):raise Blocked("LOCAL_LIBRARY_PART_HASH_MISMATCH:"+folder)
   libs.append(record)
  if not any(x.get("machine_name")==main for x in libs):raise Blocked("MAIN_LIBRARY_DEPENDENCY_MISSING")
  content_files={n for n in names if n.startswith("content/")}
  scan_refs(content,content_files)
  title=str(h5p.get("title") or "Actividad H5P")
  return {"bytes":p.read_bytes(),"sha256":expected.lower(),"metadata":h5p,"content":content,"libs":libs,"title":title}
def static_map():
 result={}
 for p in WEB.rglob("*"):
  if p.is_file() and not p.is_symlink() and not getattr(p,"is_junction",lambda:False)():
   result="/"+p.relative_to(WEB).as_posix()
   yield result,p
def config_for(app,port):
 origin=f"http://127.0.0.1:{port}"
 manifest=load_json((RUNTIME/"MANIFEST.json").read_bytes())
 runtime={"version":manifest["runtime"],"frameJs":origin+"/vendor/runtime/dist/frame.bundle.js","frameCss":origin+"/vendor/runtime/dist/h5p.css","bootJs":origin+"/vendor/runtime/dist/frame-boot.js","l10nJs":origin+"/vendor/runtime/dist/l10n.js","fonts":[{"family":f["family"],"style":f["style"],"weight":str(f["weight"]),"url":origin+"/vendor/runtime/dist/fonts/"+f["file"]} for f in manifest.get("fonts",[])]}
 libs=[]
 for r in app["libs"]:
  libs.append({"folder":r["folder"],"machineName":r["machine_name"],"majorVersion":r["majorVersion"],"minorVersion":r["minorVersion"],"patchVersion":r["patchVersion"],"preloadedDependencies":r.get("preloadedDependencies",[]),"dynamicDependencies":r.get("dynamicDependencies",[]),"size":r["size_bytes"],"sha256":r["sha256"],"url":origin+"/libraries/"+r["folder"]+".h5p"})
 main=app["candidate"]["metadata"]["mainLibrary"]
 labels={"H5P.InteractiveBook":"Libro interactivo","H5P.CoursePresentation":"Presentación de curso","H5P.BranchingScenario":"Escenario ramificado","H5P.InteractiveVideo":"Video interactivo","H5P.QuestionSet":"Conjunto de preguntas"}
 return {"player":{"package":"@missing-elements/h5p-offline-player","version":"1.6.0","trust_mode":"untrusted"},"content_type":{"machine_name":main,"label":labels.get(main,main)},"runtime":runtime,"pack":{"libraries":libs},"candidate":{"title":app["candidate"]["title"],"sha256":app["candidate"]["sha256"]},"live_verified":False,"publish_allowed":False}
class Server(ThreadingHTTPServer):
 daemon_threads=True
 allow_reuse_address=False
class Handler(BaseHTTPRequestHandler):
 server_version="H5PCopilotLocal/1.0";sys_version=""
 def log_message(self,*args):return
 @property
 def app(self):return self.server.app
 def headers_out(self,status,ctype,length,etag=None,extra=None):
  self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(length));self.send_header("Cache-Control","no-store")
  self.send_header("X-Content-Type-Options","nosniff");self.send_header("Referrer-Policy","no-referrer");self.send_header("X-Frame-Options","SAMEORIGIN")
  self.send_header("Cross-Origin-Resource-Policy","same-origin");self.send_header("Content-Security-Policy",CSP);self.send_header("X-H5P-Local-Server",SERVER_ID)
  if etag:self.send_header("ETag",etag)
  for k,v in (extra or {}).items():self.send_header(k,v)
  self.end_headers()
 def serve(self,data,ctype,head=False):
  etag='"'+sha(data)+'"';rh=self.headers.get("Range");extra={"Accept-Ranges":"bytes"}
  if self.headers.get("If-None-Match")==etag:self.headers_out(304,ctype,0,etag);return
  if rh:
   m=re.fullmatch(r"bytes=(\d*)-(\d*)",rh.strip())
   if not m or (not m.group(1) and not m.group(2)):self.headers_out(416,"text/plain",0,etag,{"Content-Range":f"bytes */{len(data)}"});return
   start=int(m.group(1)) if m.group(1) else max(0,len(data)-int(m.group(2)))
   end=int(m.group(2)) if m.group(2) and m.group(1) else len(data)-1
   if start>=len(data) or end<start:self.headers_out(416,"text/plain",0,etag,{"Content-Range":f"bytes */{len(data)}"});return
   end=min(end,len(data)-1);body=data[start:end+1];extra["Content-Range"]=f"bytes {start}-{end}/{len(data)}"
   self.headers_out(206,ctype,len(body),etag,extra)
   if not head:self.wfile.write(body)
   return
  self.headers_out(200,ctype,len(data),etag,extra)
  if not head:self.wfile.write(data)
 def route(self):
  raw=urllib.parse.urlsplit(self.path).path
  decoded=urllib.parse.unquote(raw,errors="strict")
  if "\\" in decoded or "\x00" in decoded or any(x in {".",".."} for x in decoded.split("/")):raise Blocked("UNSAFE_URL_PATH")
  return decoded
 def dispatch(self,head=False):
  try:
   r=self.route()
   if r in {"/","/player"}:
    p=self.app["static"].get("/player.html")
    if not p:raise FileNotFoundError
    self.serve(p.read_bytes(),"text/html; charset=utf-8",head);return
   if r=="/api/health":
    body={"status":"LOCAL_PLAYER_SERVER_READY","server_id":SERVER_ID,"bound_host":self.server.server_address[0],"port":self.server.server_address[1],"candidate_sha256":self.app["candidate"]["sha256"],"live_verified":False,"publish_allowed":False}
    data=(json.dumps(body,separators=(",",":"))+"\n").encode();self.serve(data,"application/json; charset=utf-8",head);return
   if r=="/api/config":
    data=(json.dumps(self.app["config"],ensure_ascii=False,separators=(",",":"))+"\n").encode();self.serve(data,"application/json; charset=utf-8",head);return
   if r=="/candidate.h5p":self.serve(self.app["candidate"]["bytes"],"application/zip",head);return
   if r.startswith("/libraries/"):
    path=self.app["parts"].get(r)
    if not path:raise FileNotFoundError
    self.serve(path.read_bytes(),"application/zip",head);return
   path=self.app["static"].get(r)
   if path:
    ctype=mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if path.suffix.lower()==".js":ctype="text/javascript; charset=utf-8"
    elif path.suffix.lower()==".css":ctype="text/css; charset=utf-8"
    elif path.suffix.lower()==".json":ctype="application/json; charset=utf-8"
    elif path.suffix.lower()==".svg":ctype="image/svg+xml"
    self.serve(path.read_bytes(),ctype,head);return
   self.send_error(404)
  except Blocked as e:self.send_error(400,str(e))
  except (OSError,ValueError,KeyError,zipfile.BadZipFile):self.send_error(500,"LOCAL_RESOURCE_ERROR")
 def do_HEAD(self):self.dispatch(True)
 def do_GET(self):self.dispatch(False)
 def do_POST(self):self.send_error(405,"METHOD_NOT_ALLOWED")
def main():
 p=argparse.ArgumentParser();p.add_argument("--candidate",required=True);p.add_argument("--sha256",required=True);p.add_argument("--state-dir",required=True);p.add_argument("--port",type=int,default=0);a=p.parse_args()
 try:
  state=Path(a.state_dir);reject_links(state)
  state.mkdir(parents=True,exist_ok=True)
  index=load_json((LIB_ROOT/"index.json").read_bytes())
  candidate=candidate_info(a.candidate,a.sha256,index)
  static=dict(static_map());parts={}
  for r in candidate["libs"]:
   path=LIB_ROOT/"parts"/(r["folder"]+".h5p");route="/libraries/"+r["folder"]+".h5p"
   parts[route]=path
  server=Server(("127.0.0.1",a.port),Handler);port=server.server_address[1]
  app={"candidate":candidate,"libs":candidate["libs"],"static":static,"parts":parts}
  app["config"]=config_for(app,port);server.app=app
  info={"server_id":SERVER_ID,"status":"ACTIVE","host":"127.0.0.1","port":port,"url":f"http://127.0.0.1:{port}/player","pid":os.getpid(),"script":str(Path(__file__).resolve()),"candidate_sha256":candidate["sha256"],"started_at_utc":datetime.now(timezone.utc).isoformat()}
  tmp=state/"active.json.tmp";tmp.write_text(json.dumps(info,indent=2)+"\n",encoding="utf-8");tmp.replace(state/"active.json")
  print(json.dumps(info,ensure_ascii=False),flush=True)
  server.serve_forever(poll_interval=0.2)
 except (Blocked,OSError,ValueError,KeyError,zipfile.BadZipFile) as e:
  print(json.dumps({"status":"BLOCKED","code":str(e) if isinstance(e,Blocked) else type(e).__name__+":"+str(e)},ensure_ascii=False),flush=True);return 3
 return 0
if __name__=="__main__":raise SystemExit(main())


