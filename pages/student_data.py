# Import libraries
import streamlit as st
from database.user_general import *
from utils import *
from pages.page_utils import *
import pandas as pd
from navigation import make_sidebar
from time import sleep
import warnings
import os

warnings.filterwarnings("ignore")

# Initialise the database
initalize_general_db()

# Create sidebar
make_sidebar()

# Load custom CSS
local_css("style/style.css")

# st.write(st.session_state)

name=""
email=""

# Extract name and user email 
if 'user_name' not in st.session_state or "user_email" not in st.session_state:
    st.error("Please enter your name and email.")
    st.stop()
else:
    name = st.session_state.user_name
    email = st.session_state.user_email
    
    if not name or not email:
        st.error("Please enter your name and email.")
        st.stop()
    
if name and email:
    
    # Streamlit Dashboard
    st.title("Preferences Dashboard")
    st.markdown("<hr/>", unsafe_allow_html=True)

    # Horizontal tabs : View data , Save data and update data    
    tabs = st.tabs(["View Data","Save Data","Update Data"])
    
    with tabs[0]:
        student_data_status,student_data = fetch_student_data(email)
        if student_data_status:
            st.table(student_data)
            
    with tabs[1]:
        st.subheader("Save Preference")
        
        # Form will take 4 values : age, grade_level, preferred_language and subjects.
        with st.form("save_student_data"):
            col1, col2 = st.columns([1, 1])
            with col1:
                age = st.number_input("Age",min_value=5,max_value=100,step=1)
                grade_level = st.selectbox("Grade Level",["Elementary","Middle School","High School"])
            with col2:
                preferred_language = st.text_input("Preferred Language")
                subjects = st.text_input("List of Subjects(Comma- separated)")
            
            # Generate dynamic fields based on subjects
            if age and grade_level and preferred_language and subjects:
                subject_list = [s.strip() for s in subjects.split(',')]
                subject_data = create_subjects_specific_fields(subject_list)
                    
                st.write(subject_data)
            save_data = st.form_submit_button("Save Data",help="Save your preferences")
            
            if save_data:
                if subjects:
                    validate_status,error_msg = validate_subject_data(subject_data)
                    if validate_status == False:
                        st.markdown(f"<p style='color:red;'>{error_msg}</p>",unsafe_allow_html=True)
                    else:
                        data = {
                            "name":name,
                            "email":email,
                            "age":age,
                            "grade_level":grade_level,
                            "preferred_language":preferred_language,
                            "subjects":subjects,
                            "subject_details":subject_data
                        }
                        save_status,save_msg = save_student_data(data)
                        if save_status:
                            st.success(save_msg)
                        else:
                            st.error(save_msg)
                            
    with tabs[2]:
        st.subheader("Update Preference")
        
        # Fetch existing student data
        student_data_status,student_data = fetch_student_data(email)
        
        if student_data_status:
            
            if student_data:
                with st.form("update_student_data"):
                    
                    # Get the new data to update
                    subject_data = create_subjects_specific_fields_update(student_data)
                    
                    # Prepare the data to be update in mongo db
                    update_student_data_dict = {
                        "subject_details":subject_data
                    }
                    
                    update_data = st.form_submit_button("Update Data",help="Update your preferences")
                    
                    if update_data:
                        
                        # Perform the update in mongo db
                        update_status,update_msg = update_student_data(email,update_student_data_dict)
                        
                        if update_status:
                            st.success(update_msg)
                            sleep(5)
                            st.rerun()
                        else:
                            st.error(update_msg)
            else:
                st.error(f"No student data found for email: {email}")
                st.stop()
                sleep(0.5)
                        
        elif student_data_status == False:
            st.error("Error fetching student data")
            st.stop()
            sleep(0.5)
        
        