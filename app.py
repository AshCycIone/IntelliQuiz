import streamlit as st
from navigation import make_sidebar
from utils import *
import warnings

warnings.filterwarnings("ignore")

# Create sidebar
make_sidebar()

# Load custom CSS
local_css("style/style.css")

# Page Header
st.title('AI-Powered Tutoring')
about_app = "This project is a **Streamlit-based AI-Powered Tutoring System** designed to assist students by providing **personalized learning assistance**, **context-aware support**, **quiz assistance** eand **exam-level evaluations**. The system uses **advanced LLMs (GPT-4)** along with **Retrieval-Augmented Generation (RAG)** and **embedding-based evaluation** to deliver intelligent, adaptive learning experiences."
st.markdown(about_app)

# Enter student name and email 
st.subheader("Student Details")
st.markdown("<hr/>",unsafe_allow_html=True)
name = st.text_input("Name").strip()
email = st.text_input("Email").strip()

if name:
    st.session_state.user_name = name
if email:
    st.session_state.user_email = email