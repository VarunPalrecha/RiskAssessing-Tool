from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import json
from datetime import datetime
from typing import Dict, Any
from pydantic import BaseModel
from database import save_submission as db_save_submission, get_all_submissions

app = FastAPI(title="Dynamic Quiz Application")

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Configuration file path
CONFIG_FILE = "config.json"

def load_config():
    """Load configuration from JSON file"""
    try:
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="Configuration file not found")
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid JSON configuration")

def initialize_csv():
    """Initialize CSV file with headers if it doesn't exist"""
    if not os.path.exists(CSV_FILE):
        config = load_config()
        headers = ["Name", "Email", "Contact Number"]
        
        # Add question columns
        for field in config["fields"]:
            if field["type"] == "mcq":
                headers.append(field["question"])
        
        headers.extend(["Final Score", "Submission Timestamp"])
        
        with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(headers)

def save_submission(form_data: dict, answers: dict, total_score: int):
    """Save submission to MongoDB"""
    # Prepare submission document
    submission = {
        "name": form_data.get("name", ""),
        "email": form_data.get("email", ""),
        "contact_number": form_data.get("contact_number", ""),
        "answers": answers,
        "total_score": total_score,
        "question_results": [],
    }
    
    # Add detailed question results
    config = load_config()
    for field in config["fields"]:
        if field["type"] == "mcq":
            field_name = field["field_name"]
            selected_answer = answers.get(field_name, "")
            
            # Find the score for this answer
            score = 0
            for option in field["options"]:
                if option["text"] == selected_answer:
                    score = option["marks"]
                    break
                    
            submission["question_results"].append({
                "question": field["question"],
                "selected_answer": selected_answer,
                "score": score
            })
    
    # Save to MongoDB
    db_save_submission(submission)

@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    # Just load config to verify it exists
    load_config()

@app.get("/", response_class=HTMLResponse)
async def get_form(request: Request):
    """Serve the dynamic form"""
    config = load_config()
    return templates.TemplateResponse("form.html", {
        "request": request,
        "config": config
    })

@app.post("/submit")
async def submit_form(request: Request):
    """Handle form submission"""
    form_data = await request.form()
    config = load_config()
    
    # Extract form fields and answers
    form_fields = {}
    answers = {}
    total_score = 0
    question_results = []
    
    # Process form inputs and MCQs
    for field in config["fields"]:
        field_name = field["field_name"]
        
        if field["type"] == "form-input":
            form_fields[field_name] = form_data.get(field_name, "")
        
        elif field["type"] == "mcq":
            selected_answer = form_data.get(field_name, "")
            answers[field_name] = selected_answer
            
            # Calculate score for this question
            question_score = 0
            for option in field["options"]:
                if option["text"] == selected_answer:
                    question_score = option["marks"]
                    break
            
            total_score += question_score
            
            question_results.append({
                "question": field["question"],
                "selected_answer": selected_answer,
                "marks": question_score
            })
    
    # Save to MongoDB
    save_submission(form_fields, answers, total_score)
    
    # Return results
    return templates.TemplateResponse("results.html", {
        "request": request,
        "form_data": form_fields,
        "question_results": question_results,
        "total_score": total_score
    })

@app.get("/config")
async def get_config():
    """API endpoint to get configuration"""
    return load_config()

@app.get("/submissions", response_class=HTMLResponse)
async def view_submissions(request: Request):
    """View all form submissions"""
    submissions = get_all_submissions()
    return templates.TemplateResponse("submissions.html", {
        "request": request,
        "submissions": submissions
    })

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)