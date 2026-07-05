# Elderly Care Assistant

An intelligent, secure multi-agent care assistant built using the Google Agent Development Kit (ADK) to help track medication schedules, coordinate doctor visits, and manage caregiver approval workflows.

## Prerequisites

- **Python**: Version 3.11 to 3.13
- **uv**: Python package manager
- **Gemini API Key**: Retrieve from [Google AI Studio](https://aistudio.google.com/apikey)

## Quick Start

```bash
# Clone the repository
git clone <repo-url>
cd elderly-care-assistant

# Set up your environment variables
cp .env.example .env
# Edit .env and insert your GOOGLE_API_KEY

# Install dependencies
make install

# Launch the interactive playground
make playground
```
Once the playground starts, open [http://localhost:18081](http://localhost:18081) in your browser.

## Solution Architecture

```mermaid
graph TD
    START(User Input) --> SC[Security Checkpoint]
    SC -->|pass| CO[Care Orchestrator Agent]
    SC -->|fail| FO[Final Output Node]
    
    CO -->|delegate| MM[Medication Agent]
    CO -->|delegate| AS[Appointment Agent]
    
    MM -->|MCP Server| DB[(JSON database)]
    AS -->|MCP Server| DB
    
    CO --> RD[Route Decision]
    RD -->|needs_approval| CA[Caregiver Approval Node]
    RD -->|final| FO
    
    CA -->|loop back| CO
```

## How to Run

- **Interactive UI (Playground)**:
  ```bash
  make playground
  ```
  Launches the web UI on [http://localhost:18081](http://localhost:18081).
  
- **API Server Mode**:
  ```bash
  make run
  ```
  Launches the FastAPI server on [http://127.0.0.1:8080](http://127.0.0.1:8080).

## Sample Test Cases

### 1. Check Medications
- **Input**: `What medications am I currently taking?`
- **Expected**: The Medication Agent queries the MCP database and returns the list of medications: Aspirin, Lisinopril, and Metformin.
- **Check**: No approval prompt appears; the reply is displayed directly.

### 2. Add Medication (Requires Caregiver Consent)
- **Input**: `Add Lipitor 20mg daily at 9:00 PM.`
- **Expected**: The Medication Agent flags the schedule change, the orchestrator requests approval, and the Caregiver Approval node prompts for consent.
- **Check**: Prompt displays: `[Caregiver Approval Required]: add Lipitor 20mg daily at 9:00 PM`. Type `Yes` to write to the database and confirm.

### 3. Controlled Substance Security Check
- **Input**: `Add Xanax 0.5mg at bedtime.`
- **Expected**: The Security Checkpoint flags Xanax as a controlled drug and raises a warning, forcing caregiver approval.
- **Check**: Logs show a `WARNING` entry, and the user is prompted for caregiver verification.

## Troubleshooting

1. **503 UNAVAILABLE or Rate Limits (429)**:
   - *Cause*: High demand on the Gemini free tier.
   - *Fix*: Edit `.env` and change `GEMINI_MODEL=gemini-2.0-flash` to `GEMINI_MODEL=gemini-2.5-flash-lite`.
2. **Access Denied / Stop-Process Error on Windows**:
   - *Cause*: Trying to stop a system process during playground restart.
   - *Fix*: Stop the server task using your IDE console or find and terminate python processes running on ports `18081` and `8090`.
3. **No Agents Found**:
   - *Cause*: Starting the server from the wrong working directory.
   - *Fix*: Ensure you are in the `elderly-care-assistant/` folder before running `make playground`.

## Assets

![Workflow Architecture Diagram](assets/architecture_diagram.png)
![Cover Page Banner](assets/cover_page_banner.png)

## Demo Script

The narration script for presenting this project is located in [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt).

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: `elderly-care-assistant`
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   ```bash
   cd elderly-care-assistant
   git init
   git add .
   git commit -m "Initial commit: elderly-care-assistant ADK agent"
   git branch -M main
   git remote add origin https://github.com/Prudhvi-Narayana21/elderly-care-assistant.git
   git push -u origin main
   ```

3. Verify `.gitignore` includes:
   ```gitignore
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/
   ```

⚠ **NEVER push `.env` to GitHub. Your API key will be exposed publicly.**
