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

# RAG-related imports
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document
import PyPDF2
from docx import Document as DocxDocument
from pptx import Presentation
import tempfile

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

# Setup llm
config = dotenv_values()
os.environ['OPENAI_API_KEY'] = config['openai']

# Initialize the database
initalize_general_db()

# Load openai and embeddings models
llm = load_llm()
embeddings = load_embeddings()

# Create sidebar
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

# Define CSS styles for div
div_style_string = """
border: 1px solid Black; 
border-radius: 8px; 
padding: 16px; 
background-color:rgb(249, 249, 249);
margin-bottom: 16px;
"""    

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
        st.title('AI-Powered Topic Assistance')
        st.markdown("<hr/>", unsafe_allow_html=True)
        st.subheader("Topic Preference")
        st.write("Fill in the details below to get assistance based on your preference.")
        
        with st.form(key="learning_assistance_form"):
            
            st.info("Please fill out all fields.")
            col1, col2, col3 = st.columns([1, 2, 1])
            
            with col1:
                subject = st.selectbox("Subjects",
                                       [i.strip() for i in student_data["subjects"].split(',')])
                
            with col2:
                preferred_depth = st.selectbox("Preferred Depth of Coverage",
                                               ["Beginner", "Intermediate", "Advanced"],
                                               help="Select the depth of coverage you prefer.")
                
            with col3:
                assistance_type = st.multiselect("Type of Assistance",
                                               ["Clarification", "Practice Material", "Study Material", "Problem Solving"],
                                               help="Select the type of assistance you need.")
                
            col4, col5, col6 = st.columns([1, 1, 2])
            
            with col4:
                specific_subtopic = st.text_input("Specific Subtopic",
                                                 help="Enter the specific subtopic you need assistance with.")
                
            with col5: 
                previous_experience = st.radio("Previous Experience",
                                                    ["No", "Yes", "Partial"],
                                                    help="Select your previous experience.")
            
            with col6:
                use_documents = st.radio(
                "Do you have study materials to upload?",
                ["No", "Yes"],
                index=0,
                key="use_documents_radio_form",
                help="Upload PDFs/DOCX/PPTX to ground answers in your own materials."
            )
            
                uploaded_files = None
                process_clicked = False
                
                if use_documents == "Yes":
                
                    uploaded_files = st.file_uploader(
                        "Upload your study materials (PDF, DOCX, PPTX)",
                        type=["pdf", "docx", "pptx"],
                        accept_multiple_files=True,
                        help="Upload textbooks, notes, or curriculum documents",
                        key="doc_uploader"
                    )
                    
                    if uploaded_files:
                        st.write("**Uploaded Files:**")
                        for f in uploaded_files:
                            st.write(f"📄 {f.name} ({f.size/1024:.2f} KB)")
                        process_clicked = True 

            # Primary submit button 
            submitted = st.form_submit_button("Submit", on_click=submit_topic_pref, type="primary")
        
        # Handle document processing after form submission
        if use_documents == "Yes" and process_clicked and uploaded_files:
            with st.spinner("Processing documents..."):
                try:
                    
                    # Process files
                    documents, file_info = process_uploaded_files(uploaded_files)
                    
                    if documents:
                        # Create vector store
                        vectorstore, num_chunks = create_vector_store(documents, embeddings)
                        
                        if vectorstore:
                            st.session_state.vectorstore = vectorstore
                            st.session_state.use_rag = True
                            st.session_state.documents_processed = True
                            st.session_state.uploaded_files_cache = [f.name for f in uploaded_files]
                            st.session_state.rag_status = {
                                "n_docs": len(documents),
                                "n_chunks": num_chunks,
                                "files": file_info
                            }
                            
                            st.success(f"Processed {len(documents)} documents successfully!")
                            # st.info(f"📊 Created {num_chunks} text chunks for retrieval")
                            
                            # with st.expander("📋 Document Details"):
                            #     for info in file_info:
                            #         st.write(f"**{info['name']}**")
                            #         st.write(f"  - Size: {info['size']}")
                            #         st.write(f"  - Pages/Slides: {info['pages']}")
                    else:
                        st.error("❌ No valid documents found to process.")
                        
                except Exception as e:
                    st.error(f"Error processing documents: {str(e)}")
        
        # Show current RAG status
        if st.session_state.documents_processed and st.session_state.use_rag:
            status = st.session_state.rag_status
            
        # Initialize message variable to hold conversation
        if "messages" not in st.session_state:
            st.session_state.messages = []
    
        
        if st.session_state.get("topic_pref_submitted", False):
            student_topic_pref = {
                
                # From the student's data
                "age": student_data["age"],
                "grade_level": student_data["grade_level"],
                "preferred_language": student_data["preferred_language"],
                "subject": subject,
                "understanding_level": student_data["subject_details"][subject]["understanding"],
                "past_learning_methods": student_data["subject_details"][subject]["past_learning_methods"],
                "confidence_level": student_data["subject_details"][subject]["confidience_level"],
                "learning_goals": student_data["subject_details"][subject]["learning_goals"],
                
                # From the topic assistance_form
                "specific_subtopics": specific_subtopic,
                "preferred_depth": preferred_depth,
                "assistance_type": ','.join(assistance_type),
                "previous_experience": previous_experience
            }
            
            system_prompt = refine_prompt(student_topic_pref)
            
            # Display previous interactions
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    
                    # Display sources if available
                    if msg["role"] == "assistant" and "sources" in msg and msg["sources"]:
                        with st.expander("📚 References"):
                            st.write("**Answer based on:** " + ", ".join(msg["sources"]))
            
            if prompt := st.chat_input("How can I help you?"):
    
                st.session_state.messages.append({"role": "user", "content": prompt})
                
                with st.chat_message("user"):
                    st.markdown(prompt)

                with st.chat_message("assistant"):
                    
                    # Check if RAG should be used
                    if st.session_state.use_rag and st.session_state.vectorstore:
                        # Retrieve context from vector store
                        with st.spinner("🔍 Searching documents..."):
                            context, sources = retrieve_context(st.session_state.vectorstore, prompt, k=4)
                        
                        if context:
                            # Construct RAG-enhanced prompt
                            rag_prompt = f"""Based on the following context from the uploaded study materials, answer the student's question.

Context from documents:
{context}

Student's Question: {prompt}

Instructions:
- Provide a clear and detailed answer based primarily on the context provided above
- If the context contains relevant information, cite it in your answer
- If the context doesn't contain enough information to fully answer the question, mention that and provide general guidance based on your knowledge
- Adapt your explanation to the student's level and learning preferences"""
                            
                            messages = [{
                                "role": "system",
                                "content": system_prompt
                            }]
                            
                            # Add conversation history (last 3 exchanges to maintain context)
                            for m in st.session_state.messages[-7:-1]:
                                messages.append({"role": m["role"], "content": m["content"]})
                            
                            # Add current RAG-enhanced prompt
                            messages.append({"role": "user", "content": rag_prompt})
                        else:
                            # No relevant context found
                            sources = []
                            messages = [{
                                "role": "system",
                                "content": system_prompt
                            }]
                            
                            for m in st.session_state.messages[-5:]:
                                messages.append({"role": m["role"], "content": m["content"]})
                        
                    else:
                        # Standard non-RAG conversation
                        sources = []
                        messages = [{
                            "role": "system",
                            "content": system_prompt
                        }]
                        
                        for m in st.session_state.messages[-5:]:
                            messages.append({"role": m["role"], "content": m["content"]})
                    
                    # Get LLM response
                    stream = llm.chat.completions.create(
                        model="gpt-4",
                        messages=messages,
                        stream=True,
                    )
                    
                    response = st.write_stream(stream)
                
                # Save response with sources if RAG was used
                if st.session_state.use_rag and st.session_state.vectorstore and sources:
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response,
                        "sources": sources
                    })
                    
                    # Display sources
                    with st.expander("📚 References"):
                        st.write("**Answer based on:** " + ", ".join(sources))
                else:
                    st.session_state.messages.append({"role": "assistant", "content": response})
                
    else:
        st.error("No data found for the user.")
        st.stop()

else:
    st.error("Please enter your name and email.")
    st.stop()