import streamlit as st
from components.helpers import render_html
from config import OVERVIEW_IMG_B64, NEERI_IMG_B64

def render():
    overview_img_html = f'''
    <div style="background:#FFFFFF; overflow:hidden; width:100%; display:flex; flex-direction:column; align-items:flex-start;">
        <div style="font-size:0.80rem; font-weight:800; color:#1F2937; letter-spacing:0.04em; text-align:center; text-transform:uppercase; margin-bottom:10px; line-height:1.4; width:100%;">
            ASSESSMENT OF HUMAN EXPOSURE TO ENVIRONMENTAL CHEMICALS
        </div>
        <div style="width:100%; display:flex; align-items:center; justify-content:center; overflow:hidden;">
            <img src="{OVERVIEW_IMG_B64}" style="width:100%; height:auto; max-height:420px; object-fit:contain; border-radius:10px; display:block;" alt="Assessment of Human Exposure to Environmental Chemicals" />
        </div>
    </div>
    ''' if OVERVIEW_IMG_B64 else ''

    render_html(f"""
    <div class="apple-card" style="margin-top:8px;">
        <h1 style="color:#064E3B; font-size:1.2rem; font-weight:800; margin:0 0 16px 0; letter-spacing:-0.02em;">
            CRISP Overview
        </h1>
        <div class="card-divider" style="margin-bottom:16px;"></div>

        <!-- Single container: 3fr / 1.1fr Text + Image -->
        <div style="display:grid; grid-template-columns: 3fr 1.1fr; gap:24px; align-items:stretch;">
            <!-- Left Column: Main Content -->
            <div style="font-size:0.88rem; line-height:1.55; color:#1D1D1F; text-align:justify; display:flex; flex-direction:column; justify-content:space-between;">
                <p style="margin-bottom:10px !important; font-family:'Verdana', Geneva, sans-serif;">
                    Contamination of environmental matrices (soil, groundwater, surface water and air) caused due to industrial activities, unscientific waste management and disposal, chemical spills and historical poor land-use practices represents a significant environmental concern. Contaminated sites may contain a range of potentially hazardous substances that can pose risks to human health depending on their concentrations, exposure pathways and receptor characteristics.
                </p>
                <p style="margin-bottom:10px !important; font-family:'Verdana', Geneva, sans-serif;">
                    In India, the management of contaminated sites has gained increasing regulatory significance following the notification of the <span style="font-weight:600;">Environment Protection (Management of Contaminated Sites) Rules, 2025</span> by the Ministry of Environment, Forest and Climate Change <span style="font-weight:600;">(MoEFCC)</span>. The national inventory reported by the Government of India comprises <span style="font-weight:600;">196 identified sites</span> across 18 States/Union Territory Administrations, including 103 contaminated sites and 93 probable contaminated sites.
                </p>
                <p style="margin-bottom:10px !important; font-family:'Verdana', Geneva, sans-serif;">
                    <span style="font-weight:600;">However, the existing inventory may not fully represent the actual extent and spatial distribution of environmental contamination across the country. Several contamination hotspots associated with historical industrial activities, legacy hazardous waste disposal, abandoned industrial premises, improper effluent management, chemical spills and other anthropogenic activities may remain unidentified, uninvestigated or undocumented.</span> Furthermore, contamination may occur as isolated hotspots or spatially heterogeneous contaminant plumes across soil, groundwater and surface water environments, making their identification and risk characterisation challenging. This underscores the need for scientifically robust approaches to evaluate contaminant-specific exposure risks, characterise potential human health impacts and establish a rational, risk-based hierarchy for prioritising contaminated sites for further investigation and remediation.
                </p>
                <p style="margin-bottom:10px !important; font-family:'Verdana', Geneva, sans-serif;">
                    Assessment and management of contaminated sites require a systematic understanding of contaminant distribution, potential human exposure and associated health risks. Human health risk assessment provides a scientific basis for evaluating the potential adverse health effects arising from exposure to environmental contaminants. Parameters such as <b>Hazard Quotient (HQ)</b>, <b>Hazard Index (HI)</b> and <b>Carcinogenic Risk (CR)</b> are commonly employed to characterise non-carcinogenic and carcinogenic health risks.
                </p>
                <p style="margin-bottom:10px !important; font-family:'Verdana', Geneva, sans-serif;">
                    In situations involving multiple contaminated sites, the assessment of individual sites alone may not be sufficient to establish an appropriate order of intervention. A systematic approach is required to compare site-specific risk profiles and identify sites that warrant greater attention for remediation.
                </p>
                <p style="margin-bottom:0 !important; font-family:'Verdana', Geneva, sans-serif;">
                    <b>CRISP (Contaminated Site Risk Intelligence and Site Prioritization) Engine</b> has been conceptualised as an integrated scientific decision-support tool to address these requirements through quantitative human health risk assessment and risk-based prioritisation of contaminated sites.
                </p>
            </div>

            <!-- Right Column: Image only -->
            <div style="display:flex; flex-direction:column; align-items:stretch; width:100%;">
                {overview_img_html}
            </div>
        </div>

        <div style="box-sizing:border-box; width:100%; background-color:#064E3B; background-image:linear-gradient(rgba(6,78,59,0.88), rgba(6,78,59,0.88)), url('{NEERI_IMG_B64}'); background-position:center; background-size:cover; border:1px solid rgba(6,78,59,0.2); border-left:4px solid #10B981; border-radius:10px; padding:8px 14px; margin:14px auto 0; color:#FFFFFF; text-align:center;">
            <div style="font-weight:750; color:#FFFFFF; font-size:0.76rem; margin-bottom:2px;">📌 Scope of CRISP V1.0</div>
            <div style="margin:0; color:#FFFFFF; font-size:0.68rem; font-weight:500; line-height:1.35; text-align:center !important; font-family:'Verdana', Geneva, sans-serif;">
                The Version 1.0 is designed as a post-investigation risk assessment and site-prioritisation tool. It utilises site investigation data and contaminant concentrations supplied by the user to estimate potential human health risks and compare multiple contaminated sites. It is not intended to function as a site detection, contaminant delineation or environmental sampling-design tool.
            </div>
        </div>

    </div>
    """)
