from adapter_common import find_component, clean_wrapper_metadata, set_params, require_library_version

LIB="H5P.AdvancedText 1.1"

def build(donor_content, block):
    w=find_component(donor_content,"H5P.AdvancedText")
    if w is None: raise ValueError("donor lacks AdvancedText")
    require_library_version(w,LIB)
    html=block.get("payload",{}).get("html")
    if not isinstance(html,str):
        raise ValueError("ADVANCEDTEXT_HTML_REQUIRED")
    clean_wrapper_metadata(w,block["block_id"],f"block:{block['block_id']}")
    return set_params(w,{"text":html})
