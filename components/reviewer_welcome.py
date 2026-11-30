import streamlit as st


@st.dialog("Welcome to CRISP V1.0 (Beta Version)", width="large")
def _reviewer_welcome_dialog():
    st.markdown(
        """
        <style>
        [data-testid="stDialog"] [data-testid="stButton"] button {
            color: #ffffff !important;
            background: linear-gradient(100deg, #064e3b 0%, #059669 100%) !important;
            border: 1px solid #047857 !important;
            border-radius: 10px !important;
            box-shadow: 0 4px 12px rgba(6, 78, 59, 0.18) !important;
            font-weight: 650 !important;
            transition: filter 160ms ease, transform 160ms ease !important;
        }
        [data-testid="stDialog"] [data-testid="stButton"] button:hover {
            color: #ffffff !important;
            filter: brightness(0.94);
            transform: translateY(-1px);
            border-color: #065f46 !important;
        }
        [data-testid="stDialog"] [data-testid="stButton"] button p {
            color: #ffffff !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("Release Date: 30<sup>th</sup> November, 2026", unsafe_allow_html=True)
    st.markdown("Thank you for being here and taking the time to evaluate CRISP.")
    st.markdown(
        "CRISP (Contaminated Site Risk Intelligence and Site Prioritization Engine) is currently released as a **Beta Version (V1.0)** for preliminary scientific and technical evaluation."
    )
    st.markdown(
        "At this stage, the software incorporates two functional modules. While additional modules and capabilities are planned for future development, we would particularly appreciate your attention to the existing modules and their underlying scientific content, methodologies, computational approaches, technical implementation and practical applicability."
    )
    st.markdown("#### We welcome your critical and constructive feedback")
    st.markdown(
        "- **Scientific validity:** Appropriateness of the underlying mathematical relationships, exposure assessment methodologies and risk characterization equations.\n"
        "- **Computational accuracy:** Correctness of the implemented equations, numerical calculations and generation of risk indicators.\n"
        "- **Input parameters and assumptions:** Suitability of the selected exposure parameters, toxicological reference values, input ranges and model assumptions.\n"
        "- **Stochastic modelling:** Appropriateness of the probability distributions assigned to selected input parameters, Monte Carlo implementation and interpretation of the resulting risk distributions.\n"
        "- **Output interpretation:** Scientific relevance, consistency and clarity of the generated risk estimates and statistical descriptors.\n"
        "- **Practical applicability:** Potential usefulness of the approaches in contaminated-site assessment, comparative risk evaluation and environmental decision-support applications.\n"
        "- Areas requiring refinement, improvement or further validation."
    )
    st.markdown(
        "This is an ongoing development initiative. Your observations will help strengthen the platform and guide its future development."
    )
    st.markdown("#### Confidentiality Notice")
    st.info(
        "CRISP V1.0 is being shared exclusively with selected reviewers for evaluation purposes. Please do not share, distribute, reproduce or provide access to this software, its contents or related materials to any other individual without prior authorization from the development team."
    )
    st.markdown(
        "Thank you once again for your time, expertise and valuable contribution to this scientific and engineering initiative.\n\n**— CRISP Development Team**"
    )
    if st.button("Continue to CRISP", type="primary", use_container_width=True):
        st.session_state.reviewer_welcome_acknowledged = True
        st.session_state.reviewer_welcome_pending = False
        from components.auth_session import set_cookie_from_secrets
        set_cookie_from_secrets(welcome_acknowledged=True)
        st.rerun()


def show_reviewer_welcome():
    _reviewer_welcome_dialog()
