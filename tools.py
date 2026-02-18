from typing import Any, Dict
import pandas as pd
from pathlib import Path
from storage import get_file_metadata
from errors import ToolExecutionError


def analyze_csv(arguments: Dict[str, Any]) -> Dict[str, Any]:
    file_id = arguments.get("file_id")
    if not file_id:
        raise ToolExecutionError("file_id is required")

    meta = get_file_metadata(file_id)
    if not meta:
        raise ToolExecutionError("File not found")

    path = Path(meta["path"])

    try:
        df = pd.read_csv(path)
    except Exception as e:
        raise ToolExecutionError(f"Failed to read CSV: {e}")

    summary = {
        "columns": list(df.columns),
        "row_count": len(df),
    }

    return summary


INTERNAL_TOOLS = {
    "analyze_csv": analyze_csv,
}