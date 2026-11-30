import streamlit as st
from components.helpers import render_html

def render():
    render_html("""
    <style>
      @keyframes frameworkEnter { from { opacity:0; transform:translateY(12px); filter:blur(2px); } to { opacity:1; transform:translateY(0); filter:blur(0); } }
      @keyframes frameworkCardEnter { from { opacity:0; filter:blur(2px); } to { opacity:1; filter:blur(0); } }
      .framework-page .framework-title { animation:frameworkEnter .65s cubic-bezier(.2,.7,.25,1) both; }
      .framework-page .framework-section { animation:frameworkEnter .7s cubic-bezier(.2,.7,.25,1) both; }
      .framework-page .framework-foundation { animation-delay:.08s; }
      .framework-page .framework-assessment { animation-delay:.18s; }
      .framework-page [style*="background:#FBFBFD"] { animation:frameworkCardEnter .65s cubic-bezier(.2,.7,.25,1) both; transition:transform .22s ease,box-shadow .22s ease,border-color .22s ease; }
      .framework-page [style*="background:#FBFBFD"]:hover { transform:translateY(-3px); box-shadow:0 8px 20px rgba(6,78,59,.09) !important; border-color:rgba(6,78,59,.2) !important; }
      .framework-page [style*="background:#FBFBFD"]:nth-child(1) { animation-delay:.2s; }
      .framework-page [style*="background:#FBFBFD"]:nth-child(2) { animation-delay:.3s; }
      .framework-page [style*="background:#FBFBFD"]:nth-child(3) { animation-delay:.4s; }
      @supports (animation-timeline:view()) {
        .framework-page [style*="background:#FBFBFD"] { animation-timeline:view(); animation-range:entry 0% entry 80%; }
      }
      @media(prefers-reduced-motion:reduce) { .framework-page *, .framework-page *::before, .framework-page *::after { animation:none !important; transition:none !important; } }
    </style>
    <div class="apple-card framework-page" style="padding:16px 20px; margin-bottom:10px;">
        <div class="card-title framework-title" style="margin-bottom:8px;">Scientific Framework & Methodology</div>
        <div class="card-divider" style="margin:8px 0 10px 0;"></div>

        <!-- 1. Scientific Foundation -->
        <div class="framework-section framework-foundation" style="margin-bottom:12px;">
            <div style="font-size:0.95rem; font-weight:750; color:#064E3B; margin-bottom:6px;">
                Scientific Foundation
            </div>
            <p style="font-size:0.70rem; line-height:1.2rem; color:#374151; margin-bottom:6px; text-align:justify;">
                <span style="font-weight:600;">CRISP (Contaminated Site Risk Intelligence and Site Prioritization Engine)</span> is designed and developed on the principles of quantitative human health risk assessment for contaminated sites. The scientific framework integrates contaminant concentrations in environmental media, human exposure characteristics and contaminant-specific toxicological properties to evaluate potential health risks arising from exposure to environmental contaminants.
            </p>
            <p style="font-size:0.70rem; line-height:1.2rem; color:#374151; margin-bottom:6px; text-align:justify;">
                The framework follows established human health risk assessment principles, comprising exposure assessment, toxicity assessment and risk characterisation. These components are integrated through mathematical models to estimate potential non-carcinogenic and carcinogenic risks associated with exposure to contaminants at contaminated sites.
            </p>
            <p style="font-size:0.70rem; line-height:1.2rem; color:#374151; margin:0; text-align:justify;">
                In addition to individual site risk assessment, CRISP incorporates a separate computational framework for comparative evaluation and prioritisation of multiple contaminated sites.
            </p>
        </div>

        <div class="card-divider" style="margin:8px 0 10px 0;"></div>

        <!-- 2. Human Health Risk Assessment Framework -->
        <div class="framework-section framework-assessment" style="margin-bottom:10px;">
            <div style="font-size:0.95rem; font-weight:750; color:#064E3B; margin-bottom:6px;">
                Human Health Risk Assessment Framework
            </div>
            <p style="font-size:0.70rem; line-height:1.2rem; color:#374151; margin-bottom:8px; text-align:justify;">
                The human health risk assessment framework adopted in CRISP follows three principal components: exposure assessment, toxicity assessment and risk characterisation.
            </p>

            <div style="display:grid; grid-template-columns:1fr; gap:10px;">
                <!-- 2.1 Exposure Assessment -->
                <div style="background:#FBFBFD; border:1px solid rgba(0,0,0,0.06); border-radius:10px; padding:12px 14px;">
                    <div style="font-weight:700; color:#1D1D1F; font-size:0.85rem; margin-bottom:4px;">
                        Exposure Assessment
                    </div>
                    <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:6px; text-align:justify;">
                        Exposure assessment involves estimating the potential exposure of human receptors to contaminants present in environmental media. It considers contaminant concentrations, exposure pathways, receptor characteristics and exposure-related parameters to quantify potential contaminant intake.
                    </p>
                    <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin:0; text-align:justify;">
                        Chronic Daily Intake (CDI) is estimated using the applicable exposure assessment equations and user-defined input parameters. The calculations account for relevant exposure factors, including exposure frequency, exposure duration, exposure time and receptor-specific characteristics, as applicable to the selected exposure scenario.
                    </p>
                </div>

                <!-- 2.2 Toxicity Assessment -->
                <div style="background:#FBFBFD; border:1px solid rgba(0,0,0,0.06); border-radius:10px; padding:12px 14px;">
                    <div style="font-weight:700; color:#1D1D1F; font-size:0.85rem; margin-bottom:4px;">
                        Toxicity Assessment
                    </div>
                    <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:6px; text-align:justify;">
                        Toxicity assessment involves identifying the toxicological characteristics of individual contaminants and selecting appropriate toxicity reference values for risk estimation.
                    </p>
                    <div style="margin-bottom:6px; font-size:0.70rem; color:#374151; font-weight:600;">The principal toxicological parameters incorporated in CRISP include:</div>
                    <ul style="font-size:0.70rem; color:#4B5563; line-height:1.2rem; padding-left:18px; margin:0 0 6px 0;">
                        <li><b>Reference Dose (RfD):</b> Toxicological reference value used for evaluating potential non-carcinogenic risks associated with oral exposure.</li>
                        <li><b>Reference Concentration (RfC):</b> Toxicological reference value used for evaluating potential non-carcinogenic risks associated with inhalation exposure.</li>
                        <li><b>Slope Factor (SF):</b> Toxicological parameter used for estimating potential carcinogenic risk.</li>
                    </ul>
                    <p style="font-size:0.68rem; color:#6B7280; line-height:1.15rem; margin:0; font-style:italic;">
                       The toxicological reference values are sourced from the <span style="font-weight:700;">United States Environmental Protection Agency's (US EPA) Integrated Risk Information System (IRIS)</span>, subject to the availability and applicability of contaminant-specific values.
                    </p>
                </div>

                <!-- 2.3 Risk Characterisation -->
                <div style="background:#FBFBFD; border:1px solid rgba(0,0,0,0.06); border-radius:10px; padding:12px 14px;">
                    <div style="font-weight:700; color:#1D1D1F; font-size:0.85rem; margin-bottom:4px;">
                        Risk Characterisation
                    </div>
                    <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:8px; text-align:justify;">
                        Risk characterisation integrates the estimated exposure levels with the corresponding toxicological reference values to quantify potential health risks. The principal risk indicators incorporated in CRISP are:
                    </p>

                    <!-- HQ -->
                    <div style="background:#FFFFFF; border:1px solid rgba(0,0,0,0.06); border-radius:8px; padding:10px 12px; margin-bottom:8px;">
                        <div style="font-weight:700; color:#064E3B; font-size:0.80rem; margin-bottom:4px;">Hazard Quotient (HQ)</div>
                        <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:4px; text-align:justify;">
                            HQ represents the ratio of estimated contaminant exposure to the applicable non-carcinogenic toxicity reference value. It provides an indication of the potential for non-carcinogenic adverse health effects associated with exposure to an individual contaminant through a specific exposure pathway.
                        </p>
                        <p style="font-size:0.70rem; color:#1D1D1F; margin-bottom:3px; font-weight:600;">The Hazard Quotient is calculated as:</p>
                        <div style="background:#F8FAFC; border:1px solid rgba(0,0,0,0.05); border-radius:6px; padding:5px 10px; font-family:monospace; font-size:0.82rem; color:#064E3B; font-weight:700; margin-bottom:4px;">
                            HQ = CDI / RfD
                        </div>
                        <p style="font-size:0.68rem; color:#6B7280; line-height:1.15rem; margin-bottom:4px;">
                            Where: <b>CDI</b> = Chronic Daily Intake (mg/kg-day), <b>RfD</b> = Reference Dose (mg/kg-day)
                        </p>
                        <p style="font-size:0.70rem; color:#1D1D1F; margin-bottom:3px; font-weight:600;">For inhalation exposure, where the assessment uses a reference concentration:</p>
                        <div style="background:#F8FAFC; border:1px solid rgba(0,0,0,0.05); border-radius:6px; padding:5px 10px; font-family:monospace; font-size:0.82rem; color:#064E3B; font-weight:700; margin-bottom:4px;">
                            HQ = EC / RfC
                        </div>
                        <p style="font-size:0.68rem; color:#6B7280; line-height:1.15rem; margin:0;">
                            Where: <b>EC</b> = Exposure Concentration (mg/m³), <b>RfC</b> = Reference Concentration (mg/m³)
                        </p>
                    </div>

                    <!-- HI -->
                    <div style="background:#FFFFFF; border:1px solid rgba(0,0,0,0.06); border-radius:8px; padding:10px 12px; margin-bottom:8px;">
                        <div style="font-weight:700; color:#064E3B; font-size:0.80rem; margin-bottom:4px;">Hazard Index (HI)</div>
                        <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:4px; text-align:justify;">
                            HI represents the cumulative non-carcinogenic hazard obtained by aggregating relevant Hazard Quotients. It facilitates the evaluation of potential combined non-carcinogenic hazards arising from multiple contaminants and/or exposure pathways, according to the implemented aggregation approach.
                        </p>
                        <p style="font-size:0.70rem; color:#1D1D1F; margin-bottom:3px; font-weight:600;">The Hazard Index is calculated by summing the relevant Hazard Quotients:</p>
                        <div style="background:#F8FAFC; border:1px solid rgba(0,0,0,0.05); border-radius:6px; padding:5px 10px; font-family:monospace; font-size:0.82rem; color:#064E3B; font-weight:700; margin-bottom:4px;">
                            HI = &Sigma; HQ<sub>i</sub>
                        </div>
                        <p style="font-size:0.68rem; color:#6B7280; line-height:1.15rem; margin:0;">
                            Where: <b>HQ<sub>i</sub></b> = Hazard Quotient for the i<sup>th</sup> contaminant or exposure contribution, <b>n</b> = Number of relevant hazard quotients included in the aggregation.
                        </p>
                    </div>

                    <!-- CR -->
                    <div style="background:#FFFFFF; border:1px solid rgba(0,0,0,0.06); border-radius:8px; padding:10px 12px; margin-bottom:8px;">
                        <div style="font-weight:700; color:#064E3B; font-size:0.80rem; margin-bottom:4px;">Carcinogenic Risk (CR)</div>
                        <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:4px; text-align:justify;">
                            CR estimates the potential incremental lifetime Carcinogenic Risk associated with exposure to carcinogenic contaminants. It is derived by integrating the estimated exposure with the corresponding carcinogenic toxicity parameter.
                        </p>
                        <p style="font-size:0.70rem; color:#1D1D1F; margin-bottom:3px; font-weight:600;">Carcinogenic Risk is calculated as:</p>
                        <div style="background:#F8FAFC; border:1px solid rgba(0,0,0,0.05); border-radius:6px; padding:5px 10px; font-family:monospace; font-size:0.82rem; color:#064E3B; font-weight:700; margin-bottom:4px;">
                            CR = CDI &times; SF
                        </div>
                        <p style="font-size:0.68rem; color:#6B7280; line-height:1.15rem; margin-bottom:4px;">
                            Where: <b>CDI</b> = Chronic Daily Intake (mg/kg-day), <b>SF</b> = Cancer Slope Factor (mg/kg-day)<sup>&minus;1</sup>
                        </p>
                        <p style="font-size:0.70rem; color:#1D1D1F; margin-bottom:3px; font-weight:600;">For inhalation exposure, where an inhalation unit risk (IUR) is used:</p>
                        <div style="background:#F8FAFC; border:1px solid rgba(0,0,0,0.05); border-radius:6px; padding:5px 10px; font-family:monospace; font-size:0.82rem; color:#064E3B; font-weight:700; margin-bottom:4px;">
                            CR = EC &times; IUR
                        </div>
                        <p style="font-size:0.68rem; color:#6B7280; line-height:1.15rem; margin:0;">
                            Where: <b>EC</b> = Exposure Concentration (&mu;g/m&sup3;), <b>IUR</b> = Inhalation Unit Risk (&mu;g/m&sup3;)<sup>&minus;1</sup>
                        </p>
                    </div>

                    <!-- Exposure Assessment Equations -->
                    <div style="background:#FFFFFF; border:1px solid rgba(0,0,0,0.06); border-radius:8px; padding:10px 12px;">
                        <div style="font-weight:700; color:#064E3B; font-size:0.80rem; margin-bottom:6px;">Exposure Assessment Equations</div>
                        <p style="font-size:0.70rem; color:#1D1D1F; margin-bottom:2px;"><b>Average Daily Dose (ADD):</b></p>
                        <div style="background:#F8FAFC; border:1px solid rgba(0,0,0,0.05); border-radius:6px; padding:5px 10px; font-family:monospace; font-size:0.80rem; color:#064E3B; margin-bottom:6px;">
                            ADD = (C &times; IR &times; EF &times; ED) / (BW &times; AT)
                        </div>

                        <p style="font-size:0.70rem; color:#1D1D1F; margin-bottom:2px;"><b>Lifetime Average Daily Dose (LADD):</b></p>
                        <div style="background:#F8FAFC; border:1px solid rgba(0,0,0,0.05); border-radius:6px; padding:5px 10px; font-family:monospace; font-size:0.80rem; color:#064E3B; margin-bottom:6px;">
                            LADD = (C &times; IR &times; EF &times; ED) / (BW &times; AT<sub>lifetime</sub>)
                        </div>

                        <p style="font-size:0.70rem; color:#1D1D1F; margin-bottom:2px;"><b>Chronic Daily Intake (CDI):</b></p>
                        <p style="font-size:0.68rem; color:#6B7280; margin-bottom:3px;">For non-carcinogenic exposure, CDI is commonly calculated using the same exposure-dose structure as ADD, with the appropriate averaging time:</p>
                        <div style="background:#F8FAFC; border:1px solid rgba(0,0,0,0.05); border-radius:6px; padding:5px 10px; font-family:monospace; font-size:0.80rem; color:#064E3B; margin-bottom:8px;">
                            CDI = (C &times; IR &times; EF &times; ED) / (BW &times; AT)
                        </div>

                        <table class="apple-table" style="margin-top:6px; margin-bottom:0;">
                            <thead>
                                <tr>
                                    <th style="width:100px; padding:6px 10px; font-size:0.72rem;">Parameter</th>
                                    <th style="padding:6px 10px; font-size:0.72rem;">Description</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr><td style="padding:6px 10px; font-size:0.70rem;"><b>C</b></td><td style="padding:6px 10px; font-size:0.70rem;">Contaminant concentration</td></tr>
                                <tr><td style="padding:6px 10px; font-size:0.70rem;"><b>IR</b></td><td style="padding:6px 10px; font-size:0.70rem;">Intake rate</td></tr>
                                <tr><td style="padding:6px 10px; font-size:0.70rem;"><b>EF</b></td><td style="padding:6px 10px; font-size:0.70rem;">Exposure frequency</td></tr>
                                <tr><td style="padding:6px 10px; font-size:0.70rem;"><b>ED</b></td><td style="padding:6px 10px; font-size:0.70rem;">Exposure duration</td></tr>
                                <tr><td style="padding:6px 10px; font-size:0.70rem;"><b>BW</b></td><td style="padding:6px 10px; font-size:0.70rem;">Body weight</td></tr>
                                <tr><td style="padding:6px 10px; font-size:0.70rem;"><b>AT</b></td><td style="padding:6px 10px; font-size:0.70rem;">Averaging time</td></tr>
                            </tbody>
                        </table>
                    </div>
                </div>

                <!-- 2.4 & 2.5 Deterministic & Stochastic Computational Approaches -->
                <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(300px, 1fr)); gap:10px;">
                    <div style="background:#FBFBFD; border:1px solid rgba(0,0,0,0.06); border-radius:10px; padding:12px 14px;">
                        <div style="font-weight:700; color:#1D1D1F; font-size:0.85rem; margin-bottom:6px;">
                            Deterministic Computational Approach
                        </div>
                        <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:6px; text-align:justify;">
The deterministic computational approach provides a structured and reproducible framework for estimating human health risks based on established mathematical relationships and predefined computational equations. In this approach, contaminant concentrations, exposure parameters, exposure scenarios and toxicological reference values are provided as input variables. The computational framework utilizes these inputs to estimate contaminant intake or exposure levels through the applicable exposure pathways and subsequently derives the corresponding human health risk indicators.                        </p>
                        <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:6px; text-align:justify;">
The computational framework applies predefined equations to estimate contaminant intake and derive the corresponding risk indicators. The resulting outputs are determined by the selected input values, exposure scenarios and model assumptions.                        </p>
                        <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin:0; text-align:justify;">
The deterministic approach provides a reproducible assessment framework, allowing users to examine how variations in contaminant concentrations and exposure parameters influence the calculated risk estimates.                        </p>
                    </div>

                    <div style="background:#FBFBFD; border:1px solid rgba(0,0,0,0.06); border-radius:10px; padding:12px 14px;">
                        <div style="font-weight:700; color:#1D1D1F; font-size:0.85rem; margin-bottom:6px;">
                            Stochastic Approach
                        </div>
                        <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:6px; text-align:justify;">
                            The stochastic approach extends the deterministic framework by incorporating probability distributions for selected input parameters to account for their variability and uncertainty in human health risk assessment.
                        </p>
                        <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin-bottom:6px; text-align:justify;">
Unlike the deterministic approach, which generally represents input parameters using single specified values, the stochastic framework allows selected parameters to vary within defined probability distributions. These distributions represent the assumed range and likelihood of possible values for the respective input parameters.
                        </p>
                        <p style="font-size:0.70rem; line-height:1.2rem; color:#4B5563; margin:0; text-align:justify;">
                            CRISP employs Monte Carlo simulation to repeatedly sample values from the assigned probability distributions and perform the corresponding exposure and risk calculations. Through multiple simulation iterations, the approach generates a distribution of potential risk estimates rather than a single deterministic result.
The resulting probability distributions provide additional insight into the variability and uncertainty associated with the estimated risk. Statistical descriptors, including the mean, median and selected percentiles, can be used to characterize the simulated risk distributions, subject to the statistical outputs implemented in the current version.
This approach facilitates a probabilistic interpretation of risk estimates and enables users to examine the range of possible outcomes under the specified model assumptions and input distributions. It also provides an additional dimension for understanding how variability in selected exposure and other input parameters may influence the resulting risk characterization.

                        </p>
                    </div>
                </div>

              
            </div>
        </div>
    </div>
    """)
