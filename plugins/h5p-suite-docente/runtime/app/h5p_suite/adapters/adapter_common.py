from __future__ import annotations
import copy, hashlib, json, re, uuid, zipfile
from pathlib import Path

NAMESPACE = uuid.UUID("9d019e48-99e3-5db4-b7c4-23b48cf4a802")

def deterministic_uuid(key:str)->str:
    return str(uuid.uuid5(NAMESPACE,key))

def canonical_hash(obj)->str:
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def inner_component(wrapper):
    if not isinstance(wrapper,dict):
        raise ValueError("wrapper must be object")
    c=wrapper.get("content")
    if isinstance(c,dict) and isinstance(c.get("library"),str):
        return c
    if isinstance(wrapper.get("library"),str):
        return wrapper
    raise ValueError("component payload not found")

def find_component(obj,machine_name):
    if isinstance(obj,dict):
        try:
            c=inner_component(obj)
            if c.get("library","").split(" ")[0]==machine_name:
                return copy.deepcopy(obj)
        except Exception:
            pass
        for v in obj.values():
            r=find_component(v,machine_name)
            if r is not None: return r
    elif isinstance(obj,list):
        for v in obj:
            r=find_component(v,machine_name)
            if r is not None: return r
    return None

def clean_wrapper_metadata(wrapper,title,subcontent_key):
    c=inner_component(wrapper)
    c["subContentId"]=deterministic_uuid(subcontent_key)
    c["metadata"]={
        "contentType":c.get("library","").split(" ")[0].replace("H5P.",""),
        "license":"U",
        "title":title
    }
    return wrapper

def set_params(wrapper, params):
    c=inner_component(wrapper)
    c["params"]=params
    return wrapper

def get_library_string(wrapper):
    return inner_component(wrapper)["library"]

def require_library_version(wrapper, expected):
    actual=get_library_string(wrapper)
    if actual!=expected:
        raise ValueError(f"library mismatch expected={expected} actual={actual}")

def load_donor_content(h5p_path):
    with zipfile.ZipFile(h5p_path) as z:
        return json.loads(z.read("content/content.json").decode("utf-8-sig"))
