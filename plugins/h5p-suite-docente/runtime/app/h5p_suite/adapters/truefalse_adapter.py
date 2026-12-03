from adapter_common import find_component, clean_wrapper_metadata, set_params, require_library_version

LIB="H5P.TrueFalse 1.8"

def validate_input(payload):
    if not isinstance(payload.get("question"),str) or not payload["question"].strip():
        raise ValueError("TRUEFALSE_QUESTION_REQUIRED")
    if type(payload.get("correct")) is not bool:
        raise ValueError("TRUEFALSE_CORRECT_BOOLEAN_REQUIRED")

def build(donor_content,block):
    payload=block["payload"]; validate_input(payload)
    w=find_component(donor_content,"H5P.TrueFalse")
    if w is None: raise ValueError("donor lacks TrueFalse")
    require_library_version(w,LIB)
    params={"question":payload["question"],"correct":"true" if payload["correct"] else "false"}
    clean_wrapper_metadata(w,block["block_id"],f"block:{block['block_id']}")
    return set_params(w,params)
