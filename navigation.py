import streamlit as st

def make_sidebar():
    
    with st.sidebar:
            
        st.title("Service Menu")
        st.write("")
        st.page_link("pages/topic.py",label="Topic Assistance",icon="🔒")
        st.page_link("pages/quiz.py",label="Quiz Assistance",icon="📝")
        st.page_link("pages/exam.py",label="Exam & Assignment Assistance",icon="📝")
        st.page_link("pages/performance.py",label="Performance",icon="📊")
        
        # st.markdown("<br>"*1, unsafe_allow_html=True)
        st.markdown("<hr/>", unsafe_allow_html=True)
        st.page_link("pages/student_data.py",label="My Account",icon="📊")
        
        st.subheader("About me")
        st.write("Hi, I'm Ashwath, a 9th grader and machine learning is a field that really captivates my interest, and so I wish to better both myself and my community through projects like these.")
        