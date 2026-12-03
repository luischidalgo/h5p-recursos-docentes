from __future__ import annotations
import json, re, zipfile
from pathlib import Path

def _type_ok(value,t):
    if t=="text": return isinstance(value,str)
    if t=="boolean": return isinstance(value,bool)
    if t=="number": return isinstance(value,(int,float)) and not isinstance(value,bool)
    if t=="select": return isinstance(value,(str,int,float,bool))
    if t=="group": return isinstance(value,dict)
    if t=="list": return isinstance(value,list)
    if t=="library": return isinstance(value,dict)
    return True

def _defaultable(field):
    if field.get("optional") is True or "default" in field:
        return True
    if field.get("type")=="group":
        return all(_defaultable(x) for x in field.get("fields",[]))
    return False

def _validate_fields(obj, fields, path="$"):
    errors=[]
    if not isinstance(obj,dict):
        return [f"{path}: expected object"]
    for f in fields:
        name=f.get("name")
        if not name: continue
        p=f"{path}.{name}"
        if name not in obj:
            if not _defaultable(f):
                errors.append(f"{p}: missing required field")
            continue
        v=obj[name]; t=f.get("type")
        if not _type_ok(v,t):
            errors.append(f"{p}: expected {t}, got {type(v).__name__}")
            continue
        if t=="group":
            errors.extend(_validate_fields(v,f.get("fields",[]),p))
        elif t=="list":
            if "min" in f and len(v)<int(f["min"]): errors.append(f"{p}: below min")
            if "max" in f and len(v)>int(f["max"]): errors.append(f"{p}: above max")
            child=f.get("field",{})
            for i,item in enumerate(v):
                if child.get("type")=="group":
                    errors.extend(_validate_fields(item,child.get("fields",[]),f"{p}[{i}]"))
                elif child.get("type") and not _type_ok(item,child.get("type")):
                    errors.append(f"{p}[{i}]: wrong type")
        elif t=="select":
            opts=f.get("options",[])
            values=[x.get("value") if isinstance(x,dict) else x for x in opts]
            if values and v not in values: errors.append(f"{p}: value not in options")
    return errors

def _find_library_dir(z,machine,major,minor):
    target=f"{machine}-{major}.{minor}/semantics.json"
    if target in z.namelist(): return target
    return None

def validate_params_from_package(h5p_path, library_string, params):
    m=re.match(r"^(.+)\s+(\d+)\.(\d+)$",library_string)
    if not m: return ["invalid library string"]
    machine,major,minor=m.group(1),int(m.group(2)),int(m.group(3))
    with zipfile.ZipFile(h5p_path) as z:
        sem=_find_library_dir(z,machine,major,minor)
        if sem is None: return [f"semantics missing for {library_string}"]
        fields=json.loads(z.read(sem).decode("utf-8-sig"))
    return _validate_fields(params,fields)
