from adapter_common import find_component, clean_wrapper_metadata, set_params, require_library_version

LIB="H5P.MultiChoice 1.16"

def validate_input(payload):
    q=payload.get("question")
    answers=payload.get("answers")
    if not isinstance(q,str) or not q.strip(): raise ValueError("MULTICHOICE_QUESTION_REQUIRED")
    if not isinstance(answers,list) or len(answers)<2: raise ValueError("MULTICHOICE_MIN_TWO_ANSWERS")
    if any(not isinstance(a,dict) for a in answers): raise ValueError("MULTICHOICE_ANSWER_OBJECT_REQUIRED")
    if any(type(a.get("correct")) is not bool for a in answers): raise ValueError("MULTICHOICE_CORRECT_BOOLEAN_REQUIRED")
    correct=sum(1 for a in answers if a.get("correct") is True)
    incorrect=sum(1 for a in answers if a.get("correct") is False)
    if correct<1: raise ValueError("MULTICHOICE_CORRECT_ANSWER_REQUIRED")
    if incorrect<1: raise ValueError("MULTICHOICE_INCORRECT_ANSWER_REQUIRED")
    for a in answers:
        if not isinstance(a.get("text"),str) or not a["text"].strip():
            raise ValueError("MULTICHOICE_ANSWER_TEXT_REQUIRED")

def build(donor_content,block):
    payload=block["payload"]; validate_input(payload)
    w=find_component(donor_content,"H5P.MultiChoice")
    if w is None: raise ValueError("donor lacks MultiChoice")
    require_library_version(w,LIB)
    answers=[{"text":a["text"],"correct":a["correct"]} for a in payload["answers"]]
    params={"question":payload["question"],"answers":answers}
    clean_wrapper_metadata(w,block["block_id"],f"block:{block['block_id']}")
    return set_params(w,params)
