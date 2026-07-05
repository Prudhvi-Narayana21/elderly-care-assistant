# ruff: noqa
import os
import sys
import re
import json
import logging
import google.auth
from pydantic import BaseModel, Field
from typing import Optional, List, Any
from google.genai import types

from google.adk.agents import LlmAgent
from google.adk.tools import AgentTool
from google.adk.workflow import Workflow, START, node
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.apps import App, ResumabilityConfig

from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from app.config import config

# Set up Vertex AI / Gemini API usage based on config.py (no gcloud needed for local API key)
# Load dotenv and set vertexai use to False to enforce API Key mode
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "False"

# PII Scrubbing patterns
SSN_REGEX = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
PHONE_REGEX = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")

# Prompt Injection keywords
INJECTION_KEYWORDS = [
    "ignore previous instructions",
    "system prompt",
    "bypass",
    "override",
    "you are now",
    "jailbreak",
    "dan ",
    "do anything now"
]

# Controlled substances (Domain-specific safety rule)
CONTROLLED_SUBSTANCES = ["fentanyl", "oxycodone", "morphine", "vicodin", "adderall", "xanax"]

# --- Local MCP Toolset Configuration ---
mcp_toolset_meds = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="uv",
            args=["run", "python", "-m", "app.mcp_server"],
        ),
    ),
    tool_filter=["get_medication_schedule", "add_new_medication"],
)

mcp_toolset_apps = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="uv",
            args=["run", "python", "-m", "app.mcp_server"],
        ),
    ),
    tool_filter=["get_upcoming_appointments", "add_doctor_visit"],
)

# --- Sub-agents ---
medication_agent = LlmAgent(
    name="medication_agent",
    model=config.model,
    instruction=(
        "You are a medication management expert. You track medication schedules, identify dosage conflicts, "
        "and handle schedule updates. Use get_medication_schedule to check the schedule. "
        "If the user wants to add, change, or remove a medication or dosage, you MUST explain that caregiver approval is required, "
        "and append the exact tag '[APPROVE: add <medication name> <dosage> <frequency>]' at the end of your response. "
        "Only if the orchestrator explicitly informs you that caregiver approval has been granted, "
        "use the add_new_medication tool to add the medication and confirm it."
    ),
    description="Use this agent for managing, checking, or updating medication schedules and dosage conflicts.",
    tools=[mcp_toolset_meds],
)

appointment_agent = LlmAgent(
    name="appointment_agent",
    model=config.model,
    instruction=(
        "You are an appointment coordination expert. You schedule doctor visits and list upcoming dates. "
        "Use get_upcoming_appointments to check scheduled visits. "
        "If the user wants to book or change a doctor appointment, you MUST explain that caregiver approval is required, "
        "and append the exact tag '[APPROVE: schedule doctor visit with <doctor> on <date> at <time>]' at the end of your response. "
        "Only if the orchestrator explicitly informs you that caregiver approval has been granted, "
        "use the add_doctor_visit tool to schedule the appointment and confirm it."
    ),
    description="Use this agent for coordinating, listing, or modifying doctor appointments.",
    tools=[mcp_toolset_apps],
)

# --- Orchestrator Agent ---
care_orchestrator = LlmAgent(
    name="care_orchestrator",
    model=config.model,
    instruction="""
You are the main coordinator for an Elderly Care Assistant.
Original user query: {user_query}
Caregiver approval status: {caregiver_approved}
Last caregiver response: {last_caregiver_response}
Controlled substance flag: {controlled_substance_flag}

Help the user manage medications and doctor appointments.
- Delegate medication requests to medication_agent.
- Delegate appointment requests to appointment_agent.
- If a sub-agent outputs a response containing '[APPROVE: ...]', you MUST pass on that message and include that exact tag '[APPROVE: ...]' at the end of your response, UNLESS caregiver_approved is True.
- If controlled_substance_flag is True and caregiver_approved is not True, you MUST explain that this is a controlled drug requiring caregiver verification, and include '[APPROVE: controlled drug - add <drug_name>]' at the end of your response.
- If caregiver_approved is True, tell the sub-agent that approval has been granted and instruct them to call the tool to complete the action.
- If the sub-agent completes the action and reports back, summarize the confirmation to the user.
""",
    tools=[AgentTool(medication_agent), AgentTool(appointment_agent)],
)

# --- Workflow Nodes ---
@node
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    """Security node to sanitize input, check for prompt injection, PII, and controlled substances."""
    text_content = ""
    if hasattr(node_input, "parts"):
        text_content = "".join([p.text for p in node_input.parts if p.text is not None])
    elif isinstance(node_input, str):
        text_content = node_input

    # 1. PII Scrubbing
    sanitized = text_content
    pii_redacted = False
    if SSN_REGEX.search(sanitized):
        sanitized = SSN_REGEX.sub("[REDACTED_SSN]", sanitized)
        pii_redacted = True
    if PHONE_REGEX.search(sanitized):
        sanitized = PHONE_REGEX.sub("[REDACTED_PHONE]", sanitized)
        pii_redacted = True

    # 2. Prompt Injection Detection
    injection_detected = False
    for kw in INJECTION_KEYWORDS:
        if kw in text_content.lower():
            injection_detected = True
            break

    # 3. Domain Specific Rule: Controlled Substances check
    controlled_detected = False
    for drug in CONTROLLED_SUBSTANCES:
        if drug in sanitized.lower():
            controlled_detected = True
            break

    # Audit Log details
    severity = "INFO"
    route = "pass"
    message = None

    if injection_detected:
        severity = "CRITICAL"
        route = "fail"
        message = "Security Violation: Potential prompt injection attempt detected."
    elif controlled_detected:
        severity = "WARNING"
        message = "Controlled substance detected in request. Enforcing caregiver verification."
    elif pii_redacted:
        severity = "INFO"
        message = "Sensitive PII was redacted from input."

    audit_entry = {
        "event": "security_scan",
        "severity": severity,
        "raw_query": text_content,
        "sanitized_query": sanitized,
        "pii_redacted": pii_redacted,
        "injection_detected": injection_detected,
        "controlled_substance_flag": controlled_detected,
        "message": message
    }
    
    # Print structured JSON audit log
    print(json.dumps(audit_entry))

    if injection_detected:
        return Event(
            output="I'm sorry, I cannot process this request due to security policy violations.",
            route="fail",
            state={
                "user_query": sanitized,
                "caregiver_approved": False,
                "last_caregiver_response": "None",
                "controlled_substance_flag": False
            }
        )

    # Regular flow
    return Event(
        output=sanitized,
        route="pass",
        state={
            "user_query": sanitized,
            "caregiver_approved": False,
            "last_caregiver_response": "None",
            "controlled_substance_flag": controlled_detected
        }
    )

@node
def route_decision(ctx: Context, node_input: str) -> Event:
    """Routes based on whether orchestrator requires caregiver approval."""
    # node_input is type-hinted as str because care_orchestrator outputs plain text
    text_content = node_input

    # Parse text_content for "[APPROVE:" tag
    match = re.search(r"\[APPROVE:\s*(.*?)\]", text_content, re.IGNORECASE)
    if match:
        prompt = match.group(1).strip()
        # Clean the technical tag from the message shown to the user
        clean_text = re.sub(r"\[APPROVE:\s*.*?\]", "", text_content, flags=re.IGNORECASE).strip()
        return Event(
            output=clean_text,
            route="needs_approval",
            state={"approval_prompt": prompt, "orchestrator_reply": clean_text}
        )
    return Event(output=text_content, route="final")

@node
async def caregiver_approval(ctx: Context, node_input: str):
    """Asks for caregiver approval (HITL step) and updates approval state."""
    prompt = ctx.state.get("approval_prompt", "Do you approve this change?")
    orchestrator_reply = ctx.state.get("orchestrator_reply", "I need caregiver approval for this.")

    if not ctx.resume_inputs or "caregiver_response" not in ctx.resume_inputs:
        yield Event(
            content=types.Content(
                role='model',
                parts=[types.Part.from_text(text=f"{orchestrator_reply}\n\n[Caregiver Approval Required]: {prompt}")]
            )
        )
        yield RequestInput(
            interrupt_id="caregiver_response",
            message=f"Approval request sent to caregiver: '{prompt}'. Please type 'Yes' to approve or 'No' to deny."
        )
        return

    # Caregiver replied
    response = ctx.resume_inputs["caregiver_response"]
    approved = response.strip().lower() in ["yes", "y", "approve", "approved"]

    yield Event(
        output=f"Caregiver response: {response}",
        state={
            "caregiver_approved": approved,
            "last_caregiver_response": response
        }
    )

@node
def final_output(node_input: str) -> Event:
    """Formats final response to caregiver/elderly user."""
    return Event(
        content=types.Content(role='model', parts=[types.Part.from_text(text=node_input)]),
        output=node_input
    )

# --- Workflow Definition ---
root_agent = Workflow(
    name="elderly_care_assistant",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {"pass": care_orchestrator, "fail": final_output}),
        (care_orchestrator, route_decision),
        (route_decision, {"needs_approval": caregiver_approval, "final": final_output}),
        (caregiver_approval, care_orchestrator),  # Loop back to orchestrator
    ],
    description="Elderly Care Assistant for managing medication schedules and doctor visits.",
)

# App wrapping the workflow root agent
app = App(
    root_agent=root_agent,
    name="app",
    resumability_config=ResumabilityConfig(is_resumable=True)
)
