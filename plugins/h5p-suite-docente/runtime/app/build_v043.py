from __future__ import annotations
import argparse, csv, hashlib, html, json, re, stat, sys, uuid, zipfile
from pathlib import Path
APP=Path(__file__).resolve().parent
PLUGIN=APP.parents[1]
sys.path.insert(0,str(APP))
sys.path.insert(0,str(APP/"h5p_suite"/"adapters"))
from h5p_suite.adapters.adapter_registry import build_component
from h5p_suite.adapters.adapter_common import canonical_hash, inner_component
from h5p_suite.validation.semantics_validator import validate_params_from_package

DESIGN_FILES={"MANIFEST_DISENO.json","GUION_PEDAGOGICO.md","SOURCE_LEDGER.json","ACTIVIDADES.json","RECURSOS.json","QA_DISENO.json","INSTRUCCIONES_CODEX.md"}
SUPPORTED={"H5P.AdvancedText":"H5P.AdvancedText 1.1","H5P.MultiChoice":"H5P.MultiChoice 1.16","H5P.TrueFalse":"H5P.TrueFalse 1.8","H5P.Blanks":"H5P.Blanks 1.14","H5P.Image":"H5P.Image 1.1","H5P.Video":"H5P.Video 1.6","H5P.Audio":"H5P.Audio 1.5","H5P.Table":"H5P.Table 1.2"}
MIME_EXT={"image/png":".png","image/jpeg":".jpg","image/gif":".gif","image/webp":".webp","audio/mpeg":".mp3","audio/ogg":".ogg","audio/wav":".wav","audio/mp4":".m4a","video/mp4":".mp4","video/webm":".webm","text/vtt":".vtt","text/csv":".csv"}
NAMESPACE=uuid.UUID("9d019e48-99e3-5db4-b7c4-23b48cf4a802")
class Blocked(Exception): pass

def sha_bytes(data): return hashlib.sha256(data).hexdigest()
def sha_file(path):
 h=hashlib.sha256()
 with Path(path).open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
 return h.hexdigest()
def reject_links(path):
 p=Path(path).absolute()
 for x in (p,*p.parents):
  if x.exists() and (x.is_symlink() or getattr(x,"is_junction",lambda:False)()): raise Blocked("REPARSE_POINT_BLOCKED")
def safe_name(n):
 if not isinstance(n,str) or not n or n.startswith("/") or "\\" in n: raise Blocked("UNSAFE_ZIP_PATH")
 parts=n.rstrip("/").split("/")
 for p in parts:
  if p in ("",".","..") or p.endswith((" ",".")) or re.search(r'[\x00-\x1f<>:"|?*]',p): raise Blocked("UNSAFE_ZIP_PATH")
  if p.split(".")[0].upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}: raise Blocked("UNSAFE_ZIP_PATH")
 return "/".join(parts)
def load_json_bytes(data):
 def pairs(items):
  d={}
  for k,v in items:
   if k in d: raise Blocked("DUPLICATE_JSON_KEY")
   d[k]=v
  return d
 def bad(_): raise Blocked("NONFINITE_JSON")
 try: return json.loads(data.decode("utf-8-sig"),object_pairs_hook=pairs,parse_constant=bad)
 except (ValueError,UnicodeDecodeError) as e: raise Blocked("INVALID_JSON") from e
def archive(path,expected,kind):
 path=Path(path); reject_links(path)
 if not re.fullmatch(r"[0-9a-fA-F]{64}",str(expected)) or not path.is_file() or sha_file(path)!=expected.lower(): raise Blocked("INPUT_HASH_MISMATCH")
 if path.stat().st_size>256*1024*1024: raise Blocked("ZIP_SIZE_LIMIT")
 try: z=zipfile.ZipFile(path)
 except (OSError,zipfile.BadZipFile) as e: raise Blocked("INVALID_ZIP") from e
 with z:
  infos=z.infolist()
  if len(infos)>10000: raise Blocked("ZIP_ENTRY_LIMIT")
  files={}; seen=set(); size=0
  for i in infos:
   n=safe_name(i.filename)
   if i.is_dir(): continue
   key=n.casefold()
   if key in seen: raise Blocked("DUPLICATE_ZIP_PATH")
   seen.add(key)
   mode=stat.S_IFMT(i.external_attr>>16)
   if mode not in (0,stat.S_IFREG) or i.flag_bits&1: raise Blocked("UNSAFE_ZIP_ENTRY")
   size+=i.file_size
   if i.file_size>128*1024*1024 or size>512*1024*1024: raise Blocked("ZIP_EXPANSION_LIMIT")
   if i.file_size>1024*1024 and i.file_size>200*max(1,i.compress_size): raise Blocked("ZIP_RATIO_LIMIT")
   try: files[n]=z.read(i)
   except Exception as e: raise Blocked("ZIP_CRC_ERROR") from e
  if z.testzip() is not None: raise Blocked("ZIP_CRC_ERROR")
 if kind=="design":
  if set(files)!=DESIGN_FILES: raise Blocked("DESIGN_CONTRACT_FILES")
  parsed={n:load_json_bytes(files[n]) for n in ("MANIFEST_DISENO.json","SOURCE_LEDGER.json","ACTIVIDADES.json","RECURSOS.json","QA_DISENO.json")}
  if "HANDOFF_BINDING: EXTERNAL_MISSION_ONLY" not in files["INSTRUCCIONES_CODEX.md"].decode("utf-8-sig"): raise Blocked("HANDOFF_BINDING_MISSING")
 elif kind=="assets":
  if "assets/ASSET_MANIFEST.json" not in files or any(not n.startswith("assets/") for n in files): raise Blocked("ASSET_CONTRACT_FILES")
  parsed={"assets/ASSET_MANIFEST.json":load_json_bytes(files["assets/ASSET_MANIFEST.json"])}
 else: raise Blocked("UNKNOWN_ARCHIVE_KIND")
 return files,parsed

CHAPTER_RE=re.compile(r"(?m)^##\s+(C[0-9A-Za-z_-]+)\s*(?:\||[.\-—:])\s*(.+?)\s*$")
def strip_instructor(body):
 lines=body.splitlines(); out=[]; hidden=False
 for line in lines:
  if re.match(r"^#{2,4}\s*(gu[ií]a docente|respuestas?|clave|solucionario|notas? para codex|uso interno)\b",line.strip(),re.I):
   hidden=True; continue
  if hidden and re.match(r"^#{2,4}\s+",line.strip()): hidden=False
  if not hidden: out.append(line)
 body="\n".join(out)
 body=re.sub(r"(?m)^.*(?:H5P_TIME_PLAN_V1|HANDOFF_BINDING|INSTRUCCIONES_CODEX).*$","",body,flags=re.I)
 return body.strip()
def parse_chapters(data):
 try: text=data.decode("utf-8-sig")
 except UnicodeDecodeError as e: raise Blocked("GUIDE_NOT_UTF8") from e
 text=re.sub(r"<!--.*?-->","",text,flags=re.S)
 ms=list(CHAPTER_RE.finditer(text))
 if not ms or len(ms)>30: raise Blocked("CHAPTER_HEADERS_INVALID")
 ids=[m.group(1) for m in ms]
 if len(ids)!=len(set(ids)): raise Blocked("DUPLICATE_CHAPTER_ID")
 chapters=[]
 for i,m in enumerate(ms):
  end=ms[i+1].start() if i+1<len(ms) else len(text)
  chapters.append({"id":m.group(1),"title":m.group(2).strip(),"body":strip_instructor(text[m.end():end])})
 pre=text[:ms[0].start()].strip()
 if pre: chapters[0]["preamble"]=strip_instructor(pre)
 return chapters
def validate_contract(files,d):
 m=d["MANIFEST_DISENO.json"]; acts=d["ACTIVIDADES.json"]; res=d["RECURSOS.json"]; src=d["SOURCE_LEDGER.json"]; qa=d["QA_DISENO.json"]
 if not isinstance(m,dict) or m.get("contract_version") not in {"0.4.3","1.0.0"}: raise Blocked("CONTRACT_VERSION_UNSUPPORTED")
 contract_version=m["contract_version"]
 if m.get("state") not in {"DESIGN_READY","READY_FOR_CODEX"} or not isinstance(qa,dict) or qa.get("state")!="DESIGN_READY": raise Blocked("DESIGN_QA_NOT_READY")
 for k in ("design_id","unit_topic","course"):
  if not isinstance(m.get(k),str) or not m[k].strip(): raise Blocked("MANIFEST_FIELD_REQUIRED:"+k)
 if contract_version=="0.4.3" and (not isinstance(m.get("degree"),str) or not m["degree"].strip()): raise Blocked("MANIFEST_FIELD_REQUIRED:degree")
 if contract_version=="1.0.0" and m.get("degree") is not None and not isinstance(m.get("degree"),str): raise Blocked("MANIFEST_FIELD_INVALID:degree")
 if not all(isinstance(x,list) for x in (acts,res,src,m.get("artifacts"),m.get("learning_outcomes"))): raise Blocked("CONTRACT_LIST_REQUIRED")
 if set(m["artifacts"])!=DESIGN_FILES: raise Blocked("ARTIFACT_MANIFEST_INVALID")
 sources=set()
 for x in src:
  if not isinstance(x,dict) or not isinstance(x.get("id"),str) or not x["id"].strip() or x["id"] in sources: raise Blocked("SOURCE_ENTRY_INVALID")
  sources.add(x["id"])
  if x.get("url") and not str(x["url"]).startswith("https://"): raise Blocked("SOURCE_URL_NOT_HTTPS")
 aids=set()
 for x in acts:
  if not isinstance(x,dict) or not isinstance(x.get("id"),str) or not x["id"].strip() or x["id"] in aids: raise Blocked("ACTIVITY_ID_INVALID")
  aids.add(x["id"])
  for k in ("stage_id","h5p_candidate","scoring_mode","student_instruction"):
   if not x.get(k): raise Blocked("ACTIVITY_FIELD_REQUIRED:"+k)
  if x.get("scoring_mode") not in {"AUTO","MIXTA","HUMANA","NO_PUNTUABLE"}: raise Blocked("SCORING_MODE_INVALID")
  if any(s not in sources for s in (x.get("source_ids") or [])): raise Blocked("ACTIVITY_SOURCE_REFERENCE_INVALID")
 rids=set()
 for x in res:
  if not isinstance(x,dict) or not isinstance(x.get("id"),str) or not x["id"].strip() or x["id"] in rids: raise Blocked("RESOURCE_ID_INVALID")
  rids.add(x["id"])
  for k in ("chapter_id","type","integration_mode"):
   if not x.get(k): raise Blocked("RESOURCE_FIELD_REQUIRED:"+k)
  if x.get("source_id") and x["source_id"] not in sources: raise Blocked("RESOURCE_SOURCE_REFERENCE_INVALID")
  if x.get("url") and not str(x["url"]).startswith("https://"): raise Blocked("RESOURCE_URL_NOT_HTTPS")
 if m.get("activity_ids") and set(m["activity_ids"])!=aids: raise Blocked("MANIFEST_ACTIVITY_SET_MISMATCH")
 if m.get("source_ids") and not set(m["source_ids"])<=sources: raise Blocked("MANIFEST_SOURCE_ID_MISMATCH")
 chapters=parse_chapters(files["GUION_PEDAGOGICO.md"]); cids={x["id"] for x in chapters}
 if any(x["stage_id"] not in cids for x in acts): raise Blocked("ACTIVITY_CHAPTER_REFERENCE_INVALID")
 if any(x["chapter_id"] not in cids for x in res): raise Blocked("RESOURCE_CHAPTER_REFERENCE_INVALID")
 return m,chapters,acts,res,{"source_ids":sources,"resource_ids":rids,"qa":qa}

def markdown_html(text):
 out=[]; para=[]; lists=[]; listtag=None
 def fp():
  nonlocal para
  if para: out.append("<p>"+"<br>".join(html.escape(x,quote=False) for x in para)+"</p>"); para=[]
 def fl():
  nonlocal lists,listtag
  if listtag: out.append("<"+listtag+">"+"".join("<li>"+html.escape(x,quote=False)+"</li>" for x in lists)+"</"+listtag+">")
  lists=[]; listtag=None
 def table_cells(line):
  s=line.strip()
  if not s.startswith("|"): return None
  if s.endswith("|"): s=s[:-1]
  s=s[1:]
  cells=re.split(r"(?<!\\)\|",s)
  if len(cells)<2: return None
  return [cell.strip().replace(r"\|","|") for cell in cells]
 def table_separator(line,count):
  cells=table_cells(line)
  return bool(cells and len(cells)==count and all(re.fullmatch(r":?-{3,}:?",cell.replace(" ","")) for cell in cells))
 lines=(text or "").splitlines(); i=0
 while i<len(lines):
  header=table_cells(lines[i])
  if header and i+1<len(lines) and table_separator(lines[i+1],len(header)):
   fp(); fl(); rows=[]; j=i+2
   while j<len(lines):
    row=table_cells(lines[j])
    if not row or len(row)!=len(header): break
    rows.append(row); j+=1
   out.append(markdown_table_html(header,rows))
   i=j; continue
  line=lines[i]; i+=1
  s=line.strip()
  if not s: fp(); fl(); continue
  h=re.match(r"^(#{1,4})\s+(.+)$",s)
  if h: fp(); fl(); n=min(6,len(h.group(1))+1); out.append(f"<h{n}>"+html.escape(h.group(2),quote=False)+f"</h{n}>"); continue
  b=re.match(r"^[-*+]\s+(.+)$",s); n=re.match(r"^\d+[.)]\s+(.+)$",s)
  if b or n:
   fp(); tag="ul" if b else "ol"
   if listtag and tag!=listtag: fl()
   listtag=tag; lists.append((b or n).group(1)); continue
  fl(); para.append(s)
 fp(); fl()
 return "\n".join(out)
def table_cells(line):
 s=line.strip()
 if not s.startswith("|"): return None
 if s.endswith("|"): s=s[:-1]
 cells=re.split(r"(?<!\\)\|",s[1:])
 if len(cells)<2: return None
 return [cell.strip().replace(r"\|","|") for cell in cells]
def table_separator(line,count):
 cells=table_cells(line)
 return bool(cells and len(cells)==count and all(re.fullmatch(r":?-{3,}:?",cell.replace(" ","")) for cell in cells))
def markdown_table_at(lines,start):
 header=table_cells(lines[start])
 if not header or start+1>=len(lines) or not table_separator(lines[start+1],len(header)): return None
 rows=[]; j=start+2
 while j<len(lines):
  row=table_cells(lines[j])
  if not row or len(row)!=len(header): break
  rows.append(row); j+=1
 return header,rows,j
def markdown_table_html(header,rows):
 ths="".join('<th scope="col">&nbsp;'+html.escape(cell,quote=False)+"&nbsp;</th>" for cell in header)
 body="".join("<tr>"+"".join("<td>&nbsp;"+html.escape(cell,quote=False)+"&nbsp;</td>" for cell in row)+"</tr>" for row in rows)
 return '<figure class="table"><table class="h5p-table"><thead><tr>'+ths+"</tr></thead><tbody>"+body+"</tbody></table></figure>"
def markdown_segments(text):
 lines=(text or "").splitlines(); segments=[]; plain=[]; i=0
 def flush_plain():
  if plain:
   rendered=markdown_html("\n".join(plain))
   if rendered.strip(): segments.append(("text",rendered))
   plain.clear()
 while i<len(lines):
  table=markdown_table_at(lines,i)
  if table:
   flush_plain(); header,rows,j=table
   segments.append(("table",markdown_table_html(header,rows))); i=j; continue
  plain.append(lines[i]); i+=1
 flush_plain()
 return segments
def merge(dst,src):
 for k,v in src.items():
  if isinstance(v,dict) and isinstance(dst.get(k),dict): merge(dst[k],v)
  else: dst[k]=v
def new_component(templates,machine,params,item_id,title,design_id):
 expected=SUPPORTED.get(machine)
 record=templates.get("component_templates",{}).get(machine)
 if not isinstance(record,dict) or record.get("library")!=expected: raise Blocked("LIBRARY_VERSION_UNVERIFIED:"+machine)
 wrapper=json.loads(json.dumps(record))
 if machine in {"H5P.AdvancedText","H5P.MultiChoice","H5P.TrueFalse","H5P.Blanks"}:
  kind={"H5P.AdvancedText":"text","H5P.MultiChoice":"multiple_choice","H5P.TrueFalse":"true_false","H5P.Blanks":"fill_in_blanks"}[machine]
  payload=params.copy()
  if machine=="H5P.TrueFalse": payload={"question":params.get("question"),"correct":params.get("correct")=="true"}
  if machine=="H5P.Blanks": payload={"instruction":params.get("text"),"questions":params.get("questions")}
  if machine=="H5P.AdvancedText" and "html" in payload: payload={"html":payload["html"]}
  try:
   built=build_component(templates["component_templates"],{"block_id":design_id+":"+item_id,"kind":kind,"payload":payload})
   cooked=inner_component(built)
   defaults=json.loads(json.dumps(wrapper.get("params",{}))); merge(defaults,cooked.get("params",{}))
   if machine=="H5P.MultiChoice":
    for i,src in enumerate(params.get("answers",[])):
     if i<len(defaults.get("answers",[])):
      for extra in ("tipsAndFeedback",):
       if extra in src: defaults["answers"][i][extra]=src[extra]
    if "overallFeedback" in params: defaults["overallFeedback"]=params["overallFeedback"]
   if machine!="H5P.AdvancedText": merge(defaults,params)
   wrapper["params"]=defaults
  except (ValueError,KeyError,TypeError) as e: raise Blocked("ADAPTER_REJECTED:"+machine+":"+str(e)) from e
 else: wrapper["params"]=params
 wrapper["subContentId"]=str(uuid.uuid5(NAMESPACE,f"{design_id}|{machine}|{item_id}"))
 wrapper["metadata"]={"contentType":machine.removeprefix("H5P."),"license":"U","title":title or item_id}
 return wrapper
def question_html(a):
 parts=[]
 for k in ("stimulus","student_instruction"):
  if isinstance(a.get(k),str) and a[k].strip(): parts.append(markdown_html(a[k]))
 return "\n".join(parts)
def feedback_html(v): return markdown_html(v) if isinstance(v,str) and v.strip() else ""
def multichoice_params(a,t):
 spec=a.get("interaction_spec") if isinstance(a.get("interaction_spec"),dict) else {}
 opts=spec.get("options")
 if isinstance(opts,list):
  answers=[]
  for o in opts:
   if not isinstance(o,dict) or not isinstance(o.get("text"),str) or type(o.get("correct")) is not bool: raise Blocked("MULTICHOICE_OPTION_SCHEMA_INVALID")
   answers.append({"text":o["text"],"correct":o["correct"]})
 else:
  correct=a.get("correct_answer"); correct=correct if isinstance(correct,list) else [correct]
  wrong=a.get("plausible_distractors"); wrong=wrong if isinstance(wrong,list) else ([wrong] if isinstance(wrong,str) else [])
  if not correct or not all(isinstance(x,str) and x.strip() for x in correct): raise Blocked("MULTICHOICE_CORRECT_ANSWER_REQUIRED")
  if not wrong or not all(isinstance(x,str) and x.strip() for x in wrong): raise Blocked("MULTICHOICE_DISTRACTORS_REQUIRED")
  answers=[{"text":x,"correct":True} for x in correct]+[{"text":x,"correct":False} for x in wrong]
 if len(answers)<2 or not any(x["correct"] for x in answers) or not any(not x["correct"] for x in answers): raise Blocked("MULTICHOICE_REQUIRES_CORRECT_AND_INCORRECT")
 if len({x["text"] for x in answers})!=len(answers): raise Blocked("MULTICHOICE_DUPLICATE_OPTION")
 p=json.loads(json.dumps(t["component_templates"]["H5P.MultiChoice"]["params"]))
 p["question"]=question_html(a); p["answers"]=answers
 p.setdefault("behaviour",{})
 p["behaviour"].setdefault("enableCheckButton",True)
 p["overallFeedback"]={"overallFeedback":[{"from":0,"to":100}]}
 if not p["question"]: raise Blocked("MULTICHOICE_QUESTION_REQUIRED")
 fb=a.get("feedback_incorrect")
 for answer in answers:
  chosen=feedback_html(a.get("feedback_correct")) if answer["correct"] else (feedback_html(fb.get(answer["text"])) if isinstance(fb,dict) else feedback_html(fb))
  if chosen: answer["tipsAndFeedback"]={"chosenFeedback":chosen,"notChosenFeedback":""}
 partial=a.get("feedback_partial")
 if isinstance(partial,str) and partial.strip(): p["overallFeedback"]={"overallFeedback":[{"from":0,"to":100,"feedback":partial}]}
 return p
def truefalse_params(a,t):
 answer=a.get("correct_answer")
 if type(answer) is not bool:
  if isinstance(answer,str) and answer.strip().lower() in {"true","false"}: answer=answer.strip().lower()=="true"
  else: raise Blocked("TRUEFALSE_EXPLICIT_BOOLEAN_REQUIRED")
 p=json.loads(json.dumps(t["component_templates"]["H5P.TrueFalse"]["params"]))
 p["question"]=question_html(a); p["correct"]="true" if answer else "false"
 p.setdefault("behaviour",{})
 for key,field in (("feedbackOnCorrect","feedback_correct"),("feedbackOnWrong","feedback_incorrect")):
  v=feedback_html(a.get(field))
  if v: p["behaviour"][key]=v
 if not p["question"]: raise Blocked("TRUEFALSE_QUESTION_REQUIRED")
 return p
def blanks_feedback(value,label):
 # Overall feedback runs after Check. H5P.Blanks has no per-wrong-value hook.
 # For a map of response -> feedback, render conditional guidance, not a claim
 # that the corresponding wrong value was actually entered.
 if value is None or value == "": return ""
 if isinstance(value,str): return html.escape(value,quote=False)
 if isinstance(value,dict):
  if not all(isinstance(k,str) and k.strip() and isinstance(v,str) and v.strip() for k,v in value.items()):
   raise Blocked("BLANKS_FEEDBACK_FORMAT_UNSUPPORTED:"+label)
  return "<br>".join(html.escape(k,quote=False)+": "+html.escape(v,quote=False) for k,v in value.items())
 if isinstance(value,list) and all(isinstance(v,str) and v.strip() for v in value):
  return "<br>".join(html.escape(v,quote=False) for v in value)
 raise Blocked("BLANKS_FEEDBACK_FORMAT_UNSUPPORTED:"+label)
def blanks_params(a,t):
 spec=a.get("interaction_spec") if isinstance(a.get("interaction_spec"),dict) else {}
 questions=spec.get("questions")
 if questions is None:
  x=a.get("correct_answer"); questions=x if isinstance(x,list) else ([x] if isinstance(x,str) else None)
  fallback=str(a.get("h5p_fallback") or "").strip().lower()
  if (isinstance(questions,list) and questions and all(isinstance(x,str) and x.strip() and "*" not in x for x in questions)
      and fallback.startswith("fill in the blanks") and ("con respuesta" in fallback or "with answer" in fallback)):
   questions=["*"+x.strip()+"*" for x in questions]
 if not isinstance(questions,list) or not questions or not all(isinstance(x,str) for x in questions): raise Blocked("BLANKS_EXPLICIT_MARKUP_REQUIRED")
 for line in questions:
  parts=line.split("*")
  if len(parts)<3 or not any(parts[i].strip() for i in range(1,len(parts),2)): raise Blocked("BLANKS_MARKED_ANSWER_REQUIRED")
 p=json.loads(json.dumps(t["component_templates"]["H5P.Blanks"]["params"]))
 # H5P.Question floors scoreRatio*100 and selects the first matching range.
 correct_fb=blanks_feedback(a.get("feedback_correct"),"correct")
 wrong_fb=blanks_feedback(a.get("feedback_incorrect"),"incorrect")
 partial_fb=blanks_feedback(a.get("feedback_partial"),"partial")
 # Preserve each supplied conditional explanation. Show only after Check,
 # within the score range; never alter the question or answer markup.
 if isinstance(a.get("feedback_incorrect"),dict) and wrong_fb:
  wrong_fb="Orientaciones según la respuesta ingresada (consulte la que corresponda):<br>"+wrong_fb
 if isinstance(a.get("feedback_partial"),dict) and partial_fb:
  partial_fb="Orientaciones para respuestas parciales (consulte la que corresponda):<br>"+partial_fb
 partial_combined="<br>".join(dict.fromkeys(x for x in (partial_fb,wrong_fb) if x))
 ranges=[]
 for lo,hi,value in ((0,0,wrong_fb),(1,99,partial_combined),(100,100,correct_fb)):
  entry={"from":lo,"to":hi}
  if value: entry["feedback"]=value
  ranges.append(entry)
 p["overallFeedback"]={"overallFeedback":ranges}
 p["text"]=question_html(a); p["questions"]=questions
 if not p["text"]: raise Blocked("BLANKS_INSTRUCTION_REQUIRED")
 return p
def rights_code(value):
 norm=str(value).strip().upper().replace("-"," ").replace("_"," ")
 for label,code in (("CC0 1.0","CC0 1.0"),("CC0","CC0 1.0"),("CC BY SA","CC BY-SA"),("CC BY","CC BY"),("PUBLIC DOMAIN","PD")):
  if norm==label or norm.startswith(label+" "): return code
 return "U"
def assets_data(files,parsed,contract_version="0.4.3"):
 if files is None: return {},{}
 m=parsed.get("assets/ASSET_MANIFEST.json")
 if not isinstance(m,dict) or not isinstance(m.get("assets"),list): raise Blocked("ASSET_MANIFEST_SCHEMA_INVALID")
 out={}; bytes_by_id={}; expected={"assets/ASSET_MANIFEST.json"}
 for r in m["assets"]:
  if not isinstance(r,dict): raise Blocked("ASSET_RECORD_INVALID")
  aid=r.get("asset_id"); path=safe_name(r.get("path","")); mime=r.get("mime") or r.get("media_type")
  if not isinstance(aid,str) or not aid or aid in out: raise Blocked("ASSET_ID_INVALID")
  if path not in files or not path.startswith("assets/") or path=="assets/ASSET_MANIFEST.json": raise Blocked("ASSET_FILE_MISSING")
  expected.add(path); data=files[path]
  if sha_bytes(data)!=str(r.get("sha256","")).lower(): raise Blocked("ASSET_HASH_MISMATCH:"+aid)
  if r.get("bytes") is not None and int(r["bytes"])!=len(data): raise Blocked("ASSET_SIZE_MISMATCH:"+aid)
  if mime not in MIME_EXT: raise Blocked("ASSET_MIME_UNSUPPORTED:"+str(mime))
  if contract_version=="1.0.0" and r.get("redistribution_authorized") is False: raise Blocked("ASSET_REDISTRIBUTION_NOT_AUTHORIZED:"+aid)
  if not str(r.get("rights","")).strip() or not str(r.get("origin") or r.get("rights","")).strip(): raise Blocked("ASSET_RIGHTS_ORIGIN_REQUIRED:"+aid)
  if mime.startswith("image/") and r.get("decorative") is not True and not str(r.get("alt","")).strip(): raise Blocked("ASSET_ALT_REQUIRED:"+aid)
  normalized=dict(r); normalized["mime"]=mime; normalized.setdefault("origin",r.get("rights")); out[aid]=normalized; bytes_by_id[aid]=data
 if set(files)!=expected: raise Blocked("UNMANIFESTED_ASSET_FILE")
 return out,bytes_by_id
def copy_asset(r,data,category,used):
 aid=re.sub(r"[^A-Za-z0-9_-]","_",r["asset_id"])
 rel=category+"/"+aid+MIME_EXT[r["mime"]]
 if rel in used and used[rel]!=data: raise Blocked("ASSET_DESTINATION_COLLISION")
 used[rel]=data
 return {"path":rel,"mime":r["mime"]}
def resource_wrapper(r,records,asset_bytes,t,design_id,used):
 rid=r["id"]; title=str(r.get("title") or rid); mode=r["integration_mode"]
 if mode in {"link_only","data_interpretation"} and not r.get("asset_id"):
  url=r.get("url")
  if url and not str(url).startswith("https://"): raise Blocked("RESOURCE_URL_NOT_HTTPS")
  instruction=r.get("observation_instructions") or r.get("instructions") or r.get("pedagogical_purpose") or "Revisa el recurso indicado."
  body="<h3>"+html.escape(title)+"</h3><p>"+html.escape(str(instruction))+"</p>"
  if url: body+='<p><a href="'+html.escape(url,quote=True)+'" rel="noopener noreferrer" target="_blank">'+html.escape(title)+"</a></p>"
  if r.get("fallback"): body+="<p><strong>Alternativa:</strong> "+html.escape(str(r["fallback"]))+"</p>"
  w=new_component(t,"H5P.AdvancedText",{"html":body},rid,title,design_id)
  return {"content":w,"useSeparator":"auto"},{"resource_id":rid,"component":"H5P.AdvancedText","mode":mode,"status":"MAPPED_LINK"}
 if mode not in {"embed_h5p_native","data_interpretation"}: raise Blocked("RESOURCE_INTEGRATION_UNSUPPORTED:"+rid)
 aid=r.get("asset_id")
 if aid not in records: raise Blocked("RESOURCE_ASSET_REQUIRED:"+rid)
 a=records[aid]; data=asset_bytes[aid]; mime=a["mime"]; typ=str(r["type"]).lower()
 if mime.startswith("image/") and typ in {"image","graphic","illustration","visual","bar_chart","chart","graph","flow_diagram","diagram","infographic","line_chart_png","bar_chart_png","chart_png"}:
  f=copy_asset(a,data,"images",used)
  params={"file":{**f,"copyright":{"license":rights_code(a["rights"])}}, "alt":a.get("alt",""),"decorative":bool(a.get("decorative",False)),"contentName":title}
  machine="H5P.Image"
 elif mime=="text/csv" and typ in {"table","data","dataset"}:
  try: rows=list(csv.reader(data.decode("utf-8-sig").splitlines()))
  except Exception as e: raise Blocked("CSV_INVALID:"+rid) from e
  if not rows or any(len(x)!=len(rows[0]) for x in rows): raise Blocked("CSV_TABLE_SHAPE_INVALID:"+rid)
  params={"text":markdown_table_html(rows[0],rows[1:])}; machine="H5P.Table"
 elif mime.startswith("audio/") and typ in {"audio","podcast","sound"}:
  f=copy_asset(a,data,"audios",used); params=json.loads(json.dumps(t["component_templates"]["H5P.Audio"]["params"]))
  params["files"]=[{**f,"copyright":{"license":rights_code(a["rights"])}}]; params["contentName"]=title; params["autoplay"]=False; machine="H5P.Audio"
 elif mime.startswith("video/") and typ in {"video","animation","clip"}:
  f=copy_asset(a,data,"videos",used); params=json.loads(json.dumps(t["component_templates"]["H5P.Video"]["params"]))
  params["sources"]=[{**f,"copyright":{"license":rights_code(a["rights"])}}]
  params.setdefault("visuals",{})["controls"]=True; params["visuals"]["poster"]={"path":"","mime":""}; params.setdefault("playback",{})["autoplay"]=False; params["playback"]["loop"]=False
  tracks=[]
  for cid,cap in records.items():
   if cap.get("mime")=="text/vtt" and (cap.get("caption_for_asset_id")==aid or cap.get("resource_id")==rid):
    tf=copy_asset(cap,asset_bytes[cid],"subtitles",used)
    tracks.append({"label":cap.get("label") or "Subtítulos","kind":cap.get("kind") or "subtitles","srcLang":cap.get("srcLang") or "es","track":tf})
  params["a11y"]=tracks; machine="H5P.Video"
 else: raise Blocked("RESOURCE_TYPE_MIME_MISMATCH:"+rid)
 w=new_component(t,machine,params,rid,title,design_id)
 return {"content":w,"useSeparator":"auto"},{"resource_id":rid,"asset_id":aid,"asset_sha256":a["sha256"],"component":machine,"mode":mode,"status":"MAPPED_NATIVE"}

def resolve_component(value):
 if not isinstance(value,str): return None
 raw=value.strip(); low=re.sub(r"\s+"," ",raw.lower())
 aliases={"text":"H5P.AdvancedText","advanced text":"H5P.AdvancedText","h5p.advancedtext":"H5P.AdvancedText","multiple_choice":"H5P.MultiChoice","multiple choice":"H5P.MultiChoice","single choice":"H5P.MultiChoice","single choice set":"H5P.MultiChoice","multichoice":"H5P.MultiChoice","h5p.multichoice":"H5P.MultiChoice","true_false":"H5P.TrueFalse","true false":"H5P.TrueFalse","truefalse":"H5P.TrueFalse","h5p.truefalse":"H5P.TrueFalse","fill_in_blanks":"H5P.Blanks","fill in the blanks":"H5P.Blanks","blanks":"H5P.Blanks","h5p.blanks":"H5P.Blanks"}
 if low in aliases: return aliases[low]
 if any(low.startswith(x+" ") for x in ("multiple choice","single choice set","fill in the blanks","true false")):
  return {"multiple choice":"H5P.MultiChoice","single choice set":"H5P.MultiChoice","fill in the blanks":"H5P.Blanks","true false":"H5P.TrueFalse"}[next(x for x in ("multiple choice","single choice set","fill in the blanks","true false") if low.startswith(x+" "))]
 if raw in SUPPORTED: return raw
 if raw in SUPPORTED.values(): return raw.split(" ")[0]
 return None

def build_activity(a,t,design_id,docs):
 aid=a["id"]; mode=a["scoring_mode"]; cand=str(a["h5p_candidate"])
 if mode in {"HUMANA","NO_PUNTUABLE"}:
  body=question_html(a)
  if mode=="HUMANA":
   docs["student"].append({"id":aid,"prompt":a.get("stimulus") or "","instruction":a.get("student_instruction") or ""})
   docs["teacher"].append({"id":aid,"rubric":a.get("rubric"),"answer_key":a.get("correct_answer"),"expected_response":a.get("expected_response")})
   body+="<p><strong>Registre su respuesta en el cuaderno complementario. Esta actividad requiere revisión humana.</strong></p>"
  w=new_component(t,"H5P.AdvancedText",{"html":body},aid,aid,design_id)
  return {"content":w,"useSeparator":"auto"},{"activity_id":aid,"mode":mode,"requested_component":cand,"component":"H5P.AdvancedText","status":"MAPPED_STATIC_WITH_COMPLEMENT","payload_sha256":canonical_hash(a)}
 machine=resolve_component(cand); fallback_used=False
 if machine is None:
  fallback=a.get("h5p_fallback"); machine=resolve_component(fallback); fallback_used=machine is not None
 if machine not in SUPPORTED: raise Blocked("ACTIVITY_COMPONENT_UNSUPPORTED:"+aid+":"+cand)
 if mode!="AUTO": raise Blocked("MIXED_SCORING_NOT_IMPLEMENTED:"+aid)
 spec=a.get("interaction_spec") if isinstance(a.get("interaction_spec"),dict) else {}
 if machine=="H5P.MultiChoice":
  if spec.get("kind") not in (None,"selection") and not fallback_used: raise Blocked("INTERACTION_KIND_UNSUPPORTED:"+aid)
  params=multichoice_params(a,t)
 elif machine=="H5P.TrueFalse": params=truefalse_params(a,t)
 elif machine=="H5P.Blanks": params=blanks_params(a,t)
 elif machine=="H5P.AdvancedText": params={"html":question_html(a)}
 else: raise Blocked("AUTO_ACTIVITY_NOT_SCORABLE:"+aid+":"+machine)
 w=new_component(t,machine,params,aid,aid,design_id)
 comp=inner_component(w)
 return {"content":w,"useSeparator":"auto"},{"activity_id":aid,"mode":mode,"requested_component":cand,"component":machine,"fallback_used":fallback_used,"status":"MAPPED_AUTO_FALLBACK" if fallback_used else "MAPPED_AUTO","payload_sha256":canonical_hash(a),"rendered_params_sha256":canonical_hash(comp.get("params",{}))}
def library_closure(used,index):
 records={}
 for r in index.get("libraries",[]):
  if isinstance(r,dict) and r.get("machine_name"):
   records[(r["machine_name"],int(r["majorVersion"]),int(r["minorVersion"]))]=r
 needed=set(); active=set()
 def add(key):
  if key in needed: return
  if key in active: raise Blocked("LIBRARY_DEPENDENCY_CYCLE")
  r=records.get(key)
  if not r: raise Blocked("LIBRARY_DEPENDENCY_MISSING:"+str(key))
  active.add(key)
  for dep in r.get("preloadedDependencies",[])+r.get("dynamicDependencies",[]):
   add((dep["machineName"],int(dep["majorVersion"]),int(dep["minorVersion"])))
  active.remove(key); needed.add(key)
 add(("H5P.InteractiveBook",1,15)); add(("H5P.Column",1,22))
 for machine in used:
  if machine in {"H5P.InteractiveBook","H5P.Column"}: continue
  v=SUPPORTED.get(machine)
  if not v: raise Blocked("UNAUTHORIZED_LIBRARY:"+machine)
  m=re.match(r"(.+)\s+(\d+)\.(\d+)$",v); add((m.group(1),int(m.group(2)),int(m.group(3))))
 return sorted(needed,key=lambda x:(x[0]!="FontAwesome",x[0],x[1],x[2])),records
def write_zip(path,files):
 path=Path(path)
 if path.exists(): raise Blocked("OUTPUT_MUST_BE_NEW")
 path.parent.mkdir(parents=True,exist_ok=True)
 temp=path.with_name(path.name+".tmp")
 if temp.exists(): raise Blocked("TEMP_OUTPUT_EXISTS")
 with zipfile.ZipFile(temp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9,strict_timestamps=True) as z:
  for name in sorted(files):
   safe_name(name); info=zipfile.ZipInfo(name,(1980,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
   info.create_system=0; info.external_attr=(stat.S_IFREG|0o644)<<16
   z.writestr(info,files[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 temp.replace(path)
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--design",required=True,type=Path); p.add_argument("--design-sha256",required=True)
 p.add_argument("--assets",type=Path); p.add_argument("--assets-sha256")
 p.add_argument("--output",required=True,type=Path)
 a=p.parse_args()
 try:
  if bool(a.assets)!=bool(a.assets_sha256): raise Blocked("ASSET_PATH_HASH_PAIR_REQUIRED")
  if a.output.exists() or a.output.is_symlink() or getattr(a.output,"is_junction",lambda:False)(): raise Blocked("OUTPUT_MUST_BE_NEW")
  design_files,d=archive(a.design,a.design_sha256,"design")
  manifest,chapters,activities,resources,meta=validate_contract(design_files,d)
  asset_files,asset_parsed=(None,None)
  if a.assets: asset_files,asset_parsed=archive(a.assets,a.assets_sha256,"assets")
  records,asset_bytes=assets_data(asset_files,asset_parsed,manifest["contract_version"])
  assets_by_resource={}
  for aid,record in records.items():
   if record.get("mime")=="text/vtt": continue
   rid=record.get("resource_id")
   if rid:
    if rid in assets_by_resource: raise Blocked("RESOURCE_ASSET_AMBIGUOUS:"+str(rid))
    assets_by_resource[rid]=aid
  resource_records=[]
  known_resource_ids={r["id"] for r in resources}
  for original in resources:
   r=dict(original)
   if r.get("source_id") and r["source_id"] not in meta["source_ids"]: raise Blocked("RESOURCE_SOURCE_REFERENCE_INVALID")
   if not r.get("url") and isinstance(r.get("location"),str) and r["location"].startswith("https://"): r["url"]=r["location"]
   aid=assets_by_resource.get(r["id"])
   if aid:
    if r.get("integration_mode")=="data_interpretation": r["asset_id"]=aid
    elif r.get("integration_mode")=="embed_h5p_native" and r.get("asset_id") not in (None,aid): raise Blocked("RESOURCE_ASSET_REFERENCE_MISMATCH:"+r["id"])
   resource_records.append(r)
  for aid,record in records.items():
   if record.get("resource_id") and record["resource_id"] not in known_resource_ids: raise Blocked("ASSET_RESOURCE_REFERENCE_INVALID:"+aid)
  t=json.loads((PLUGIN/"runtime/h5p/templates.json").read_text(encoding="utf-8-sig"))
  index=json.loads((PLUGIN/"runtime/h5p/libraries/index.json").read_text(encoding="utf-8-sig"))
  used={"H5P.InteractiveBook","H5P.Column","H5P.AdvancedText"}
  pages=[]; fidelity=[]; docs={"student":[],"teacher":[]}; all_asset_files={}
  for ch in chapters:
   wrappers=[]
   narrative=ch.get("preamble","")+("\n\n" if ch.get("preamble") and ch.get("body") else "")+ch.get("body","")
   if narrative.strip():
    for segment_index,(segment_type,segment_html) in enumerate(markdown_segments(narrative)):
     if segment_type=="table":
      w=new_component(t,"H5P.Table",{"text":segment_html},ch["id"]+f":narrative-table:{segment_index}",ch["title"],manifest["design_id"])
      used.add("H5P.Table")
     else:
      w=new_component(t,"H5P.AdvancedText",{"html":segment_html},ch["id"]+f":narrative-text:{segment_index}",ch["title"],manifest["design_id"])
     wrappers.append({"content":w,"useSeparator":"auto"})
    fidelity.append({"chapter_id":ch["id"],"kind":"narrative","payload_sha256":canonical_hash(narrative),"status":"PRESERVED"})
   local_assets={}
   # Place learning resources before questions so students can consult them.
   for r in resource_records:
    if r["chapter_id"]!=ch["id"]: continue
    wrapper,entry=resource_wrapper(r,records,asset_bytes,t,manifest["design_id"],local_assets)
    if wrapper:
     wrappers.append(wrapper); used.add(inner_component(wrapper["content"])["library"].split(" ")[0])
    fidelity.append(entry)
   for rpath,data in local_assets.items():
    if rpath in all_asset_files and all_asset_files[rpath]!=data: raise Blocked("ASSET_DESTINATION_COLLISION")
    all_asset_files[rpath]=data
   for act in activities:
    if act["stage_id"]!=ch["id"]: continue
    wrapper,entry=build_activity(act,t,manifest["design_id"],docs)
    wrappers.append(wrapper); used.add(inner_component(wrapper["content"])["library"].split(" ")[0])
    fidelity.append(entry)
   page={"params":{"content":wrappers},"library":"H5P.Column 1.22","subContentId":str(uuid.uuid5(NAMESPACE,f'{manifest["design_id"]}|chapter|{ch["id"]}')),"metadata":{"contentType":"Column","license":"U","title":ch["title"]}}
   pages.append(page); fidelity.append({"chapter_id":ch["id"],"title_sha256":canonical_hash(ch["title"]),"component_count":len(wrappers),"status":"BUILT"})
  content=json.loads(json.dumps(t["content_top_level"])); content["chapters"]=pages
  h5p=json.loads(json.dumps(t["h5p_json"])); h5p["title"]=manifest["unit_topic"].strip(); h5p["language"]="es"; h5p["defaultLanguage"]="es"
  closure,library_records=library_closure(used,index)
  h5p["preloadedDependencies"]=[{"machineName":m,"majorVersion":ma,"minorVersion":mi} for m,ma,mi in closure]
  package={"h5p.json":(json.dumps(h5p,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode(),"content/content.json":(json.dumps(content,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()}
  for path,data in all_asset_files.items(): package["content/"+path]=data
  libroot=PLUGIN/"runtime/h5p/libraries/files"
  for dep in h5p["preloadedDependencies"]:
   m=dep["machineName"]; ma=int(dep["majorVersion"]); mi=int(dep["minorVersion"])
   folder=f"{m}-{ma}.{mi}"; src=libroot/folder
   if not src.is_dir(): raise Blocked("LIBRARY_FILES_MISSING:"+folder)
   for f in sorted(src.rglob("*")):
    if f.is_symlink() or getattr(f,"is_junction",lambda:False)(): raise Blocked("LIBRARY_REPARSE_POINT")
    if f.is_file(): package[folder+"/"+f.relative_to(src).as_posix()]=f.read_bytes()
  write_zip(a.output,package)
  errors=[]
  for page in pages:
   errors+=validate_params_from_package(a.output,page["library"],page["params"])
   for w in page["params"]["content"]:
    c=inner_component(w["content"]); params=c.get("params",{})
    # H5P.Video runtime consumes a11y as an array, while its editor semantics
    # describes the same values under the a11y.videoTrack group. Validate the
    # editor shape without changing the runtime payload.
    semantic_params=params
    if c.get("library")=="H5P.Video 1.6" and isinstance(params.get("a11y"),list):
     semantic_params=json.loads(json.dumps(params)); semantic_params["a11y"]={"videoTrack":semantic_params["a11y"]}
    errors+=validate_params_from_package(a.output,c["library"],semantic_params)
  if errors:
   a.output.unlink(missing_ok=True); raise Blocked("SEMANTICS_VALIDATION_FAILED:"+"|".join(errors[:20]))
  with zipfile.ZipFile(a.output) as z:
   if z.testzip() is not None: raise Blocked("OUTPUT_ZIP_CRC_ERROR")
   names=set(z.namelist())
   if not {"h5p.json","content/content.json"}<=names: raise Blocked("OUTPUT_STRUCTURE_INVALID")
   refs=[]
   for page in pages:
    for w in page["params"]["content"]:
     c=inner_component(w["content"]); params=c.get("params",{})
     for field in ("file","poster"):
      x=params.get(field)
      if isinstance(x,dict) and x.get("path"): refs.append("content/"+x["path"])
     for field in ("files","sources"):
      for x in params.get(field,[]) if isinstance(params.get(field),list) else []:
       if x.get("path"): refs.append("content/"+x["path"])
     for x in params.get("a11y",[]) if isinstance(params.get("a11y"),list) else []:
      if x.get("track",{}).get("path"): refs.append("content/"+x["track"]["path"])
   if any(r not in names for r in refs): raise Blocked("MEDIA_REFERENCE_MISSING")
  digest=sha_file(a.output)
  lock={"schema_version":1,"lock_type":"H5P_DESIGN_FIDELITY_LOCK","immutable_by_default":True,"design_sha256":a.design_sha256.lower(),"assets_sha256":a.assets_sha256.lower() if a.assets_sha256 else None,"design_id":manifest["design_id"],"design_version":manifest.get("design_version"),"chapter_ids":[x["id"] for x in chapters],"activity_ids":[x["id"] for x in activities],"resource_ids":[x["id"] for x in resources],"entries":fidelity,"payload_values_stored":False,"candidate_sha256":digest}
  (a.output.parent/"FIDELITY_MAP.json").write_text(json.dumps(lock,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
  if docs["student"]:
   lines=["# Cuaderno de actividades — "+manifest["unit_topic"],"","Registre aquí las respuestas abiertas. Estas respuestas requieren revisión humana.",""]
   for x in docs["student"]: lines += ["## "+x["id"],x["prompt"],x["instruction"],"","Respuesta:","","____________________________________________________________","","____________________________________________________________",""]
   (a.output.parent/"STUDENT_WORKSHEET.md").write_text("\n".join(lines),encoding="utf-8")
  if docs["teacher"]:
   folder=a.output.parent/"teacher_only"; folder.mkdir(parents=True,exist_ok=True)
   lines=["# Solo uso docente — "+manifest["unit_topic"],"","No entregar al estudiante. Las respuestas abiertas requieren evaluación humana.",""]
   for x in docs["teacher"]: lines += ["## "+x["id"],"### Rúbrica",json.dumps(x["rubric"],ensure_ascii=False,indent=2),"### Clave suministrada",json.dumps(x["answer_key"],ensure_ascii=False,indent=2),"### Respuesta esperada",json.dumps(x["expected_response"],ensure_ascii=False,indent=2),""]
   (folder/"TEACHER_RUBRIC.md").write_text("\n".join(lines),encoding="utf-8")
  result={"schema_version":1,"request_id":str(uuid.uuid5(NAMESPACE,manifest["design_id"]+"|"+a.design_sha256+"|"+str(a.assets_sha256 or ""))),"status":"COMPLETE","scope":"private_local_candidate","blockers":[],"warnings":[],"artifacts":[{"path":a.output.name,"sha256":digest,"bytes":a.output.stat().st_size,"audience":"student_resource_candidate"}],"chapter_count":len(chapters),"activity_count":len(activities),"resource_count":len(resources),"main_library":h5p["mainLibrary"],"libraries":h5p["preloadedDependencies"],"live_verified":False,"publish_allowed":False,"teacher_distribution_ready":False}
  # Explicit audience classification: never package the teacher key as student material.
  for rel,audience in (("STUDENT_WORKSHEET.md","student_resource_candidate"),("teacher_only/TEACHER_RUBRIC.md","teacher_only"),("FIDELITY_MAP.json","internal_qa")):
   file=a.output.parent/rel
   if file.is_file(): result["artifacts"].append({"path":rel,"sha256":sha_file(file),"bytes":file.stat().st_size,"audience":audience})
  (a.output.parent/"SUITE_EXECUTION_RESULT.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
  print(json.dumps(result,ensure_ascii=False)); return 0
 except (Blocked,OSError,KeyError,TypeError,ValueError,zipfile.BadZipFile) as e:
  code=str(e) if isinstance(e,Blocked) else type(e).__name__+":"+str(e)
  print(json.dumps({"status":"BLOCKED","code":code},ensure_ascii=False)); return 3
if __name__=="__main__": raise SystemExit(main())












