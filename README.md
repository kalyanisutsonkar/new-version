# CRISP — Contaminated Site Risk Intelligence and Site Prioritization Engine
**CSIR–National Environmental Engineering Research Institute (CSIR-NEERI), Nagpur**  
*In collaboration with National Institute of Technology Calicut (NIT Calicut)*

---

## 1. Overview
**CRISP V1.0** is an integrated scientific decision-support web application for quantitative human health risk assessment (HHRA) and remediation prioritisation of contaminated sites. Built on established US EPA Risk Assessment Guidance for Superfund (RAGS) methodologies, CRISP enables environmental scientists, regulators, and consultants to compute Hazard Quotients (HQ), Hazard Indices (HI), and incremental Lifetime Carcinogenic Risk (CR).

---

## 2. Project Architecture (Modular Structure)

The project has been refactored from a monolithic script into a clean, modular architecture:

```
NEERI-CRISP/
├── app.py                      # Main entry point: page config, styles, navbar, routing
├── config.py                   # Global constants: BASE_DIR, asset paths, NAV_ITEMS
│
├── components/                 # Reusable UI & presentation modules
│   ├── __init__.py
│   ├── helpers.py              # render_html(), get_base64_image(), format_plain_friendly()
│   ├── styles.py               # Complete Apple-inspired CSS design system
│   └── navbar.py               # Top institutional banner, logo, and segmented control navbar
│
├── data/                       # Scientific reference databases
│   ├── __init__.py
│   ├── toxicity_db.py          # US EPA IRIS toxicological reference factors (RfD, RfC, SF)
│   ├── health_db.py            # 83-chemical toxicological endpoints & organ targets
│   └── remediation_db.py       # 93-chemical groundwater remediation technology database
│
├── calculations/               # Scientific computational engines
│   ├── __init__.py
│   └── risk.py                 # compute_risk(): quantitative exposure, HQ, HI, and CR algorithms
│
├── reports/                    # Document generation modules
│   ├── __init__.py
│   └── pdf_report.py           # ReportLab regulatory technical PDF report generator
│
├── views/                      # Modular view controllers for each navigation section
│   ├── __init__.py
│   ├── overview.py             # CRISP Overview & Scope Note
│   ├── users.py                # Intended Users & Applications (2x2 grid)
│   ├── framework.py            # Scientific Framework & Mathematical Methodology
│   ├── risk_module.py          # Dedicated Risk Assessment Model section
│   ├── limitations.py          # Scientific Interpretation & Limitations
│   ├── developers.py           # Developers & Institutional Acknowledgements
│   └── evolving.py             # An Evolving Initiative, Terms & Full Calculation Engine UI
│
├── pages/                      # Reserved for Streamlit (kept empty with __init__.py)
│   └── __init__.py
│
├── assets/                     # Static media assets
│   ├── Logo.png
│   ├── Introduction_bg1.png
│   └── Introduction_bg2.png
│
├── requirements.txt            # Python dependencies (streamlit, reportlab, pandas, numpy)
└── README.md                   # System documentation
```

---

## 3. How to Run the Application

### Configure reviewer login

The app uses one shared reviewer account. Keep its credentials out of source control.
For local development, create `.streamlit/secrets.toml` in the project directory:

```toml
[auth]
username = "kalyanissutsonkar@gmail.com"
password = "Crisp@2026"
```

The `.streamlit/secrets.toml` file is ignored by Git. For Streamlit Community Cloud,
add the same TOML values in the app's **Settings → Secrets** panel. Restart the app
after adding local secrets. A successful sign-in opens the beta reviewer welcome
and confidentiality notice once per browser session.

Activate your Python environment and execute:

```bash
python -m streamlit run app.py
```

The application will start and be available at:
`http://localhost:8501`

---

## 4. Key Highlights
- **Preserved Integrity**: All scientific equations, databases, and UI behaviors remain 100% faithful to the original implementation.
- **Zero Circular Imports**: Independent unidirectional dependency graph (`app.py` -> `views` -> `calculations`/`data`/`components`/`config`).
- **Clean Single-Page Routing**: Retains the custom Apple-style top navbar without generating Streamlit multipage sidebar clutter.
