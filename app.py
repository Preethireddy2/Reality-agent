import streamlit as st
from agent import run_gemini_agent

st.set_page_config(page_title="DigitomicsAI Agent", page_icon="🏠")
st.title("Autonomous Property-Discovery Agent")
st.caption("Powered by Gemini native tool-calling architecture.")

# Safe UI interaction box for runtime credentials
gemini_key = st.sidebar.text_input("Enter Gemini API Key", type="password")

if gemini_key:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if user_prompt := st.chat_input("e.g., I need a 3 bedroom home under 700k. Short commute times are critical."):
        st.session_state.messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        with st.chat_message("assistant"):
            with st.spinner("Gemini is orchestrating multi-source property checks..."):
                try:
                    output = run_gemini_agent(user_prompt, gemini_key)
                    st.markdown(output)
                    st.session_state.messages.append({"role": "assistant", "content": output})
                except Exception as e:
                    st.error(f"An unexpected error occurred during execution: {str(e)}")
else:
    st.info("Provide your Gemini API key in the sidebar to initiate live agent orchestration loops.")