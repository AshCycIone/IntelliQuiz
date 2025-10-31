import streamlit as st
import sqlite3
import openai
import pandas as pd
from dotenv import dotenv_values
import json
from utils import *
from database.user_general import *
from pages.page_utils import *
from navigation import make_sidebar
import os
from openai import OpenAI
from streamlit_chat import message
import time
from datetime import datetime, timedelta

# RAG-related imports
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document
import PyPDF2
from docx import Document as DocxDocument
from pptx import Presentation
from sentence_transformers import SentenceTransformer, util
import numpy as np

# Load the LLM model
@st.cache_resource
def load_llm():
    llm = OpenAI(api_key=os.environ['OPENAI_API_KEY'])
    return llm

# Load embeddings model
@st.cache_resource
def load_embeddings():
    embeddings = HuggingFaceEmbeddings(model_name='sentence-transformers/all-MiniLM-L6-v2')
    return embeddings

# Load sentence transformer for answer evaluation
@st.cache_resource
def load_sentence_transformer():
    model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
    return model

# Setup
config = dotenv_values()
os.environ['OPENAI_API_KEY'] = config['openai']

# Initialize the database
initalize_general_db()

# Create sidebar
make_sidebar()

# Load custom CSS
local_css("style/style.css")

# OpenAI API Key
openai.api_key = config['openai']

# Define session state
define_session_state()

clear_button = st.sidebar.button('Refresh')
if clear_button:
    clear_exam_session_state()
    st.rerun()

name = ""
email = ""

# Extract name and user email
if 'user_name' not in st.session_state or "user_email" not in st.session_state:
    st.error("Please enter your name and email.")
    st.stop()
else:
    name = st.session_state.user_name
    email = st.session_state.user_email

if name and email:
    student_data_status, student_data = fetch_student_data(email)
    
    if student_data_status and student_data is not None:
        
        # Page Header
        st.title('AI-Powered Exam & Assignment Generator')
        st.markdown("<hr/>", unsafe_allow_html=True)
        
        # Check if exam is in progress
        if st.session_state.exam_started and not st.session_state.exam_submitted:
            st.subheader("Exam in Progress")
            
            exam = st.session_state.generated_exam
            
            # Fragment for timer - only this section reruns every second
            @st.fragment(run_every=1.0)  # Auto-reruns every 1 second
            def timer_display():
                """Timer fragment that updates independently"""
                elapsed_time = time.time() - st.session_state.exam_start_time
                time_limit = st.session_state.exam_time_limit * 60  # Convert to seconds
                remaining_time = max(0, time_limit - elapsed_time)
                
                col1, col2, col3 = st.columns([2, 1, 1])
                with col1:
                    st.markdown(f"##### {exam['exam_title']}")
                with col2:
                    st.metric("Total Marks", exam['total_marks'])
                with col3:
                    mins, secs = divmod(int(remaining_time), 60)
                    if remaining_time > 0:
                        st.metric("⏱️ Time Left", f"{mins:02d}:{secs:02d}")
                    else:
                        st.error("⏰ Time's Up!")
                
                # Auto-submit when time is up
                if remaining_time <= 0 and not st.session_state.exam_submitted:
                    st.warning("⏰ Time limit reached! Auto-submitting exam...")
                    st.session_state.exam_submitted = True
                    time.sleep(0.5)
                    st.rerun()
            
            timer_display()       
            
            st.markdown("---")
            # Display questions
            for idx, question in enumerate(exam['questions']):
                q_num = question['question_number']
                q_type = question['question_type']
                q_text = question['question_text']
                marks = question['marks']
                
                st.markdown(f"**Question {q_num}** ({marks} marks) - *{q_type.replace('_', ' ').title()}*")
                st.write(q_text)
                
                # Answer input based on question type
                if q_type == "mcq":
                    options = question['options']
                    answer = st.radio(
                        "Select your answer:",
                        options,
                        key=f"q_{q_num}",
                        index=None
                    )
                    if answer:
                        st.session_state.student_answers[q_num] = answer[0]  # Store just the letter
                
                elif q_type == "one_word":
                    answer = st.text_input(
                        "Your answer (one word):",
                        key=f"q_{q_num}",
                        max_chars=50
                    )
                    st.session_state.student_answers[q_num] = answer
                
                elif q_type == "one_line":
                    answer = st.text_input(
                        "Your answer (one line):",
                        key=f"q_{q_num}",
                        max_chars=200
                    )
                    st.session_state.student_answers[q_num] = answer
                
                elif q_type == "paragraph":
                    answer = st.text_area(
                        "Your answer (paragraph):",
                        key=f"q_{q_num}",
                        max_chars=1000,
                        height=150
                    )
                    st.session_state.student_answers[q_num] = answer
                
                st.markdown("---")
            
            # Submit button
            col1, col2, col3 = st.columns([1, 1, 1])
            with col2:
                if st.button("Submit Exam", type="primary", use_container_width=True):
                    st.session_state.exam_submitted = True
                    st.rerun()
        
        # Show results after submission
        elif st.session_state.exam_submitted and st.session_state.exam_results:
            st.subheader("Exam Results")
            
            results = st.session_state.exam_results
            
            # Overall score
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Score", f"{results['total_score']:.1f}/{results['total_marks']}")
            with col2:
                percentage = (results['total_score'] / results['total_marks']) * 100
                st.metric("Percentage", f"{percentage:.1f}%")
            with col3:
                st.metric("Questions Attempted", f"{results['attempted']}/{results['total_questions']}")
            with col4:
                if percentage >= 90:
                    grade = "A+"
                elif percentage >= 80:
                    grade = "A"
                elif percentage >= 70:
                    grade = "B"
                elif percentage >= 60:
                    grade = "C"
                elif percentage >= 50:
                    grade = "D"
                else:
                    grade = "F"
                st.metric("Grade", grade)
            
            st.markdown("---")
            
            # Detailed results
            st.subheader("Detailed Answer Review")
            
            for result in results['question_results']:
                q_num = result['question_number']
                q_text = result['question_text']
                q_type = result['question_type']
                marks = result['marks']
                score = result['score']
                student_ans = result['student_answer']
                correct_ans = result['correct_answer']
                feedback = result['feedback']
                
                # Color code based on score
                if score >= marks * 0.8:
                    color = "green"
                    icon = "✅"
                elif score >= marks * 0.5:
                    color = "orange"
                    icon = "⚠️"
                else:
                    color = "red"
                    icon = "❌"
                
                with st.expander(f"{icon} Question {q_num} - Score: {score:.1f}/{marks}"):
                    st.markdown(f"**Question:** {q_text}")
                    st.markdown(f"**Type:** {q_type.replace('_', ' ').title()}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Your Answer:**")
                        st.info(student_ans if student_ans else "Not attempted")
                    with col2:
                        st.markdown("**Correct/Model Answer:**")
                        st.success(correct_ans)
                    
                    st.markdown(f"**Feedback:** {feedback}")
            
            st.markdown("---")
            
            # Action buttons
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Generate New Exam", use_container_width=True):
                    clear_exam_session_state()
            with col2:
                if st.button("Back to Home", use_container_width=True):
                    st.switch_page("app.py")
        
        # Exam configuration form
        else:
            st.subheader("Exam Configuration")
            st.write("Configure your exam settings and upload past question papers for style matching.")
            
            with st.form(key="exam_config_form"):
                
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    subject = st.selectbox(
                        "Subject",
                        [i.strip() for i in student_data["subjects"].split(',')]
                    )
                    
                    topic = st.text_input(
                        "Topic/Subtopic",
                        help="Enter the specific topic for the exam"
                    )
                    
                    difficulty = st.selectbox(
                        "Difficulty Level",
                        ["Easy", "Medium", "Hard"],
                        index=1
                    )
                
                with col2:
                    time_limit = st.number_input(
                        "Time Limit (minutes)",
                        min_value=1,
                        max_value=180,
                        value=30,
                        step=5
                    )
                    
                    total_questions = st.number_input(
                        "Total Number of Questions",
                        min_value=4,
                        max_value=50,
                        value=10,
                        step=1
                    )
                
                st.write("Question Distribution")
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    num_mcq = st.number_input("MCQs", min_value=1, max_value=30, value=1, step=1)
                with col2:
                    num_one_word = st.number_input("One Word", min_value=1, max_value=20, value=1, step=1)
                with col3:
                    num_one_line = st.number_input("One Line", min_value=1, max_value=20, value=1, step=1)
                with col4:
                    num_paragraph = st.number_input("Paragraph", min_value=1, max_value=10, value=1, step=1)
                
                # RAG Document Upload Section
                use_past_papers = "Yes"
                uploaded_files = None
                process_clicked = False
                
                if use_past_papers == "Yes":
                    uploaded_files = st.file_uploader(
                        "Upload past question papers (PDF, DOCX, PPTX)",
                        type=["pdf", "docx", "pptx"],
                        accept_multiple_files=True,
                        help="Upload past exam papers for style matching",
                        key="exam_doc_uploader"
                    )
                    
                    if uploaded_files:
                        st.write("**Uploaded Files:**")
                        for f in uploaded_files:
                            st.write(f"📄 {f.name} ({f.size/1024:.2f} KB)")
                        
                        process_clicked = True
                
                # Generate button
                generate_clicked = st.form_submit_button("Generate Exam", type="primary")
            
            # Handle document processing
            if use_past_papers == "Yes" and process_clicked and uploaded_files:
                
                with st.spinner("Processing past question papers..."):
                    try:
                        embeddings = load_embeddings()
                        documents, file_info = process_uploaded_files(uploaded_files)
                        
                        if documents:
                            vectorstore, num_chunks = create_vector_store(documents, embeddings)
                            
                            if vectorstore:
                                st.session_state.exam_vectorstore = vectorstore
                                st.session_state.exam_documents_processed = True
                                
                                st.success(f"Processed {len(documents)} documents successfully!")
                                # st.info(f"📊 Created {num_chunks} text chunks for style matching")
                                
                                # with st.expander("📋 Document Details"):
                                #     for info in file_info:
                                #         st.write(f"**{info['name']}** - {info['size']} - {info['pages']} pages")
                        else:
                            st.error("❌ No valid documents found")
                    except Exception as e:
                        st.error(f"Error processing documents: {str(e)}")
                        
                        
                if num_mcq + num_one_word + num_one_line + num_paragraph != total_questions:
                    st.error(f"⚠️ Question distribution ({num_mcq + num_one_word + num_one_line + num_paragraph}) must equal total questions ({total_questions})")
                elif not topic:
                    st.error("⚠️ Please enter a topic for the exam")
                else:
                    # Generate exam
                    with st.spinner("Generating your personalized exam..."):
                        llm = load_llm()
                        
                        # Get context from RAG if available
                        context = ""
                        if st.session_state.exam_documents_processed and st.session_state.exam_vectorstore:
                            context, _ = retrieve_context(st.session_state.exam_vectorstore, f"{subject} {topic} exam questions", k=5)
                        
                        exam_config = {
                            'subject': subject,
                            'topic': topic,
                            'difficulty': difficulty,
                            'total_questions': total_questions,
                            'num_mcq': num_mcq,
                            'num_one_word': num_one_word,
                            'num_one_line': num_one_line,
                            'num_paragraph': num_paragraph
                        }
                        
                        student_profile = {
                            'grade_level': student_data.get('grade_level', 'N/A'),
                            'understanding_level': student_data["subject_details"].get(subject, {}).get("understanding", "Intermediate")
                        }
                        
                        exam = None
                        if st.session_state.generated_exam is None:
                            exam = generate_exam_questions(llm, student_profile, exam_config, context)
                            # exam = {'exam_title': 'Elementary Python Data Exam', 'total_marks': 10, 'questions': [{'question_number': 1, 'question_type': 'mcq', 'question_text': 'What is the correct way to create a list in Python?', 'marks': 2, 'options': ['1) list = []', '2) list = ()', '3) list = {}', "4) list = ''"], 'correct_answer': '1', 'model_answer': ''}, {'question_number': 2, 'question_type': 'mcq', 'question_text': 'Which of the following is a valid variable name in Python?', 'marks': 2, 'options': ['1) 2ndVariable', '2) second-variable', '3) second_variable', '4) second variable'], 'correct_answer': '3', 'model_answer': ''}, {'question_number': 3, 'question_type': 'one_word', 'question_text': 'What data type is used to store true or false values in Python?', 'marks': 1, 'model_answer': 'Boolean'}, {'question_number': 4, 'question_type': 'one_line', 'question_text': 'What is the function used to add an item to a list in Python?', 'marks': 1, 'model_answer': "The function used to add an item to a list is 'append()'."}, {'question_number': 5, 'question_type': 'paragraph', 'question_text': 'Explain what a dictionary is in Python and provide an example.', 'marks': 4, 'model_answer': "A dictionary in Python is a collection of key-value pairs where each key is unique. It is used to store data values like a map, allowing for fast retrieval. For example, a dictionary can be created as follows: my_dict = {'name': 'Alice', 'age': 10}. In this case, 'name' and 'age' are keys, and 'Alice' and '10' are their respective values."}]}
                        else:
                            exam = st.session_state.generated_exam
                        
                        st.write(exam)
                        if exam:
                            st.session_state.generated_exam = exam
                            st.session_state.exam_time_limit = time_limit
                            # st.success("✅ Exam generated successfully!")
                            # st.info("👇 Scroll down to start the exam")
                            
                            # Show exam preview
                            st.markdown("---")
                            st.subheader("📄 Exam Preview")
                            st.write(f"**Title:** {exam['exam_title']}")
                            st.write(f"**Total Marks:** {exam['total_marks']}")
                            st.write(f"**Total Questions:** {len(exam['questions'])}")
                            st.write(f"**Time Limit:** {time_limit} minutes")
                            
                            if st.button("▶️ Start Exam", type="primary", use_container_width=True):
                                st.session_state.exam_started = True
                                st.session_state.exam_start_time = time.time()
                                st.session_state.student_answers = {}
                                st.rerun()
                                        
        
        # Process exam submission
        if st.session_state.exam_submitted and not st.session_state.exam_results:
            with st.spinner("Evaluating your answers..."):
                exam = st.session_state.generated_exam
                answers = st.session_state.student_answers
                
                # Load similarity model
                similarity_model = load_sentence_transformer()
                
                total_score = 0
                total_marks = exam['total_marks']
                question_results = []
                attempted = 0
                
                for question in exam['questions']:
                    # print('Question : ',question)
                    q_num = question['question_number']
                    q_type = question['question_type']
                    marks = question['marks']
                    
                    if q_type== 'mcq':
                        correct_answer = question.get('correct_answer','')
                        model_answer = correct_answer 
                    else:
                        model_answer = question.get('model_answer', correct_answer)
                    
                    student_answer = answers.get(q_num, "")
                    
                    if student_answer and student_answer.strip():
                        attempted += 1
                        
                    print(f'Model answer : {model_answer.strip().upper()}')
                    print('Student answer : ',student_answer)
                    # Evaluate answer
                    score_ratio, feedback = evaluate_answer(
                        student_answer,
                        model_answer,
                        q_type,
                        similarity_model
                    )
                    
                    score = score_ratio * marks
                    total_score += score
                    
                    question_results.append({
                        'question_number': q_num,
                        'question_text': question['question_text'],
                        'question_type': q_type,
                        'marks': marks,
                        'score': score,
                        'student_answer': student_answer if student_answer else "Not attempted",
                        'correct_answer': model_answer,
                        'feedback': feedback
                    })
                
                # Store results
                st.session_state.exam_results = {
                    'total_score': total_score,
                    'total_marks': total_marks,
                    'total_questions': len(exam['questions']),
                    'attempted': attempted,
                    'question_results': question_results
                }
                
                st.rerun()
    
    else:
        st.error("No data found for the user.")
        st.stop()

else:
    st.error("Please enter your name and email.")
    st.stop()