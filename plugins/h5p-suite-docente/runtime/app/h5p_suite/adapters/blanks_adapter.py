from adapter_common import find_component, clean_wrapper_metadata, set_params, require_library_version

LIB="H5P.Blanks 1.14"

def valid_blank_line(line):
    if not isinstance(line,str) or not line.strip(): return False
    # Require at least one nonempty *answer* pair.
    parts=line.split("*")
    return len(parts)>=3 and any(parts[i].strip() for i in range(1,len(parts),2))

def validate_input(payload):
    if not isinstance(payload.get("instruction"),str) or not payload["instruction"].strip():
        raise ValueError("BLANKS_INSTRUCTION_REQUIRED")
    qs=payload.get("questions")
    if not isinstance(qs,list) or not qs: raise ValueError("BLANKS_QUESTION_REQUIRED")
    if any(not isinstance(x,str) for x in qs): raise ValueError("BLANKS_QUESTION_TEXT_REQUIRED")
    if not all(valid_blank_line(x) for x in qs):
        raise ValueError("BLANKS_MALFORMED_ANSWER_MARKUP")

def build(donor_content,block):
    payload=block["payload"]; validate_input(payload)
    w=find_component(donor_content,"H5P.Blanks")
    if w is None: raise ValueError("donor lacks Blanks")
    require_library_version(w,LIB)
    params={"text":payload["instruction"],"questions":list(payload["questions"])}
    clean_wrapper_metadata(w,block["block_id"],f"block:{block['block_id']}")
    return set_params(w,params)
