import json
import os
from typing import Any
import logging

logger = logging.getLogger(__name__)


def read_data(file_path: str) -> Any:
    """Read data from a JSON file. Returns empty dict/list if file doesn't exist."""
    if not os.path.exists(file_path):
        # Infer default: if filename suggests a list, return [], else {}
        list_files = ["tasks", "schedule", "expenses", "resumes"]
        base = os.path.splitext(os.path.basename(file_path))[0]
        return [] if base in list_files else {}
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        logger.error(f"Error reading {file_path}: {e}")
        return {}


def write_data(file_path: str, data: Any) -> bool:
    """Write data to a JSON file. Creates file if it doesn't exist."""
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        return True
    except OSError as e:
        logger.error(f"Error writing {file_path}: {e}")
        return False


def append_item(file_path: str, item: Any) -> bool:
    """Append a single item to a JSON array file."""
    data = read_data(file_path)
    if not isinstance(data, list):
        data = []
    data.append(item)
    return write_data(file_path, data)


def update_item(file_path: str, key: str, match_value: Any, updates: dict) -> bool:
    """Update the first item in a JSON array where item[key] == match_value."""
    data = read_data(file_path)
    if not isinstance(data, list):
        return False
    for item in data:
        if isinstance(item, dict) and item.get(key) == match_value:
            item.update(updates)
            return write_data(file_path, data)
    return False


def delete_item(file_path: str, key: str, match_value: Any) -> bool:
    """Delete the first item in a JSON array where item[key] == match_value."""
    data = read_data(file_path)
    if not isinstance(data, list):
        return False
    original_len = len(data)
    data = [item for item in data if not (isinstance(item, dict) and item.get(key) == match_value)]
    if len(data) < original_len:
        return write_data(file_path, data)
    return False
