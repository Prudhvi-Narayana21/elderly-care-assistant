# Submission Writeup: Elderly Care Assistant

## Problem Statement
Caring for the elderly often involves managing complex medication schedules and coordinating frequent doctor visits. Elderly patients may experience memory lapses, leading to missed doses or accidental double-dosing, which can result in severe health complications. Furthermore, coordinate calendars and prescriptions manually is error-prone. Caregivers need a secure, automated way to track these events, with critical decisions (such as modifying prescriptions or appointments) requiring their explicit approval to prevent dangerous mistakes.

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

## Concepts Used

- **ADK Workflow**: A graph-based deterministic routing engine implemented in [app/agent.py](file:///c:/Users/varan/OneDrive/Desktop/adk%20-%20worksspace/elderly-care-assistant/app/agent.py) to manage the session state and verify approvals.
- **LlmAgent**: Used to represent the intelligent sub-agents ([medication_agent](file:///c:/Users/varan/OneDrive/Desktop/adk%20-%20worksspace/elderly-care-assistant/app/agent.py#L61) and [appointment_agent](file:///c:/Users/varan/OneDrive/Desktop/adk%20-%20worksspace/elderly-care-assistant/app/agent.py#L77)) and the coordinator ([care_orchestrator](file:///c:/Users/varan/OneDrive/Desktop/adk%20-%20worksspace/elderly-care-assistant/app/agent.py#L93)).
- **AgentTool**: Used to expose specialized agents as tools to the orchestrator for delegation ([app/agent.py](file:///c:/Users/varan/OneDrive/Desktop/adk%20-%20worksspace/elderly-care-assistant/app/agent.py#L111)).
- **MCP Server**: Implemented in [app/mcp_server.py](file:///c:/Users/varan/OneDrive/Desktop/adk%20-%20worksspace/elderly-care-assistant/app/mcp_server.py) using `FastMCP` to decouple agent reasoning from data read/write logic.
- **Security Checkpoint**: A dedicated [security_checkpoint](file:///c:/Users/varan/OneDrive/Desktop/adk%20-%20worksspace/elderly-care-assistant/app/agent.py#L116) node that scrubs PII and intercepts prompt injections.
- **Agents CLI**: Utilized for scaffolding (`agents-cli scaffold create`), running evaluation, and local development.

## Security Design

1. **PII Redaction**: Regex scrubbing for Social Security Numbers and phone numbers protects patient privacy.
2. **Prompt Injection Detection**: Keyword filtering halts execution and routes to a fail node to prevent jailbreaking.
3. **Controlled Substance Rule**: Flagging restricted drugs like Xanax forces a caregiver approval flow regardless of standard permissions.
4. **Structured Audit Log**: Outputs a JSON audit trail for compliance tracking.

## MCP Server Design

Exposes the following tools on a local stdio connection:
- `get_medication_schedule`: Lists current medications.
- `add_new_medication`: Adds a new medication prescription.
- `get_upcoming_appointments`: Lists scheduled doctor appointments.
- `add_doctor_visit`: Books a doctor's appointment.

## Human-in-the-Loop (HITL) Flow

A `RequestInput` suspend-and-resume gate is placed in the [caregiver_approval](file:///c:/Users/varan/OneDrive/Desktop/adk%20-%20worksspace/elderly-care-assistant/app/agent.py#L236) node. Standard scheduling updates (adding medications or doctor visits) trigger a caregiver confirmation step, pausing the conversation until the caregiver responds with "Yes" or "No".

## Demo Walkthrough

- **Check Schedule**: Checks read-only data from the MCP server. No approval required.
- **Add Medication**: Patient requests adding `Lipitor`. The system identifies this update, triggers the caregiver approval prompt, and persists the medication once approved.
- **Controlled Substance**: Patient requests `Xanax`. The security node flags this controlled drug, requiring caregiver confirmation before writing to the database.

## Impact & Value Statement

The Elderly Care Assistant provides peace of mind to families. Caregivers remain in full control of medication schedules and appointments, reducing the risk of medical errors, while elderly patients can autonomously query their calendar or schedules using natural language.
