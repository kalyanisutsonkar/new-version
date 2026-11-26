import os
import streamlit as st
from components.helpers import render_html, get_base64_image
from config import BASE_DIR


def _build_gallery_html(image_filenames, alt_prefix="Gallery Image"):
    """Helper to generate a 3-column base64 image gallery grid."""
    cards_html = ""
    for idx, filename in enumerate(image_filenames, start=1):
        img_path = os.path.join(BASE_DIR, filename)
        b64_img = get_base64_image(img_path)
        cards_html += f"""
            <div style="background:#F9FAFB; border:1px solid rgba(0,0,0,0.08); border-radius:12px; overflow:hidden; box-shadow:0 2px 8px rgba(0,0,0,0.04); display:flex; flex-direction:column;">
                <div style="height:190px; width:100%; overflow:hidden; display:flex; align-items:center; justify-content:center; background:#F3F4F6;">
                    <img src="{b64_img}" style="width:100%; height:100%; object-fit:cover; display:block; transition:transform 0.3s ease;" alt="{alt_prefix} {idx}" />
                </div>
            </div>
        """

    return f"""
    <div style="margin-top:14px; margin-bottom:14px; padding-top:12px; border-top:1px dashed rgba(0,0,0,0.12);">
        <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:14px; align-items:stretch;">
            {cards_html}
        </div>
    </div>
    """


def render():
    neeri_gallery_html = _build_gallery_html(
        ["neeri_img.png", "Developer_page_img2.png", "Developer_page_img1.png"],
        alt_prefix="CSIR-NEERI Image",
    )

    nit_gallery_html = _build_gallery_html(
        ["NIt_img.png", "NIt_img2.png", "NIt_img3.png"],
        alt_prefix="NIT Calicut Image",
    )

    render_html(f"""
    <style>
      @keyframes developersFadeUp {{ from {{ opacity:0; transform:translateY(14px); }} to {{ opacity:1; transform:translateY(0); }} }}
      .developers-page .developers-title {{ animation:developersFadeUp .55s .35s ease both; }}
      .developers-page .developers-intro {{ animation:developersFadeUp .55s .45s ease both; }}
      .developers-page .developers-team-card {{ animation:developersFadeUp .55s ease both; }}
      .developers-page .developers-team-card:nth-child(1) {{ animation-delay:.12s; }}
      .developers-page .developers-team-card:nth-child(2) {{ animation-delay:.22s; }}
      .developers-page .developers-team-card:nth-child(3) {{ animation-delay:.32s; }}
      .developers-page .developers-team-card:nth-child(4) {{ animation-delay:.42s; }}
      .developers-page .developers-team-card:nth-child(5) {{ animation-delay:.52s; }}
      .developers-page .developers-summary {{ animation:developersFadeUp .55s .58s ease both; }}
      .developers-page .developers-section-title {{ animation:developersFadeUp .55s .71s ease both; }}
      .developers-page .developers-institution {{ animation:developersFadeUp .7s ease both; }}
      .developers-page .developers-institution-neeri {{ animation-delay:.12s; }}
      .developers-page .developers-institution-nit {{ animation-delay:.24s; }}
      .developers-page .developers-gallery {{ animation:developersFadeUp .55s .2s ease both; }}
      .developers-page .developers-institution-copy {{ animation:developersFadeUp .55s ease both; }}
      .developers-page .developers-institution-copy:nth-of-type(1) {{ animation-delay:.3s; }}
      .developers-page .developers-institution-copy:nth-of-type(2) {{ animation-delay:.4s; }}
      .developers-page .developers-institution-copy:nth-of-type(3) {{ animation-delay:.5s; }}
      .developers-page .developers-institution-copy:nth-of-type(4) {{ animation-delay:.6s; }}
      .developers-page .developers-institution-copy:nth-of-type(5) {{ animation-delay:.7s; }}
      @media(prefers-reduced-motion:reduce) {{ .developers-page *, .developers-page *::before, .developers-page *::after {{ animation:none !important; transition:none !important; }} }}
    </style>
    <div class="apple-card developers-page" style="margin-top:8px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <h1 class="card-title developers-title" style="margin:0;">
                CRISP: Contaminated Site Risk Intelligence and Site Prioritization Engine
            </h1>
            <span class="pill-safe" style="font-size:0.80rem; font-weight:700;">Version 1.0</span>
        </div>
        <div class="card-subtitle developers-intro" style="margin-bottom:14px; text-align:justify;">
          <p> An integrated scientific decision-support system developed by CSIR–National Environmental Engineering Research Institute (CSIR-NEERI), Nagpur, in collaborative partnership with National Institute of Technology Calicut (NIT Calicut).</p>
        </div>
        <div class="card-divider" style="margin:12px 0 16px 0;"></div>

        <!-- Team Grid (5 Key Scientific & Engineering Roles) -->
        <div class="developers-team" style="display:grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap:14px; margin-bottom:20px;">
            <!-- 1. Conceptualization & Scientific Development -->
            <div class="developers-team-card" style="background:#FBFBFD; border:1px solid rgba(6,78,59,0.12); border-top:3px solid #064E3B; border-radius:12px; padding:16px 18px; text-align:center; display:flex; flex-direction:column; align-items:center; justify-content:center;">
                <div style="font-size:0.75rem; font-weight:750; color:#064E3B; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;">Conceptualization &  </div>
                <div style="font-size:0.75rem; font-weight:750; color:#064E3B; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;"> Scientific Development</div>

                <div style="font-weight:800; font-size:1.02rem; color:#1D1D1F; margin-bottom:2px;">Jowin Joseph</div>
                <div style="font-size:0.86rem; color:#4B5563;">Scientist-E, CSIR-NEERI, Nagpur</div>
            </div>

            <!-- 2. Co-Conceptualization & Scientific Collaboration -->
            <div class="developers-team-card" style="background:#FBFBFD; border:1px solid rgba(6,78,59,0.12); border-top:3px solid #064E3B; border-radius:12px; padding:16px 18px; text-align:center; display:flex; flex-direction:column; align-items:center; justify-content:center;">
                <div style="font-size:0.75rem; font-weight:750; color:#064E3B; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;">Co-Conceptualization & Scientific Collaboration</div>
                <div style="font-weight:800; font-size:1.02rem; color:#1D1D1F; margin-bottom:2px;">Prof. George K. Varghese</div>
                <div style="font-size:0.86rem; color:#4B5563;">Professor, NIT Calicut</div>
            </div>

            <!-- 3. Scientific Stewardship -->
            <div class="developers-team-card" style="background:#FBFBFD; border:1px solid rgba(6,78,59,0.12); border-top:3px solid #064E3B; border-radius:12px; padding:16px 18px; text-align:center; display:flex; flex-direction:column; align-items:center; justify-content:center;">
                <div style="font-size:0.75rem; font-weight:750; color:#064E3B; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;">Scientific Stewardship</div>
                <div style="font-weight:800; font-size:1.02rem; color:#1D1D1F; margin-bottom:2px;">Dr. M. P. Patil</div>
                <div style="font-size:0.86rem; color:#4B5563;">Scientist-G,</div>
                <div style="font-size:0.86rem; color:#4B5563;"> CSIR-NEERI, Nagpur</div>


            </div>

            <!-- 4. Web Interface Development -->
            <div class="developers-team-card" style="background:#FBFBFD; border:1px solid rgba(6,78,59,0.12); border-top:3px solid #064E3B; border-radius:12px; padding:16px 18px; text-align:center; display:flex; flex-direction:column; align-items:center; justify-content:center;">
                <div style="font-size:0.75rem; font-weight:750; color:#064E3B; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;">Web Interface Development</div>
                <div style="font-weight:800; font-size:1.02rem; color:#1D1D1F; margin-bottom:2px;">Kalyani Sutsonkar</div>
                <div style="font-size:0.86rem; color:#4B5563;">Project Assistant-II,</div>
                <div style="font-size:0.86rem; color:#4B5563;"> CSIR-NEERI, Nagpur</div>
            </div>

            <!-- 5. Data Collection & Curation -->
            <div class="developers-team-card" style="background:#FBFBFD; border:1px solid rgba(6,78,59,0.12); border-top:3px solid #064E3B; border-radius:12px; padding:16px 18px; text-align:center; display:flex; flex-direction:column; align-items:center; justify-content:center;">
                <div style="font-size:0.75rem; font-weight:750; color:#064E3B; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;">Data Collection & Curation</div>
                <div style="font-weight:800; font-size:0.98rem; color:#1D1D1F; margin-bottom:1px;">Pooja Ganvir</div>
                <div style="font-size:0.84rem; color:#4B5563; margin-bottom:6px;">Project Associate-I, </div>
                <div style="font-size:0.84rem; color:#4B5563; margin-bottom:6px;"> CSIR-NEERI, Nagpur</div>
                <div style="font-weight:800; font-size:0.98rem; color:#1D1D1F; margin-bottom:1px;">Ugranam Murali Krishna</div>
                <div style="font-size:0.84rem; color:#4B5563;">Project Associate-I,</div>
                <div style="font-size:0.84rem; color:#4B5563;"> CSIR-NEERI, Nagpur</div>
            </div>
        </div>

        <p class="developers-summary" style="text-align:justify; margin-bottom:16px;">
            The initiative brings together scientific expertise in environmental engineering, contaminated-site assessment and computational risk assessment to develop an integrated decision-support platform for human health risk assessment and risk-based prioritisation of contaminated sites.
            The platform is envisaged as an evolving scientific software resource, with further enhancements and additional functionalities planned through subsequent versions.
        </p>

        <div class="card-divider" style="margin-bottom:16px;"></div>

        <!-- Section Heading: About Collaborating Institutions -->
        <h2 class="apple-section-title developers-section-title" style="margin-top:0; margin-bottom:14px;">
            About the Collaborating Institutions
        </h2>

        <!-- Institution 1: CSIR-NEERI -->
        <div class="developers-institution developers-institution-neeri" style="background:#FFFFFF; border:1px solid rgba(6,78,59,0.12); border-left:4px solid #064E3B; border-radius:12px; padding:18px 20px; margin-bottom:18px; box-shadow:0 2px 8px rgba(0,0,0,0.03);">
            <div style="font-weight:800; font-size:1.02rem; color:#064E3B; margin-bottom:10px; display:flex; align-items:center; gap:8px;">
                <span>🏛️</span> About CSIR-NEERI
            </div>

            <!-- 3 Images right below heading -->
            <div class="developers-gallery">{neeri_gallery_html}</div>
            
            <p class="developers-institution-copy" style="text-align:justify; margin-bottom:10px;">
                The <b>CSIR – National Environmental Engineering Research Institute (CSIR-NEERI)</b>, Nagpur, is a constituent laboratory of the Council of Scientific and Industrial Research (CSIR), functioning under the Ministry of Science and Technology, Government of India. The Institute was established in 1958 as the Central Public Health Engineering Research Institute (CPHERI), with its initial research activities focusing primarily on water supply, sewage disposal, communicable diseases, environmental hygiene and industrial pollution. Recognising the expanding scope of environmental challenges and the need for multidisciplinary research, the Institute was rechristened as the National Environmental Engineering Research Institute (NEERI) in 1974. Since its establishment, CSIR-NEERI has evolved into a multidisciplinary research institution with more than six decades of experience in environmental science and engineering. Its multidisciplinary research capabilities, specialised laboratory infrastructure and extensive field-based experience have established it as a major national centre of expertise in environmental assessment, pollution control and environmental management.
            </p>
            <p class="developers-institution-copy" style="text-align:justify; margin-bottom:10px;">
                Over the years, CSIR-NEERI has undertaken extensive research and consultancy activities addressing diverse environmental challenges, including air and water pollution, wastewater treatment, industrial pollution control, solid and hazardous waste management, environmental impact assessment, environmental monitoring, ecological restoration and environmental risk assessment. The Institute has provided scientific and technical support to Central and State Government agencies, regulatory authorities, industries and other stakeholders through research investigations, technology development, environmental assessments and specialised consultancy assignments.
            </p>
            <p class="developers-institution-copy" style="text-align:justify; margin-bottom:10px;">
                In the domain of solid and hazardous waste management, CSIR-NEERI has contributed to the development of environmentally sound approaches for waste characterisation, waste minimisation, treatment, recycling, utilisation and safe disposal. Its research and consultancy activities have also addressed issues associated with hazardous waste disposal, contaminated land, industrial pollution and the assessment of environmental impacts arising from improper waste management practices. These activities involve multidisciplinary approaches encompassing field investigations, environmental sampling and monitoring, laboratory-based contaminant characterisation, hydrogeological and environmental assessments, and evaluation of potential risks to human health and ecosystems.
            </p>
            <p class="developers-institution-copy" style="text-align:justify; margin-bottom:10px;">
                CSIR-NEERI has extensive experience in the assessment, characterisation and remediation of contaminated sites, particularly those associated with industrial activities, hazardous waste disposal and legacy environmental contamination. Its work encompasses preliminary and detailed site investigations, soil and groundwater quality assessment, contaminant characterisation, environmental monitoring, evaluation of contaminant migration and development of appropriate remediation strategies. A notable example is its technical contribution to the large-scale remediation of mercury-contaminated soil at the former thermometer manufacturing facility in Kodaikanal, Tamil Nadu, involving the evaluation, development and implementation of soil washing and thermal retorting technologies. This project represents an important milestone in the application of scientific remediation technologies for legacy industrial contamination in India. Through such investigations and technology-oriented interventions, CSIR-NEERI has contributed to advancing the scientific and technical framework for contaminated-site assessment and remediation in the country.
            </p>
            <p class="developers-institution-copy" style="text-align:justify; margin-bottom:10px;">
                CSIR-NEERI has also undertaken numerous contaminated-site assessment and remediation-related projects across different regions of the country, addressing contamination arising from industrial operations, hazardous waste disposal, chemical spills and legacy waste management practices. These assignments have involved site investigation, environmental sampling and monitoring, contaminant characterisation, delineation of contamination, human health and environmental risk assessment, and the formulation of appropriate remediation and management strategies. With its established research infrastructure, specialised analytical facilities and multidisciplinary scientific expertise, CSIR-NEERI continues to contribute to the development of scientific methodologies, technological interventions and decision-support approaches for addressing complex environmental problems in India.
            </p>
            <p class="developers-institution-copy" style="text-align:justify; margin:0;">
                The development of the <b>CRISP (Contaminated Site Risk Intelligence and Site Prioritization) Engine</b> is aligned with this broader institutional mandate of advancing scientific approaches for the assessment and management of environmental contamination.
            </p>
        </div>

        <!-- Institution 2: NIT Calicut -->
        <div class="developers-institution developers-institution-nit" style="background:#FFFFFF; border:1px solid rgba(30,58,138,0.12); border-left:4px solid #1E3A8A; border-radius:12px; padding:18px 20px; box-shadow:0 2px 8px rgba(0,0,0,0.03);">
            <div style="font-weight:800; font-size:1.02rem; color:#1E3A8A; margin-bottom:10px; display:flex; align-items:center; gap:8px;">
                <span>🎓</span> About NIT Calicut
            </div>

            <!-- 3 Images right below heading -->
            <div class="developers-gallery">{nit_gallery_html}</div>
            
            <p class="developers-institution-copy" style="text-align:justify; margin-bottom:10px;">
                The <b>National Institute of Technology Calicut (NIT Calicut)</b>, located in Kozhikode, Kerala, is an Institute of National Importance established under the National Institutes of Technology Act, 2007. The Institute was originally established in 1961 as the Calicut Regional Engineering College (CREC) and was subsequently transformed into a National Institute of Technology in 2002. Funded by the Government of India, NIT Calicut is a prominent technical education and research institution offering undergraduate, postgraduate and doctoral programmes across various disciplines of engineering, science, technology and management. The Institute promotes advanced research, interdisciplinary collaboration and technology development through its academic departments, research centres and collaborations with industries and research organisations.
            </p>
            <p class="developers-institution-copy" style="text-align:justify; margin-bottom:10px;">
                The Department of Civil Engineering is one of the oldest academic departments of NIT Calicut, having been established alongside the inception of the Calicut Regional Engineering College in 1961. The Department has evolved into a multidisciplinary academic and research centre offering undergraduate, postgraduate and doctoral programmes in several specialised areas of civil engineering. Its academic and research domains include Structural Engineering, Geotechnical Engineering, Water Resources Engineering, Transportation Engineering, Offshore and Coastal Engineering, and Environmental Engineering. The Department undertakes research, consultancy, testing and technology-oriented activities addressing contemporary engineering challenges.
            </p>
            <p class="developers-institution-copy" style="text-align:justify; margin-bottom:10px;">
                The Environmental Engineering specialisation within the Department of Civil Engineering encompasses multidisciplinary areas of research and education, including water and wastewater treatment, environmental pollution control, solid and hazardous waste management, environmental monitoring, environmental impact assessment, and sustainable environmental management. The research activities integrate fundamental environmental sciences with engineering principles, analytical investigations and technological approaches to address complex environmental problems. The Department also promotes doctoral research, sponsored research projects, consultancy and interdisciplinary collaborations to advance scientific knowledge and develop practical solutions to environmental challenges.
            </p>
            <p class="developers-institution-copy" style="text-align:justify; margin:0;">
                The academic and research expertise of the Environmental Engineering specialisation provides a relevant foundation for research involving environmental contamination, contaminant transport, environmental risk assessment and remediation technologies. These research domains are particularly relevant to the development of scientific and computational decision-support tools for contaminated-site assessment and risk-based remediation prioritisation.
            </p>
        </div>
    </div>
    """)
