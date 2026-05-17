import extra_streamlit_components as stx
import streamlit as st

from auth import (
    change_password,
    complete_password_reset,
    login,
    request_password_reset,
    signup,
)
from chat import render_chat
from sessions import (
    COOKIE_NAME,
    create_session,
    resolve_session,
    revoke_session,
)

APP_NAME = "Ask Roy"
st.set_page_config(page_title=APP_NAME, page_icon="💬", layout="centered")


def _cookies() -> stx.CookieManager:
    if "_cookie_manager" not in st.session_state:
        st.session_state._cookie_manager = stx.CookieManager(key="ask_roy_cookies")
    return st.session_state._cookie_manager


def _init_state():
    st.session_state.setdefault("user_id", None)
    st.session_state.setdefault("user_email", None)


def _restore_session_from_cookie():
    """If a valid session cookie is present, hydrate session_state from it."""
    if st.session_state.user_id is not None:
        return
    token = _cookies().get(COOKIE_NAME)
    session = resolve_session(token)
    if session:
        st.session_state.user_id = session["user_id"]
        st.session_state.user_email = session["email"]


def _start_session(user_id: int, email: str):
    token, expires_at = create_session(user_id)
    _cookies().set(COOKIE_NAME, token, expires_at=expires_at)
    st.session_state.user_id = user_id
    st.session_state.user_email = email


def _logout():
    revoke_session(_cookies().get(COOKIE_NAME))
    _cookies().delete(COOKIE_NAME)
    st.session_state.user_id = None
    st.session_state.user_email = None


def render_auth():
    st.title(APP_NAME)
    tab_login, tab_signup, tab_reset = st.tabs(["Log in", "Sign up", "Forgot password"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_pw")
            submitted = st.form_submit_button("Log in")
        if submitted:
            ok, msg, user_id = login(email, password)
            if ok:
                _start_session(user_id, email.strip().lower())
                st.rerun()
            else:
                st.error(msg)

    with tab_signup:
        with st.form("signup_form"):
            email = st.text_input("Email", key="signup_email")
            password = st.text_input(
                "Password (min 8 chars)", type="password", key="signup_pw"
            )
            submitted = st.form_submit_button("Create account")
        if submitted:
            ok, msg = signup(email, password)
            (st.success if ok else st.error)(msg)

    with tab_reset:
        st.caption("Enter your email and we'll send you a reset link.")
        with st.form("reset_request_form"):
            email = st.text_input("Email", key="reset_email")
            submitted = st.form_submit_button("Send reset link")
        if submitted:
            ok, msg = request_password_reset(email)
            (st.success if ok else st.error)(msg)


def render_app():
    with st.sidebar:
        st.markdown(f"### {APP_NAME}")
        if st.button("New chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()

        st.divider()

        st.caption(f"Signed in as **{st.session_state.user_email}**")
        if st.button("Log out", use_container_width=True):
            _logout()
            st.rerun()

        with st.expander("Change password"):
            with st.form("change_pw_form", clear_on_submit=True):
                current_pw = st.text_input(
                    "Current password", type="password", key="cp_current"
                )
                new_pw = st.text_input(
                    "New password (min 8 chars)", type="password", key="cp_new"
                )
                if st.form_submit_button("Update"):
                    ok, msg = change_password(
                        st.session_state.user_id, current_pw, new_pw
                    )
                    (st.success if ok else st.error)(msg)

    render_chat()


def render_reset_with_token(token: str):
    st.title(APP_NAME)
    st.subheader("Set a new password")
    with st.form("reset_complete_form"):
        new_password = st.text_input(
            "New password (min 8 chars)", type="password", key="rc_new"
        )
        confirm = st.text_input(
            "Confirm new password", type="password", key="rc_confirm"
        )
        submitted = st.form_submit_button("Update password")
    if submitted:
        if new_password != confirm:
            st.error("Passwords don't match.")
            return
        ok, msg = complete_password_reset(token, new_password)
        if ok:
            st.success(msg)
            st.query_params.clear()
            st.link_button("Go to log in", "/")
        else:
            st.error(msg)


def main():
    _init_state()
    _cookies()  # instantiate so the JS cookie bridge mounts on every run
    _restore_session_from_cookie()

    token = st.query_params.get("reset_token")
    if token:
        render_reset_with_token(token)
        return
    if st.session_state.user_id is None:
        render_auth()
    else:
        render_app()


if __name__ == "__main__":
    main()
