import base64
import os
import re
import numpy as np
import streamlit as st

def get_base64_image(image_path):
    if not image_path:
        return None
    target_path = None
    if os.path.exists(image_path) and os.path.isfile(image_path):
        target_path = image_path
    else:
        for ext in [".png", ".jpg", ".jpeg", ".webp"]:
            cand = image_path + ext
            if os.path.exists(cand) and os.path.isfile(cand):
                target_path = cand
                break
    if target_path:
        try:
            with open(target_path, "rb") as f:
                raw_bytes = f.read()
                data = base64.b64encode(raw_bytes).decode()
                if raw_bytes.startswith(b'\x89PNG'):
                    mime = "image/png"
                elif raw_bytes.startswith(b'\xff\xd8'):
                    mime = "image/jpeg"
                elif raw_bytes.startswith(b'RIFF') and b'WEBP' in raw_bytes[:16]:
                    mime = "image/webp"
                else:
                    mime = "image/png" if target_path.lower().endswith(".png") else "image/jpeg"
                return f"data:{mime};base64,{data}"
        except Exception:
            return None
    return None

def render_html(html_str):
    clean_lines = [line.strip() for line in html_str.splitlines() if line.strip()]
    clean_html = "\n".join(clean_lines)
    if hasattr(st, "html"):
        st.html(clean_html)
    else:
        st.markdown(clean_html, unsafe_allow_html=True)

def format_plain_friendly(val):
    if val == 0:
        return "0.00"
    if val >= 0.001 and val < 10000:
        return f"{val:.4f}"
    exponent = int(np.floor(np.log10(abs(val))))
    coeff = val / (10**exponent)
    return f"{coeff:.2f} × 10^{exponent}"
