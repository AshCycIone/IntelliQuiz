import streamlit as st
import sqlite3
import openai
import pandas as pd
from dotenv import dotenv_values
import json
from utils import *
from pages.page_utils import *
from database.quiz_general import *
from database.user_general import *
from navigation import make_sidebar
from database import quiz_general
import plotly.express as px

# Initialize the database
initialize_database()
initalize_general_db()

# Create sidebar¯
make_sidebar()

# Load custom CSS
local_css("style/style.css")

# OpenAI API Key
# config = dotenv_values()
# openai.api_key = config['openai']

# Load dummy quiz   
dummy_quiz = load_dummy_quiz()

# Define CSS styles for div
div_style_string = """
border: 1px solid Black; 
border-radius: 8px; 
padding: 16px; 
background-color:rgb(249, 249, 249);
margin-bottom: 16px;
"""    

# st.write(st.session_state)

name=""
email=""
      
# Extract name and user email 
if 'user_name' not in st.session_state or "user_email" not in st.session_state:
    st.error("Please enter your name and email this page.")
    st.stop()
else:
    name = st.session_state.user_name
    email = st.session_state.user_email

def generate_quiz_data(num_records):
    import random
    
    subjects = ['Python', 'Math', 'History', 'Science']
    topics = ['Variables', 'Algebra', 'World War II', 'Physics']
    levels = ['Easy', 'Medium', 'Hard']
    understanding = ['Beginner', 'Intermediate', 'Advanced']
    focus = ['Conceptual', 'Practical', 'Theoretical']
    
    data = []
    for i in range(1, num_records + 1):
        data.append({
            'id': i,
            'subject': random.choice(subjects),
            'topic': random.choice(topics),
            'level': random.choice(levels),
            'understanding': random.choice(understanding),
            'focus': random.choice(focus),
            'questions': random.randint(5, 20),
            'score': random.randint(30, 100)
        })
    return pd.DataFrame(data)

if name and email:
    
    student_data_status, student_data = fetch_student_data(email)
    
    
    if student_data_status and student_data is not None:
        
        df = pd.DataFrame(fetch_user_data(email)[1],columns = ['id',
                                                               'name',
                                                               'email',
                                                               'subject',
                                                               'topic',
                                                               'level',
                                                               'understanding',
                                                               'focus',
                                                               'n_ques',
                                                               'score'])
        
        # df = generate_quiz_data(20)
                    
        # Page Header
        st.title('Performance Dashboard')
        st.markdown("<hr/>", unsafe_allow_html=True)
    
        subject = st.selectbox("Select Subject",list(df["subject"].unique()) + ['All Subjects'])  
        col1, col2 = st.columns([1, 1])
        
        with col1 :
            # User Performance Over Time
            st.markdown("##### 📈 Performance Over Time")
                
            # Filter data for the current subject
            if subject != 'All Subjects':
                subject_data = df[df['subject'] == subject]
                # df[df['subject'] == 'English']
                                
                # Create a line chart for the current subject
                fig = px.line(subject_data, x='id', y='score', markers=True)
                st.plotly_chart(fig, use_container_width=True)
            
            else:
                subject_data = df.copy()
                fig = px.line(subject_data, x='id', y='score', markers=True,color='subject')
                st.plotly_chart(fig, use_container_width=True)
                
        with col2:
            # Difficulty Level Performance
            st.markdown("##### 🎯 Performance by Difficulty Level")
            
            # Filter data for the current subject
            if subject != 'All Subjects':
                subject_data = df[df['subject'] == subject]
                                
                difficulty_avg = subject_data.groupby("level")["score"].mean().reset_index()
                fig = px.bar(difficulty_avg, x="level", y="score", color="score")
                st.plotly_chart(fig, use_container_width=True)
                    
            else:
                subject_data = df.copy()
                difficulty_avg = subject_data.groupby("level")["score"].mean().reset_index()
                fig = px.bar(difficulty_avg, x="level", y="score", color="score")
                st.plotly_chart(fig, use_container_width=True)
                
        # Strong vs Weak Subjects
        st.markdown("##### 📊 Strong & Weak Subjects")
        subject_avg = df.groupby("subject")["score"].mean().reset_index()
        fig = px.bar(subject_avg, x="subject", y="score", color="score")
        st.plotly_chart(fig, use_container_width=True)

        # Suggested Study Areas
        st.markdown("##### 📌 Recommended Focus Areas")
        weak_subjects = subject_avg[subject_avg["score"] < 60]["subject"].tolist()
        if weak_subjects:
            st.warning(f"Consider focusing on: {', '.join(weak_subjects)}")
        else:
            st.success("You're performing well across all subjects! Keep it up!")
       
    else:
        st.error("No data found for the user.")
        st.stop()

else:
    st.error("Please enter your name and email.")
    st.stop()
    