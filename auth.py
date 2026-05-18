"""
auth.py — Simple role-based authentication for Streamlit
"""

import streamlit as st

# ─── Users ────────────────────────────────────────────────────────────────────
# Edit usernames/passwords here
USERS = {
    "admin":  {"password": "admin123", "role": "admin"},
    "viewer": {"password": "view123",  "role": "viewer"},
}


def check_password() -> bool:
    """Show login form; return True if authenticated."""
    if st.session_state.get("authenticated"):
        return True

    # ── Login page styles ─────────────────────────────────────────────────────
    st.markdown("""
    <style>
    html, body, [data-testid="stAppViewContainer"] { background: #050e1c !important; }
    [data-testid="stHeader"] { display: none !important; }
    .block-container { padding: 0 !important; }
    </style>
    """, unsafe_allow_html=True)

    # ── Centered login box ────────────────────────────────────────────────────
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.markdown("""
        <div style="margin-top:80px; background:#071526; border:1px solid #0d2540;
                    border-radius:12px; padding:32px 28px; text-align:center;">
            <div style="font-size:44px; margin-bottom:8px;">🛢️</div>
            <div style="font-family:'Rajdhani',sans-serif; font-size:20px; font-weight:700;
                        color:#c8e4ff; margin-bottom:4px;">Drilling Dashboard</div>
            <div style="font-size:11px; color:#2a5a7a; margin-bottom:22px;">
                Enter credentials to access the system</div>
        </div>
        """, unsafe_allow_html=True)

        username = st.text_input("Username", placeholder="username")
        password = st.text_input("Password", type="password", placeholder="••••••••")

        if st.button("🔐  Sign In", use_container_width=True):
            user = USERS.get(username.strip())
            if user and user["password"] == password.strip():
                st.session_state["authenticated"] = True
                st.session_state["username"]      = username.strip()
                st.session_state["role"]          = user["role"]
                st.rerun()
            else:
                st.error("❌ Invalid username or password")

    return False


def get_role() -> str:
    return st.session_state.get("role", "viewer")

def is_admin() -> bool:
    return get_role() == "admin"

def logout():
    st.session_state.clear()