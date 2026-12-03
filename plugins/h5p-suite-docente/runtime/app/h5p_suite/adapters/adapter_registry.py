from advanced_text_adapter import build as build_text
from multichoice_adapter import build as build_mc
from truefalse_adapter import build as build_tf
from blanks_adapter import build as build_blanks

BUILDERS={
    "text":build_text,
    "multiple_choice":build_mc,
    "true_false":build_tf,
    "fill_in_blanks":build_blanks
}

def build_component(donor_content,block):
    kind=block.get("kind")
    if kind not in BUILDERS:
        raise ValueError(f"UNSUPPORTED_COMPONENT_KIND:{kind}")
    return BUILDERS[kind](donor_content,block)
