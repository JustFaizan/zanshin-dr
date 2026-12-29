"""
app/ui/login.py

Streamlit login page and password-reset interface.
"""

from __future__ import annotations

import streamlit as st
from app.core.auth import (
    MIN_PASSWORD_LENGTH,
    authenticate_user,
    create_access_token,
    generate_otp,
    reset_password_with_otp,
    user_exists,
)
from app.config import APP


def render_login_page() -> None:
    st.markdown(
        """
        <style>
        .login-container {
            max-width: 420px;
            margin: 6vh auto;
            padding: 2.5rem;
            background-color: var(--secondary-background-color);
            border: 1px solid rgba(31, 138, 112, 0.3);
            border-radius: 12px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
        }
        .login-header {
            text-align: center;
            margin-bottom: 2rem;
        }
        .login-header h1 {
            font-size: 1.8rem;
            color: var(--text-color);
            margin-bottom: 0.3rem;
        }
        .login-header p {
            color: #666;
            font-size: 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown(
            f"""
            <div class="login-header">
                <h1>🛡️ {APP.project_name}</h1>
                <p>{APP.project_full_name}</p>
                <p style="font-size: 0.8rem; color: #1f8a70; font-weight: bold;">Secure command access</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        tab_login, tab_reset = st.tabs(["🔑 Commander Login", "🔄 Reset Password"])

        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter username")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button("Authenticate & Enter Hub", use_container_width=True)

                if submitted:
                    if authenticate_user(username, password):
                        token = create_access_token(username)
                        st.session_state.jwt_token = token
                        st.session_state.username = username
                        st.success("Authentication successful! Loading tactical command...")
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

        with tab_reset:
            st.markdown("### Forgot Password")
            st.caption("A one-time reset code is printed to the server terminal.")

            reset_user = st.text_input("Username for reset", key="reset_username")
            
            if "otp_requested" not in st.session_state:
                st.session_state.otp_requested = False

            if st.button("Generate Terminal OTP", use_container_width=True):
                if user_exists(reset_user):
                    generate_otp(reset_user)
                st.session_state.otp_requested = True
                st.info("If the user exists, a reset code was printed to the server terminal.")

            if st.session_state.get("otp_requested", False):
                with st.form("otp_form"):
                    entered_otp = st.text_input("Enter 6-digit Terminal OTP", max_chars=6)
                    new_password = st.text_input("New Password", type="password")
                    confirm_password = st.text_input("Confirm New Password", type="password")
                    reset_submitted = st.form_submit_button("Update Password", use_container_width=True)

                    if reset_submitted:
                        if new_password != confirm_password:
                            st.error("New passwords do not match.")
                        elif len(new_password) < MIN_PASSWORD_LENGTH:
                            st.error(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
                        else:
                            success, msg = reset_password_with_otp(reset_user, entered_otp, new_password)
                            if success:
                                st.success(msg)
                                st.session_state.otp_requested = False
                            else:
                                st.error(msg)
