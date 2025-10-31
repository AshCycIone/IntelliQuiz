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

# Initialize the database
initialize_database()
initalize_general_db()

# Create sidebar¯
make_sidebar()

# Load custom CSS
local_css("style/style.css")

# OpenAI API Key
config = dotenv_values()
openai.api_key = config['openai']

# Load dummy quiz   
dummy_quiz = load_dummy_quiz()

# Define session state
define_session_state()

clear_button = st.sidebar.button('Refresh')
if clear_button:
    clear_quiz_session_state()
    st.rerun()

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

if name and email:
    
    student_data_status, student_data = fetch_student_data(email)
    
    if student_data_status and student_data is not None:
        
        # Page Header
        st.title('AI-Powered Quiz Assistance')
        st.markdown("<hr/>", unsafe_allow_html=True)
        st.subheader("Quiz Preference")
        st.write("Fill in the details below to generate a quiz tailored to your preferences.")

        # Form for quiz input
        with st.form("quiz_form"):
            st.session_state.form_1_submitted = True
            
            col1, col2, col3 = st.columns([1, 1, 1])    
            with col1:
                subject = st.selectbox("Subject",
                                                  [i.strip() for i in student_data["subjects"].split(',')])    
            with col2:
                topic = st.text_input("Subtopic", help="Enter the topic (e.g., Algebra).")
            with col3:
                level = st.selectbox("Difficulty Level", ["Easy", "Medium", "Hard"])
                
            col4, col5, col6 = st.columns([1, 1, 2])
            with col4:
                understanding = st.selectbox("Understanding Level", ["Beginner", "Intermediate", "Advanced"])
            with col5:
                focus_on_quiz = st.radio("Focus on Quiz", ["Conceptual questions", 
                                                    "Problem-solving questions", 
                                                    "A mix of both"])
            with col6:
                number_of_questions = st.slider("Number of Questions", min_value=2, max_value=20, value=5)
            
            generate_button = st.form_submit_button("Generate Quiz")

        # Process user inputs and generate quiz
        if generate_button:
            st.session_state.form_1_submitted = True
            st.session_state.subject = subject
            st.session_state.topic = topic
            st.session_state.level = level
            st.session_state.understanding = understanding
            st.session_state.number_of_questions = number_of_questions
            st.session_state.focus_on_quiz = focus_on_quiz
            st.rerun()
            
        if st.session_state.form_1_submitted and not st.session_state.form_2_submitted and \
            st.session_state.subject and st.session_state.topic and \
            st.session_state.level and st.session_state.understanding and \
            st.session_state.number_of_questions and st.session_state.focus_on_quiz:
                
            # Create a placeholder for the info message
            placeholder = st.empty()
            placeholder.info("Generating your quiz... Please wait.")

            if st.session_state.already_gen == False:
                quiz_data_raw = generate_quiz(st.session_state.subject, st.session_state.topic, 
                                            st.session_state.level, st.session_state.understanding,
                                            st.session_state.number_of_questions, st.session_state.focus_on_quiz)
                st.session_state.already_gen = True
                st.session_state.quiz_data_raw = quiz_data_raw
            else:
                quiz_data_raw = st.session_state.quiz_data_raw
                
            if quiz_data_raw:
                placeholder.empty()
                st.subheader("Quiz")
                
                try:
                    quiz_data = eval(quiz_data_raw)  # Convert JSON string to Python object
                except :        
                    quiz_data = f"""{dummy_quiz }"""
                    quiz_data = eval(quiz_data)
                
                user_answers = {}

                with st.form("quiz_render"):

                    for idx, question in enumerate(quiz_data):
                        st.write(f"**Q{idx + 1}: {question['question']}**")
                        options = question["options"]
                        
                        # If more than one correct answer, use multiselect
                        if len(question["correct_answers"]) > 1:
                            user_answers[idx] = st.multiselect(
                                f"Select the correct answer(s) for Q{idx + 1}:",
                                options,
                                key=f"question_{idx}"
                            )
                        else:
                            user_answers[idx] = st.radio(
                                f"Select the correct answer for Q{idx + 1}:",
                                options,
                                key=f"question_{idx}"
                            )
                            
                    evaluate_quiz = st.form_submit_button("Submit Quiz")
                    
                # Submit button
                if evaluate_quiz:
                    st.session_state.form_2_submitted = True
                    st.session_state.quiz_data = quiz_data
                    st.session_state.user_answers = user_answers
                    st.rerun()

        if st.session_state.form_2_submitted:
            
            # Initialize score and total questions
            score = 0
            total = len(st.session_state.quiz_data)

            with st.container():
                
                display_string = """ """
                # Evaluate the answers
                for idx, question in enumerate(st.session_state.quiz_data):
                    correct_indices = question["correct_answers"]
                    correct_answers = [question["options"][int(i)] for i in correct_indices]

                    if isinstance(st.session_state.user_answers[idx], list):  # Multiselect case
                        if set(st.session_state.user_answers[idx]) == set(correct_answers):
                            score += 1
                    else:  # Single selection case
                        if st.session_state.user_answers[idx] in correct_answers:
                            score += 1
                
                score_frac = score/total
                
                st.subheader("Results")
                st.success(f"Your Score: {score}/{total}")
                    
                # Show correct answers for each question
                for idx, question in enumerate(st.session_state.quiz_data):
                    display_string += f"Q{idx + 1}: {question['question']}\n\n"
                    display_string += f"Your Answer: {st.session_state.user_answers[idx]}\n\n"

                    correct_indices = question["correct_answers"]
                    correct_answers = [question["options"][int(i)] for i in correct_indices]
                    display_string += f"Correct Answer(s): {', '.join(correct_answers)}\n\n\n"
                    
                st.subheader("Solutions")
                st.markdown(
                f"""
                <div style="{div_style_string}">
                    <p style="font-size: 16px;">{display_string}</p>
                </div>
                """,
                unsafe_allow_html=True)
                
                st.subheader("Feedback")
                with st.expander("Feedback"):
                    with st.spinner("Wait for it..."):
                        st.write(analyze_quiz_feedback(display_string, st.session_state, score/total))
            
            # Save to database
            user_data = (name, email, st.session_state.subject, st.session_state.topic, 
                        st.session_state.level, st.session_state.understanding, 
                        st.session_state.focus_on_quiz, st.session_state.number_of_questions, score_frac*100)
            
            insert_status, insert_msg = quiz_general.update_student_data(user_data)  
            # print(insert_status, insert_msg)
            
        with st.expander("View Student Performance Data"):
            df = pd.DataFrame(fetch_user_data(email)[1], columns=["id", "Name", "Email", "Subject", "Topic", "Level", "Understanding", "Focus", "Question", "Score(%)"])
            st.table(df.loc[:, ["Subject", "Topic", "Level", "Understanding", "Focus", "Question", "Score(%)"]])
        
        if st.session_state.form_2_submitted:
            # Action buttons
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Generate New Quiz", use_container_width=True):
                    # Reset all quiz states
                    clear_quiz_session_state()
                    st.rerun()
            with col2:
                if st.button("Back to Home", use_container_width=True):
                    st.switch_page("app.py")

    else:
        st.error("No data found for the user.")
        st.stop()

else:
    st.error("Please enter your name and email.")
    st.stop()
    