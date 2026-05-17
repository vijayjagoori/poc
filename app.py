import streamlit as st

from auth import change_password, login, reset_password, signup
from chat import render_chat
from todos import add_todo, delete_todo, list_todos, set_done

st.set_page_config(page_title="Todo App", page_icon="check", layout="centered")


def _init_state():
    st.session_state.setdefault("user_id", None)
    st.session_state.setdefault("user_email", None)


def _logout():
    st.session_state.user_id = None
    st.session_state.user_email = None


def render_auth():
    st.title("Todo App")
    tab_login, tab_signup, tab_reset = st.tabs(["Log in", "Sign up", "Forgot password"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_pw")
            submitted = st.form_submit_button("Log in")
        if submitted:
            ok, msg, user_id = login(email, password)
            if ok:
                st.session_state.user_id = user_id
                st.session_state.user_email = email.strip().lower()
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
        st.caption(
            "POC reset: no email verification. Anyone who knows your email can "
            "reset your password."
        )
        with st.form("reset_form"):
            email = st.text_input("Email", key="reset_email")
            new_password = st.text_input(
                "New password (min 8 chars)", type="password", key="reset_pw"
            )
            submitted = st.form_submit_button("Reset password")
        if submitted:
            ok, msg = reset_password(email, new_password)
            (st.success if ok else st.error)(msg)


def _render_todos_tab():
    user_id = st.session_state.user_id

    st.title("Your todos")

    with st.form("add_todo_form", clear_on_submit=True):
        title = st.text_input("New todo", placeholder="What needs to be done?")
        if st.form_submit_button("Add") and title.strip():
            add_todo(user_id, title)
            st.rerun()

    todos = list_todos(user_id)
    if not todos:
        st.info("No todos yet. Add one above.")
        return

    for todo in todos:
        c1, c2, c3 = st.columns([0.1, 0.75, 0.15])
        with c1:
            new_done = st.checkbox(
                "done",
                value=todo["done"],
                key=f"done_{todo['id']}",
                label_visibility="collapsed",
            )
            if new_done != todo["done"]:
                set_done(user_id, todo["id"], new_done)
                st.rerun()
        with c2:
            text = todo["title"]
            st.markdown(f"~~{text}~~" if todo["done"] else text)
        with c3:
            if st.button("Delete", key=f"del_{todo['id']}"):
                delete_todo(user_id, todo["id"])
                st.rerun()


def render_app():
    with st.sidebar:
        st.write(f"Signed in as **{st.session_state.user_email}**")
        if st.button("Log out"):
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

    tab_todos, tab_chat = st.tabs(["Todos", "Chat"])
    with tab_todos:
        _render_todos_tab()
    with tab_chat:
        render_chat()


def main():
    _init_state()
    if st.session_state.user_id is None:
        render_auth()
    else:
        render_app()


if __name__ == "__main__":
    main()
