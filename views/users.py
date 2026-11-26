"""Intended Users and Applications landing page."""

import os

from components.helpers import get_base64_image, render_html
from config import BASE_DIR


def render():
    # Match the CRISP Overview hero so the two landing pages share one brand treatment.
    hero_background = get_base64_image(os.path.join(BASE_DIR, "bg_crisp_overview.png"))
    crisp_mark = get_base64_image(os.path.join(BASE_DIR, "crisp_mark_transparent.png"))
    footer_background = get_base64_image(os.path.join(BASE_DIR, "bg-imge.png"))

    audiences = [
        (
            "Intended Users _Applications_Envir.webp",
            "Environmental Research Institutions &amp; Academic Organisations",
            "Researchers, scientists and academic professionals working in environmental engineering, environmental sciences, toxicology, contaminated site assessment and environmental risk assessment can use CRISP for quantitative risk evaluation, research applications and comparative assessment of contaminated sites.",
        ),
        (
            "Intended Users _Applications_Regulatory.png",
            "Regulatory &amp; Government Agencies",
            "Regulatory authorities and government agencies involved in environmental monitoring, contaminated-site management and remediation planning can use CRISP as a decision-support tool for interpreting human health risk assessment results and supporting the prioritisation of contaminated sites.",
        ),
        (
            "Intended Users _Applications_Environmental Consultants.png",
            "Environmental Consultants &amp; Technical Professionals",
            "Environmental consultants, risk assessors and professionals engaged in site investigation, environmental monitoring, contaminated-site assessment and remediation planning can use the platform to conduct quantitative human health risk assessments and compare site-specific risk profiles.",
        ),
        (
            "Intended Users _Applications_Industries.png",
            "Industries &amp; Site Owners",
            "Industrial establishments, facility operators and organisations responsible for managing potentially contaminated sites can use CRISP to evaluate potential human health risks associated with site contamination and understand remediation priorities across multiple sites.",
        ),
    ]

    cards = []
    for filename, title, description in audiences:
        image = get_base64_image(os.path.join(BASE_DIR, filename))
        image_html = f'<img src="{image}" alt="" />' if image else '<span aria-hidden="true">●</span>'
        cards.append(
            f'<article class="intended-audience-card"><div class="intended-card-title">'
            f'<div class="intended-icon">{image_html}</div><h3>{title}</h3></div>'
            f'<p>{description}</p></article>'
        )

    hero_style = (
        f"background-image:url('{hero_background}');"
        if hero_background
        else "background:linear-gradient(110deg,#f3faf5,#d9eff3);"
    )
    footer_style = f"background-image:url('{footer_background}');" if footer_background else ""
    mark_html = f'<img class="intended-mark" src="{crisp_mark}" alt="" />' if crisp_mark else ""

    render_html(f"""
    <style>
      .intended-page {{ width:100%; min-height:calc(100vh - clamp(44px,4.45vw,90px) - 4px); box-sizing:border-box; padding:0 1.15% 1.2%; color:#173b37; font-family:Inter,'Segoe UI',Arial,sans-serif; {footer_style} background-repeat:no-repeat; background-position:center bottom; background-size:100% auto; }}
      .intended-page * {{ box-sizing:border-box; }}
      @keyframes intended-fade-up {{ from {{ opacity:0; transform:translateY(16px); }} to {{ opacity:1; transform:translateY(0); }} }}
      @keyframes intended-hero-arrive {{ from {{ opacity:0; transform:translateY(-10px); }} to {{ opacity:1; transform:translateY(0); }} }}
      @keyframes intended-watermark-float {{ 0%,100% {{ transform:translateY(0); }} 50% {{ transform:translateY(-7px); }} }}
      .intended-hero {{ height:clamp(150px,12.9vw,220px); width:calc(100% + 2.2%); margin-left:-1.1%; position:relative; overflow:hidden; display:flex; align-items:center; isolation:isolate; }}
      .intended-hero-bg {{ position:absolute; inset:0; z-index:-1; {hero_style} background-size:100% 100%; background-position:center center; }}
      .intended-hero-brand {{ position:relative; top:-1.2vw; display:flex; align-items:center; margin-left:9.5%; padding-bottom:14px; animation:intended-hero-arrive .65s cubic-bezier(.2,.7,.25,1) both; }}
      .intended-mark {{ width:clamp(82px,7.7vw,138px); height:clamp(90px,8.2vw,148px); object-fit:contain; margin-right:2.4vw; mix-blend-mode:multiply; }}
      .intended-wordmark {{ color:#043d32; font-size:clamp(70px,7vw,120px); font-weight:850; letter-spacing:-.065em; line-height:.95; margin-right:2.4vw; white-space:nowrap; }}
      .intended-brand-copy {{ border-left:2px solid #0a4d3d; padding-left:1.2vw; }}
      .intended-brand-copy h1 {{ color:#073f35 !important; font-size:clamp(18px,1.62vw,29px) !important; font-weight:800 !important; line-height:1.12 !important; margin:0 0 .4vw !important; }}
      .intended-brand-copy p {{ display:inline-block; color:#17462e !important; background:#bce79f; border-radius:20px; padding:.34vw .9vw; margin:0 !important; font-size:clamp(9px,.72vw,13px) !important; font-weight:700 !important; white-space:nowrap; }}
      .intended-tagline {{ position:absolute; z-index:1; left:38%; bottom:5%; margin:0; color:#1e463f; font-size:clamp(14px,.92vw,18px); letter-spacing:.04em; white-space:nowrap; }}
      .intended-content {{ position:relative; margin-top:0; padding:1.2vw 1.55vw 1.35vw; border:1px solid #dce9e4; border-radius:16px; background:rgba(255,255,255,.91); box-shadow:0 3px 12px rgba(10,70,51,.10); animation:intended-fade-up .65s .12s cubic-bezier(.2,.7,.25,1) both; }}
      .intended-heading-row {{ display:flex; align-items:center; justify-content:space-between; gap:12px; }}
      .intended-heading {{ display:flex; align-items:center; gap:.7vw; margin:0 !important; color:#143d37 !important; font-size:clamp(16px,1.25vw,22px) !important; line-height:1.2 !important; font-weight:800 !important; }}
      .intended-info-icon {{ display:inline-flex; width:1.65em; height:1.65em; align-items:center; justify-content:center; border-radius:50%; background:#075b43; color:#fff; font-size:.9em; font-weight:800; flex:0 0 auto; }}
      .intended-info {{ color:#263e39; font-size:clamp(10px,.78vw,13px); white-space:nowrap; }}
      .intended-info b {{ display:inline-flex; align-items:center; justify-content:center; width:1.2em; height:1.2em; color:#fff; background:#075b43; border-radius:50%; margin-right:.25em; }}
      .intended-intro {{ margin:.75vw 0 .8vw !important; color:#243431 !important; font-size:clamp(10px,.8vw,13px) !important; line-height:1.42 !important; text-align:left !important; }}
      .intended-divider {{ border:0; border-top:1px solid #d6e3de; margin:.85vw 0 .9vw; }}
      .intended-label {{ margin:0 0 .7vw; color:#07543f; font-size:clamp(10px,.78vw,13px); font-weight:750; text-transform:uppercase; }}
      .intended-cards {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.85vw; }}
      .intended-audience-card {{ min-height:clamp(105px,14vh,135px); padding:.7vw .9vw; border:1px solid #d4e1dc; border-radius:12px; background:rgba(255,255,255,.75); box-shadow:0 2px 7px rgba(18,52,45,.08); animation:intended-fade-up .55s cubic-bezier(.2,.7,.25,1) both; transition:translate .22s ease, box-shadow .22s ease, border-color .22s ease; }}
      .intended-audience-card:nth-child(1) {{ animation-delay:.22s; }}
      .intended-audience-card:nth-child(2) {{ animation-delay:.32s; }}
      .intended-audience-card:nth-child(3) {{ animation-delay:.42s; }}
      .intended-audience-card:nth-child(4) {{ animation-delay:.52s; }}
      .intended-audience-card:hover {{ translate:0 -4px; border-color:#9ccdb6; box-shadow:0 8px 18px rgba(18,75,53,.15); }}
      .intended-card-title {{ display:flex; align-items:center; gap:.65vw; margin-bottom:.5vw; }}
      .intended-icon {{ display:flex; flex:0 0 auto; width:clamp(28px,2.6vw,38px); height:clamp(28px,2.6vw,38px); align-items:center; justify-content:center; overflow:hidden; border-radius:8px; border:1px solid #dce5df; background:#f5faf7; padding:2px; }}
      .intended-icon img {{ display:block; width:100%; height:100%; object-fit:contain; border-radius:5px; }}
      .intended-icon img {{ transition:transform .22s ease; }}
      .intended-audience-card:hover .intended-icon img {{ transform:scale(1.08) rotate(-3deg); }}
      .intended-card-title h3 {{ margin:0 !important; color:#172623 !important; font-size:clamp(11px,.88vw,14px) !important; line-height:1.25 !important; font-weight:750 !important; }}
      .intended-audience-card p {{ margin:0 !important; color:#26332f !important; font-size:clamp(9px,.72vw,11px) !important; line-height:1.34 !important; text-align:justify !important; }}
      @media(max-width:760px) {{
        .intended-hero {{ height:130px; }} .intended-hero-brand {{ margin-left:4%; }} .intended-mark {{ width:54px; height:65px; margin-right:5px; }} .intended-wordmark {{ font-size:42px; margin-right:8px; }} .intended-brand-copy {{ padding-left:8px; }} .intended-brand-copy h1 {{ font-size:12px !important; }} .intended-brand-copy p {{ font-size:7px !important; white-space:normal; }} .intended-tagline {{ left:30%; font-size:10px; }}
        .intended-content {{ padding:12px; }} .intended-cards {{ grid-template-columns:1fr; gap:9px; }} .intended-audience-card {{ min-height:0; padding:10px; }} .intended-heading {{ font-size:15px !important; }} .intended-info {{ font-size:10px; }}
      }}
      @media(prefers-reduced-motion:reduce) {{
        .intended-watermark,.intended-hero-brand,.intended-content,.intended-audience-card {{ animation:none !important; transition:none !important; }}
      }}
    </style>
    <main class="intended-page">
      <section class="intended-hero"><div class="intended-hero-bg" aria-hidden="true"></div><div class="intended-hero-brand">{mark_html}<div class="intended-wordmark">CRISP</div><div class="intended-brand-copy"><h1>Contaminated Site<br>Risk Screening Platform</h1><p>A Source – Pathway – Receptor based Risk Assessment Tool</p></div></div><p class="intended-tagline">Assess&nbsp; • &nbsp;Prioritize&nbsp; • &nbsp;Mitigate</p></section>
      <section class="intended-content">
        <div class="intended-heading-row"><h2 class="intended-heading"><span class="intended-info-icon">i</span> Intended Users &amp; Applications</h2><span class="intended-info"><b>i</b> Info</span></div>
        <p class="intended-intro">CRISP is intended for environmental scientists, researchers, consultants, regulatory bodies and professionals involved in the investigation, assessment, evaluation, management and remediation of contaminated sites. The engine provides computational support for <strong>human health risk assessment</strong> and <strong>comparative prioritisation of contaminated sites.</strong></p>
        <hr class="intended-divider" />
        <h3 class="intended-label">The principal intended users include:</h3>
        <div class="intended-cards">{"".join(cards)}</div>
      </section>
    </main>
    """)
