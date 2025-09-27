import streamlit as st
import requests

API_BASE = "http://localhost:8000"  # or your deployed URL

# -------------------------
# Signup
# -------------------------
def signup():
    st.subheader("Sign Up (New User)")
    username = st.text_input("Username")
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Sign Up"):
        # Register new user
        r = requests.post(f"{API_BASE}/auth/signup", json={
            "username": username,
            "email": email,
            "password": password
        })

        if r.status_code == 200:
            st.success("✅ Account created! Logging in...")

            # Auto-login user right after signup
            login_r = requests.post(f"{API_BASE}/auth/login", data={
                "username": email,
                "password": password
            })

            if login_r.status_code == 200:
                st.session_state.token = login_r.json()["access_token"]
                st.session_state.logged_in = True

                # Fetch user_id using /me endpoint
                headers = {"Authorization": f"Bearer {st.session_state.token}"}
                me_r = requests.get(f"{API_BASE}/me", headers=headers)
                if me_r.status_code == 200:
                    user = me_r.json()
                    st.session_state.user_id = user["id"]
                    st.session_state.username = user["username"]
                    st.success(f"🎉 Welcome {user['username']}!")
                else:
                    st.error("❌ Could not fetch user info")
            else:
                st.error("Login failed after signup")
        else:
            st.error(r.json().get("detail", "Signup failed"))


# -------------------------
# Login (password or simple)
# -------------------------
def login():
    st.subheader("Login with Username + Password")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        r = requests.post(f"{API_BASE}/auth/login", data={
            "username": username,
            "password": password
        })

        if r.status_code == 200:
            token = r.json()["access_token"]
            st.session_state.token = token
            st.session_state.logged_in = True

            # Get user info using /me
            headers = {"Authorization": f"Bearer {token}"}
            me_r = requests.get(f"{API_BASE}/me", headers=headers)
            if me_r.status_code == 200:
                user = me_r.json()
                st.session_state.user_id = user["id"]
                st.session_state.username = user["username"]
                st.success(f"✅ Welcome {user['username']}!")
            else:
                st.error("Failed to fetch user info")
        else:
            st.error("Login failed")


# -------------------------
# Generate Questions
# -------------------------
def generate_questions():
    st.subheader("Generate New Questions")
    topic = st.text_input("Topic")
    difficulty = st.selectbox("Difficulty", ["easy", "medium", "hard"])
    company = st.text_input("Company (optional)", value="")

    if st.button("Generate"):
        headers = {"Authorization": f"Bearer {st.session_state.token}"} if "token" in st.session_state else {}
        r = requests.post(f"{API_BASE}/questions/generate", json={
            "topic": topic,
            "difficulty": difficulty,
            "company": company
        }, headers=headers)

        if r.status_code == 200:
            st.success("✅ Questions generated!")
            for q in r.json():
                st.write(f"**{q['title']}**")
                st.write(q["body"])
        else:
            st.error(r.json().get("detail", "Failed to generate questions"))

# -------------------------
# View Previous Questions
# -------------------------
def view_questions():
    st.subheader("Your Previous Questions")
    user_id = st.session_state.get("user_id")
    if not user_id:
        st.warning("You must be logged in.")
        return

    headers = {"Authorization": f"Bearer {st.session_state.get('token', '')}"}
    r = requests.get(f"{API_BASE}/questions/user/{user_id}", headers=headers)
    
    if r.status_code == 200:
        questions = r.json()
        if not questions:
            st.info("No questions found.")
        for q in questions:
            with st.expander(q["title"]):
                st.markdown(q["body"])
                st.markdown(f"**Difficulty**: {q['difficulty']}")
                get_feedback(q["id"])
    else:
        st.error("Failed to fetch your questions.")


# -------------------------
# Get AI Feedback
# -------------------------
def get_feedback(question_id):
    st.markdown("---")
    answer = st.text_area(f"Your Answer for Q{question_id}")
    if st.button(f"Get Feedback Q{question_id}"):
        r = requests.post(f"{API_BASE}/questions/feedback/{question_id}/", json={"answer": answer})
        if r.status_code == 200:
            fb = r.json()
            st.success("✅ Feedback:")
            st.markdown(f"**Strengths**:\n{fb['strengths']}")
            st.markdown(f"**Weaknesses**:\n{fb['weaknesses']}")
            st.markdown(f"**Suggestions**:\n{fb['suggestions']}")
            st.markdown(f"**Better Answer**:\n{fb['better_answer']}")
        else:
            st.error("Failed to get feedback")

# -------------------------
# Streamlit Navigation
# -------------------------
def main():
    st.title("🧠 AI Question Generator & Feedback App")

    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        choice = st.radio("Choose an option", ["Login", "Sign Up"])
        if choice == "Login":
            login()
        else:
            signup()
    else:
        st.sidebar.success("✅ Logged In")
        nav = st.sidebar.radio("Menu", ["Generate Questions", "View My Questions"])
        if nav == "Generate Questions":
            generate_questions()
        elif nav == "View My Questions":
            view_questions()

main()
