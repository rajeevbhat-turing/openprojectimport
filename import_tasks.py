import csv
import requests
import json
import os
import base64
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file (same directory as script)
script_dir = Path(__file__).parent
load_dotenv(script_dir / ".env")

# --- CONFIGURATION (from .env) ---
API_KEY = os.getenv("OPENPROJECT_API_KEY")
BASE_URL = os.getenv("OPENPROJECT_URL", "http://localhost:8080")
PROJECT_NAME = os.getenv("OPENPROJECT_PROJECT_NAME")
TYPE_ID = os.getenv("OPENPROJECT_TYPE_ID", "316")
STATUS_ID = os.getenv("OPENPROJECT_STATUS_ID", "631")
PRIORITY_ID = os.getenv("OPENPROJECT_PRIORITY_ID", "593")
# ---------------------------------

# Base64 encode the credentials for Basic auth
credentials = base64.b64encode(f"apikey:{API_KEY}".encode()).decode()

headers = {
    "Authorization": f"Basic {credentials}",
    "Content-Type": "application/json"
}

def get_project_id_by_name(project_name):
    """Fetch projects from API and find the one matching the name or identifier"""
    response = requests.get(f"{BASE_URL}/api/v3/projects", headers=headers)
    if response.status_code != 200:
        print(f"Failed to fetch projects: {response.text}")
        return None

    projects = response.json().get('_embedded', {}).get('elements', [])
    for project in projects:
        if project['name'].lower() == project_name.lower() or project['identifier'].lower() == project_name.lower():
            return project['id']

    print(f"Project '{project_name}' not found. Available projects:")
    for p in projects:
        print(f"  - {p['name']} (identifier: {p['identifier']})")
    return None

# Resolve project name to ID
PROJECT_ID = get_project_id_by_name(PROJECT_NAME)
if not PROJECT_ID:
    print("Exiting: No valid project found.")
    exit(1)

print(f"[DEBUG] Using project: {PROJECT_NAME} (ID: {PROJECT_ID})")

def convert_date(date_str):
    """Convert MM/DD/YYYY to YYYY-MM-DD format"""
    if not date_str or not date_str.strip():
        return None
    try:
        from datetime import datetime
        dt = datetime.strptime(date_str.strip(), "%m/%d/%Y")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return None

def import_tasks(file_path):
    with open(file_path, mode='r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            payload = {
                "subject": row['Subject'],
                "_links": {
                    "project": {"href": f"/api/v3/projects/{PROJECT_ID}"},
                    "type": {"href": f"/api/v3/types/{TYPE_ID}"},
                    "status": {"href": f"/api/v3/statuses/{STATUS_ID}"},
                    "priority": {"href": f"/api/v3/priorities/{PRIORITY_ID}"}
                }
            }

            # Only add dates if they exist and are valid
            start_date = convert_date(row.get('Start date'))
            due_date = convert_date(row.get('Finish date'))
            if start_date:
                payload["startDate"] = start_date
            if due_date:
                payload["dueDate"] = due_date
            
            response = requests.post(f"{BASE_URL}/api/v3/work_packages", 
                                     headers=headers, 
                                     data=json.dumps(payload))
            
            if response.status_code == 201:
                print(f"✅ Created: {row['Subject']}")
            else:
                print(f"❌ Failed: {row['Subject']} - {response.text}")

if __name__ == "__main__":
    import_tasks('tasks.csv')