from pymongo import MongoClient
from datetime import datetime
import os
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Get MongoDB URI from environment variable
MONGODB_URI = os.getenv('MONGODB_URI')

if not MONGODB_URI:
    raise ValueError("No MongoDB URI found in environment variables")

try:
    # Initialize MongoDB client
    client = MongoClient(MONGODB_URI)
    
    # Test the connection
    client.admin.command('ping')
    print("Successfully connected to MongoDB!")
    
    # Get database and collection
    db = client['form_submissions']  # database name
    submissions = db['submissions']  # collection name

except Exception as e:
    logging.error(f"Error connecting to MongoDB: {e}")
    raise

def save_submission(form_data):
    """Save form submission to MongoDB"""
    try:
        form_data['timestamp'] = datetime.utcnow()
        result = submissions.insert_one(form_data)
        return result.inserted_id
    except Exception as e:
        logging.error(f"Error saving submission: {e}")
        raise

def get_all_submissions():
    """Retrieve all submissions from MongoDB"""
    try:
        return list(submissions.find({}, {'_id': False}))
    except Exception as e:
        logging.error(f"Error retrieving submissions: {e}")
        raise
