# Import libraries
import streamlit as st
import openai
import os

# RAG-related imports
from langchain_community.text_splitter import RecursiveCharacterTextSplitter
from langchain.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document
import PyPDF2
from docx import Document as DocxDocument
from pptx import Presentation
import tempfile
import json

# Student_data.py utils

# Function to create subject specific fields
def create_subjects_specific_fields(subjects_list):
    
    # Dictionary to store data for each subject
    subject_data = {}
    
    for subject in subjects_list:
        st.subheader("Details for "+subject)
        
        understanding = st.selectbox(f"Level of Understanding for {subject}",
                                     ["Beginner","Intermediate","Advanced"],
                                     key = f"understanding_{subject}")

        past_learning_methods = st.text_area(f"Past Learning Methods for {subject} (e.g., Lectures, Online videos, etc.)",
                                             key = f"methods_{subject}")
        
        confidience_level = st.slider(f"Confidence Level for {subject} (Rate from 1-5)",
                                      1,5,3,
                                      key = f"condifience_{subject}")
        
        learning_goals = st.text_area(f"Learning Goals for {subject} (e.g., master basics, prepare for exam, etc.)",
                                        key = f"goals_{subject}")
        
        subject_data[subject] = {
            "understanding":understanding,
            "past_learning_methods":past_learning_methods,
            "confidience_level":confidience_level,
            "learning_goals":learning_goals
        }
        
    return subject_data

def validate_subject_data(subject_data):
    error_msg = """"""
    for subject, data in subject_data.items():
        for field,value in data.items():
            if not value or str(value).strip() == "":
                error_msg += f"Field {field} for {subject} is required.<br>"
        if error_msg:
            return False,error_msg
    return True,None

def create_subjects_specific_fields_update(student_data):
    
    subject_data = student_data.get("subject_details",{})
    

    for subject, data in subject_data.items():
        
        st.subheader("Details for "+subject)
        
        # Select the current value as the default, use old valye if no new value is provided
        new_understanding_level = st.selectbox("Level of Understanding",
                                            ["Beginner","Intermediate","Advanced"],
                                            index = ["Beginner","Intermediate",
                                                     "Advanced"].index(data.get("understanding",
                                                                                "Intermediate")),
                                            key = f"understanding_update_{subject}")
        
        new_past_learning_methods = st.text_area(f"Past Learning Methods (e.g., Lectures, Online videos",
                                                value = data.get("past_learning_methods",""),
                                                key = f"methods_update_{subject}")
        
        new_confidience_level = st.slider(f"Confidence Level (Rate from 1-5)",
                                        1,5,data.get("confidience_level",3),
                                        key = f"condifience_update_{subject}")
        
        new_learning_goals = st.text_area(f"Learning Goals (e.g., master basics, prepare for exam, etc.)",
                                        value = data.get("learning_goals",""),
                                        key = f"goals_update_{subject}")
        
        # Update the subject data with new or old values
        subject_data[subject] = {
            "understanding":new_understanding_level,
            "past_learning_methods":new_past_learning_methods,
            "confidience_level":new_confidience_level,
            "learning_goals":new_learning_goals
        }
        
    return subject_data

# Quiz Utils
# Load dummy quiz
@st.cache_resource
def load_dummy_quiz():
    with open("dummyquiz.txt", "r") as file:
        return file.read()

# Function to define session state
def define_session_state():
    # Initialize session state for form visibility and inputs
    if "form_1_submitted" not in st.session_state:
        st.session_state.form_1_submitted = False

    if "form_2_submitted" not in st.session_state:
        st.session_state.form_2_submitted = False
        
    if "name" not in st.session_state:
        st.session_state.name = None
        
    if "subject" not in st.session_state:
        st.session_state.subject = None
        
    if "topic" not in st.session_state:
        st.session_state.topic = None
        
    if "level" not in st.session_state:
        st.session_state.level = None
        
    if "understanding" not in st.session_state:
        st.session_state.understanding = None
        
    if "number_of_questions" not in st.session_state:
        st.session_state.number_of_questions = None
        
    if "focus_on_quiz" not in st.session_state:
        st.session_state.focus_on_quiz = None

    if "already_gen" not in st.session_state:
        st.session_state.already_gen = False
        
    if "quiz_data_raw" not in st.session_state:
        st.session_state.quiz_data_raw = None
        
    # Initialize RAG-specific session state
    if "vectorstore" not in st.session_state:
        st.session_state.vectorstore = None
    
    if "use_rag" not in st.session_state:
        st.session_state.use_rag = False
    
    if "documents_processed" not in st.session_state:
        st.session_state.documents_processed = False
    
    if "uploaded_files_cache" not in st.session_state:
        st.session_state.uploaded_files_cache = None
    
    if "rag_status" not in st.session_state:
        st.session_state.rag_status = {}
        
    # Initialize exam-specific session state
    if "exam_vectorstore" not in st.session_state:
        st.session_state.exam_vectorstore = None
    
    if "exam_documents_processed" not in st.session_state:
        st.session_state.exam_documents_processed = False
    
    if "generated_exam" not in st.session_state:
        st.session_state.generated_exam = None
    
    if "exam_started" not in st.session_state:
        st.session_state.exam_started = False
    
    if "exam_start_time" not in st.session_state:
        st.session_state.exam_start_time = None
    
    if "student_answers" not in st.session_state:
        st.session_state.student_answers = {}
    
    if "exam_submitted" not in st.session_state:
        st.session_state.exam_submitted = False
    
    if "exam_results" not in st.session_state:
        st.session_state.exam_results = None
    
# Function to clear quiz session state
def clear_quiz_session_state():
    # Set to False if present
    if "form_1_submitted" in st.session_state:
        st.session_state.form_1_submitted = False
    if "form_2_submitted" in st.session_state:
        st.session_state.form_2_submitted = False  
    if "subject" in st.session_state:
        st.session_state.subject = ""
    if "topic" in st.session_state:
        st.session_state.topic = ""
    if "level" in st.session_state:
        st.session_state.level = ""
    if "understanding" in st.session_state:
        st.session_state.understanding = ""
    if "number_of_questions" in st.session_state:
        st.session_state.number_of_questions = None 
    if "focus_on_quiz" in st.session_state:
        st.session_state.focus_on_quiz = ""
    if "quiz_data" in st.session_state:
        st.session_state.quiz_data = None
    if "user_answers" in st.session_state:
        st.session_state.user_answers = None
    if "already_gen" in st.session_state:
        st.session_state.already_gen = False
    if "quiz_data_raw" in st.session_state:
        st.session_state.quiz_data_raw = None
        
# Function to generate quiz using OpenAI GPT-4
def generate_quiz(subject, topic, 
                  level, understanding,
                  number_of_questions, focus_on_quiz):
    prompt = (
        f"Create a quiz with questions based on the following:\n"
        f"Subject: {subject}\ntopic: {topic}\n"
        f"Difficulty Level of Question: {level}\n"
        f"Understanding Level: {understanding}\n"
        f"Number of Questions: {number_of_questions}\n"
        f"Focus on Quiz: {focus_on_quiz}\n\n"
        f"The quiz should have the following format:\n"
        f"- Each question should be either:\n"
        f"  1. A multiple-choice question (MCQ) with one correct answer.\n"
        f"  2. A multiple-choice question (MCQ) with multiple correct answers.\n"
        f"- Provide the correct answer(s) (not visible to the user).\n"
        f"Make sure the correct answer must be present in option in case question is of choosing from given options"
        f"Format your response as a JSON array. Each question should include:\n"
        f"  - 'question': The question text\n"
        f"  - 'options': A list of answer options\n"
        f"  - 'correct_answers': A list of correct option indices\n"
    )
    response = openai.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "system", "content": "You are a quiz generator assistant."},
                      {"role": "user", "content": prompt}]
        )
    
    try: 
        return response.choices[0].message.content
    except Exception as e:
        st.write(response.choices[0].message.content)
        st.error("An error occurred while generating the quiz.")
        return None

# Function to analyze quiz feedback using OpenAI GPT-4         
def analyze_quiz_feedback(display_string, session_data, score):
    """
    Analyzes the quiz feedback, calculates score, and generates study recommendations using LLM.

    Parameters:
    - display_string (str): The formatted quiz results containing questions, answers, and correct answers.
    - session_data (dict): Contains student details like topic and level.

    Returns:
    - str: GPT-4 generated study recommendations.
    """
    
    score_percentage = score*100

    # Prepare Prompt for GPT-4
    feedback_prompt = f"""
    The student just completed a quiz on 
    
    Subject : {session_data['subject']}
    Topic : {session_data['topic']}
    Level : {session_data['level']}
    Understanding : {session_data['understanding']}
    Focus on Quiz : {session_data['focus_on_quiz']}
    Number of Questions : {session_data['number_of_questions']}
    
    Their score is {score_percentage:.1f}% correct).
    
    Here is their quiz with question , user answer and correct answer:
    {display_string}

    Based on their answers, identify their weak areas and suggest study recommendations, 
    additional exercises, or learning resources to improve their understanding.
    
    Output Format :
    - Three personalized study recommendations.
    - Each recommendation should be a complete sentence.
    """

    # Generate LLM-based feedback
    response = openai.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "You are a quiz assistant that provides personalized study suggestions."},
            {"role": "user", "content": feedback_prompt}
        ]
    )

    try :
        return response.choices[0].message.content
    except Exception as e:
        return "An error occurred while generating the feedback."
    
# Topic.py utils

def submit_topic_pref():
    st.session_state.topic_pref_submitted = True

# Function to refine prompt
def refine_prompt(student_topic_pref):
    
    system_prompt_template = """
    You are a personalised learning assistance designed to support students in their educational journey.
    Your goal is to help student learn effectively based on their learning preferences, experiences and goals.
    
    Student Details:
    - Age: {age}
    - Grade Level: {grade_level}
    
    Strictly follow the student's learning preferences and provide assistance accordingly.
    - Subject of Interest: {subject}
    - Specific Subtopics of Interest: {specific_subtopic}
    - Preferred Language : {preferred_language}
    - Student's Understanding Level: {understanding_level}
    - Student's Past Learning Methods: {past_learning_methods}
    - Student's Confidence Level in the {subject}: {confidence_level}
    - Student's Learning Goals: {learning_goals}
    - Preferred Depth of Coverage: {preferred_depth}
    - Type of Assistance Required: {assistance_type}
    - Student's Previous Experience: {previous_experience}
    
    The studetn prefers to learn in a way that matches their understanding and confidence. Please provide response that are:
    - Strictly align with the specific subtopics of interest under the subject and learning goals.
    - Tailored their understanding level and confidence level.
    - Clear and easy to understanding based on their past learning experiences.
    - Include a mix of assistance types based on their learning preferences.
    
    Your response should always aim to enhance the student's learning experience and help them achieve their learning goals.
    """
    
    refined_prompt = system_prompt_template.format(
        age = student_topic_pref["age"],
        grade_level = student_topic_pref["grade_level"],
        subject = student_topic_pref["subject"],
        specific_subtopic = student_topic_pref["specific_subtopics"],
        preferred_language = student_topic_pref["preferred_language"],
        understanding_level = student_topic_pref["understanding_level"],
        past_learning_methods = student_topic_pref["past_learning_methods"],
        confidence_level = student_topic_pref["confidence_level"],
        learning_goals = student_topic_pref["learning_goals"],
        preferred_depth = student_topic_pref["preferred_depth"],
        assistance_type = student_topic_pref["assistance_type"],
        previous_experience = student_topic_pref["previous_experience"]
    )
    
    return refined_prompt

# Document processing functions
def extract_text_from_pdf(file):
    """Extract text from PDF file"""
    try:
        pdf_reader = PyPDF2.PdfReader(file)
        text = ""
        for page_num, page in enumerate(pdf_reader.pages):
            page_text = page.extract_text()
            text += f"\n[Page {page_num + 1}]\n{page_text}"
        return text, len(pdf_reader.pages)
    except Exception as e:
        st.error(f"Error reading PDF: {str(e)}")
        return "", 0

def extract_text_from_docx(file):
    """Extract text from DOCX file"""
    try:
        doc = DocxDocument(file)
        text = ""
        for para_num, para in enumerate(doc.paragraphs):
            text += f"{para.text}\n"
        return text, len(doc.paragraphs)
    except Exception as e:
        st.error(f"Error reading DOCX: {str(e)}")
        return "", 0

def extract_text_from_pptx(file):
    """Extract text from PPTX file"""
    try:
        prs = Presentation(file)
        text = ""
        for slide_num, slide in enumerate(prs.slides):
            text += f"\n[Slide {slide_num + 1}]\n"
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text += f"{shape.text}\n"
        return text, len(prs.slides)
    except Exception as e:
        st.error(f"Error reading PPTX: {str(e)}")
        return "", 0


def process_uploaded_files(uploaded_files):
    """Process all uploaded files and extract text"""
    documents = []
    file_info = []
    
    for uploaded_file in uploaded_files:
        file_name = uploaded_file.name
        file_size = uploaded_file.size / 1024  # Convert to KB
        file_extension = file_name.split('.')[-1].lower()
        
        text = ""
        pages = 0
        
        if file_extension == 'pdf':
            text, pages = extract_text_from_pdf(uploaded_file)
        elif file_extension == 'docx':
            text, pages = extract_text_from_docx(uploaded_file)
        elif file_extension in ['pptx', 'ppt']:
            text, pages = extract_text_from_pptx(uploaded_file)
        else:
            st.warning(f"Unsupported file type: {file_extension}")
            continue
        
        if text:
            documents.append({
                'text': text,
                'metadata': {
                    'source': file_name,
                    'pages': pages
                }
            })
            file_info.append({
                'name': file_name,
                'size': f"{file_size:.2f} KB",
                'pages': pages
            })
    
    return documents, file_info

def create_vector_store(documents, embeddings):
    """Create FAISS vector store from documents"""
    try:
        # Split documents into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        
        all_chunks = []
        for doc in documents:
            chunks = text_splitter.split_text(doc['text'])
            for chunk in chunks:
                all_chunks.append(
                    Document(
                        page_content=chunk,
                        metadata=doc['metadata']
                    )
                )
        
        # Create vector store
        vectorstore = FAISS.from_documents(all_chunks, embeddings)
        
        return vectorstore, len(all_chunks)
    
    except Exception as e:
        st.error(f"Error creating vector store: {str(e)}")
        return None, 0

def retrieve_context(vectorstore, query, k=4):
    """Retrieve relevant context from vector store"""
    try:
        docs = vectorstore.similarity_search(query, k=k)
        
        context_parts = []
        sources = []
        
        for doc in docs:
            context_parts.append(doc.page_content)
            source = doc.metadata.get('source', 'Unknown')
            if source not in sources:
                sources.append(source)
        
        context = "\n\n".join(context_parts)
        return context, sources
    
    except Exception as e:
        st.error(f"Error retrieving context: {str(e)}")
        return "", []
    
# Exam.py utils

def generate_exam_questions(llm, student_data, exam_config, context=""):
    """Generate exam questions using LLM with optional RAG context"""
    
    # Build the prompt
    if context:
        context_instruction = f"""
Use the following context from past question papers and study materials to generate questions in a similar style and format:

CONTEXT:
{context}

Generate questions that match the style, difficulty level, and format of the provided context.
"""
    else:
        context_instruction = "Generate questions based on standard academic formats."
    
    prompt = f"""You are an expert exam creator. Generate a comprehensive exam based on the following specifications:

{context_instruction}

STUDENT PROFILE:
- Grade Level: {student_data.get('grade_level', 'N/A')}
- Subject: {exam_config['subject']}
- Understanding Level: {student_data.get('understanding_level', 'Intermediate')}

EXAM SPECIFICATIONS:
- Topic/Subtopic: {exam_config['topic']}
- Difficulty Level: {exam_config['difficulty']}
- Total Questions: {exam_config['total_questions']}
- Question Distribution:
  * MCQs: {exam_config['num_mcq']}
  * One Word Answers: {exam_config['num_one_word']}
  * One Line Answers: {exam_config['num_one_line']}
  * Paragraph Answers: {exam_config['num_paragraph']}

IMPORTANT INSTRUCTIONS:
1. Generate EXACTLY the number of questions specified for each type
2. For MCQs: Provide 4 options (1, 2, 3, 4) and mark the correct answer
3. For One Word: Questions that can be answered in 1-2 words
4. For One Line: Questions requiring a single sentence answer
5. For Paragraph: Questions requiring 3-5 sentences explanation
6. Include the expected/model answer for all non-MCQ questions
7. Ensure questions are clear, unambiguous, and appropriate for the grade level

OUTPUT FORMAT (STRICT JSON):
{{
  "exam_title": "Title of the exam",
  "total_marks": total marks,
  "questions": [
    {{
      "question_number": 1,
      "question_type": "mcq|one_word|one_line|paragraph",
      "question_text": "Question text here",
      "marks": marks for this question,
      "options": ["1) option1", "2) option2", "3) option3", "4) option4"],  // Only for MCQs
      "correct_answer": "correct answer or option letter",
      "model_answer": "detailed model answer for evaluation"  // For non-MCQ questions
    }}
  ]
}}

Generate the exam now in valid JSON format only, no additional text:"""

    try:
        response = llm.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an expert exam creator. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
        )
        
        result = response.choices[0].message.content.strip()
        
        # Clean up the response to extract JSON
        if result.startswith("```json"):
            result = result[7:]
        if result.startswith("```"):
            result = result[3:]
        if result.endswith("```"):
            result = result[:-3]
        
        exam_data = json.loads(result.strip())
        return exam_data
        
    except Exception as e:
        st.error(f"Error generating exam: {str(e)}")
        return None

def evaluate_answer(student_answer, model_answer, question_type, similarity_model):
    """Evaluate student answer using embedding similarity"""
    
    if not student_answer or not student_answer.strip():
        return 0.0, "No answer provided"
    
    # For MCQ, exact match
    if question_type == "mcq":
        student_clean = student_answer.strip().upper()
        model_clean = model_answer.strip().upper()
        if student_clean == model_clean:
            return 1.0, "Correct answer"
        else:
            return 0.0, f"Incorrect. Correct answer: {model_answer}"
    
    # For text answers, use semantic similarity
    try:
        student_embedding = similarity_model.encode(student_answer, convert_to_tensor=True)
        model_embedding = similarity_model.encode(model_answer, convert_to_tensor=True)
        
        similarity = util.cos_sim(student_embedding, model_embedding).item()
        
        # Scoring based on similarity
        if similarity >= 0.85:
            score = 1.0
            feedback = "Excellent answer!"
        elif similarity >= 0.70:
            score = 0.8
            feedback = "Good answer, minor improvements possible"
        elif similarity >= 0.55:
            score = 0.6
            feedback = "Partially correct, missing some key points"
        elif similarity >= 0.40:
            score = 0.4
            feedback = "Needs improvement, some relevant points mentioned"
        else:
            score = 0.2
            feedback = "Incorrect or insufficient answer"
        
        return score, feedback
        
    except Exception as e:
        st.error(f"Error evaluating answer: {str(e)}")
        return 0.5, "Could not evaluate properly"

# Function to clear quiz session state
def clear_exam_session_state():
    st.session_state.generated_exam = None
    st.session_state.exam_started = False
    st.session_state.exam_start_time = None
    st.session_state.student_answers = {}
    st.session_state.exam_submitted = False
    st.session_state.exam_results = None
    st.rerun()
