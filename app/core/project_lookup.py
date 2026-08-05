"""Lookup client name and job description by project number from app/data/ClientJobDesc.txt"""

import csv
from pathlib import Path


def get_project_info(project_number: str) -> dict | None:
    """
    Look up client name and job description by project number.

    Args:
        project_number: The project number to search for (e.g. "26229" or "19892-3")

    Returns:
        Dict with 'client_name' and 'description' keys if found, None otherwise
    """
    data_file = Path(__file__).parent.parent / "data" / "ClientJobDesc.txt"

    if not data_file.exists():
        return None

    try:
        # Tab-delimited file encoded in windows-1252 (contains en-dash and other special chars)
        with open(data_file, "r", encoding="windows-1252") as f:
            reader = csv.DictReader(f, delimiter="\t")
            for row in reader:
                if (
                    row
                    and row.get("Project Number", "").strip() == project_number.strip()
                ):
                    return {
                        "client_name": row.get("Client Name", "").strip().strip('"'),
                        "description": row.get("Description", "").strip().strip('"'),
                    }
    except Exception:
        pass
    return None
