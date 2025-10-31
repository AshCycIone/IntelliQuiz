from pymongo import MongoClient, errors
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi

# MongoDB connection details
DB_NAME = "ai_tutoring"
COLLECTION_NAME = "student_data"

# Create a new client and connect to the server
uri = "mongodb+srv://chauhananiket217:ai_quiz@cluster0.w5pov.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
client = MongoClient(uri, server_api=ServerApi('1'))

# Create db object
db = client[DB_NAME]
student_collection = db[COLLECTION_NAME]

# Function to insert data and ensure uniqueness in email
def initalize_general_db():
    try:
        # Create a unique index on email field
        student_collection.create_index("email",unique=True)
        print("Index created successfully")
    except Exception as e:
        print("Error creating index: ", e)   

# Save student data
def save_student_data(data):
    try:
        student_collection.insert_one(data)
        return True,"Data saved successfully"
    except errors.DuplicateKeyError:
        return False,"Email already exists"
    except Exception as e:
        print("Error saving data: ", e)
        return False,"Error saving data"
    
# Update data
def update_student_data(email, data):
    try:
        query = {"email": email}
        newvalues =  {"$set": data}
        student_collection.update_one(query, newvalues)
        return True,"Data updated successfully"
    except Exception as e:
        print("Error updating data: ", e)
        return False,"Error updating data"
    
# Fetch All student data
def fetch_all_student_data():
    try:
        # Extract all the data except the _id field 
        students = list(student_collection.find({}, {"_id": 0}))
        return True,students
    except Exception as e:
        print("Error fetching data: ", e)
        return False,[]
    
# Fetch student data by email
def fetch_student_data(email):
    try : 
        student = student_collection.find_one({"email": email}, {"_id": 0})
        return True,student
    except Exception as e:
        print("Error fetching data: ", e)
        return False,{}
