import os
import sys
from mcp.server.fastmcp import FastMCP

# Ensure the root of the project is in the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import get_medications, add_medication, get_appointments, add_appointment

mcp = FastMCP("elderly-care-mcp-server")

@mcp.tool()
def get_medication_schedule() -> list:
    """Retrieve the list of prescribed medications, their dosages, frequencies, and scheduled times.
    
    Returns:
        A list of dictionaries representing prescribed medications.
    """
    return get_medications()

@mcp.tool()
def add_new_medication(name: str, dosage: str, frequency: str, time: str) -> list:
    """Add a new prescribed medication to the medication list.
    
    Args:
        name: The name of the medication (e.g., 'Metformin').
        dosage: The dosage (e.g., '500mg').
        frequency: How often it should be taken (e.g., 'Daily', 'Twice daily').
        time: The specific time(s) to take it (e.g., '08:00 AM', '08:00 AM, 08:00 PM').
        
    Returns:
        The updated list of prescribed medications.
    """
    return add_medication(name, dosage, frequency, time)

@mcp.tool()
def get_upcoming_appointments() -> list:
    """Retrieve the list of scheduled doctor visits and care appointments.
    
    Returns:
        A list of dictionaries representing scheduled doctor appointments.
    """
    return get_appointments()

@mcp.tool()
def add_doctor_visit(doctor: str, date: str, time: str, purpose: str) -> list:
    """Schedule a new doctor visit or care appointment.
    
    Args:
        doctor: The doctor's name or clinic (e.g., 'Dr. Smith (Cardiologist)').
        date: The date of the visit in YYYY-MM-DD format.
        time: The time of the visit (e.g., '10:00 AM').
        purpose: The reason for the visit (e.g., 'Routine checkup').
        
    Returns:
        The updated list of scheduled doctor visits.
    """
    return add_appointment(doctor, date, time, purpose)

if __name__ == "__main__":
    mcp.run(transport="stdio")
