# core/toolcall.py
"""
Tool call parsing and validation.
"""
import json
import re
from typing import Optional, Dict, Any
from core.logger import log


def try_parse_tool_call(text: str) -> Optional[Dict[str, Any]]:
    """
    Try to parse a tool call from LLM response.

    Expected format: {"tool":"<name>","args":{...}}
    Must be a single line JSON.

    Args:
        text: LLM response text

    Returns:
        Dict with 'tool' and 'args' keys if valid, None otherwise
    """
    text = text.strip()

    # Check if response looks like a tool call (starts with { and ends with })
    if not (text.startswith("{") and text.endswith("}")):
        return None

    try:
        # Try to parse JSON
        data = json.loads(text)

        # Validate structure
        if not isinstance(data, dict):
            return None

        if "tool" not in data or "args" not in data:
            return None

        if not isinstance(data["tool"], str):
            return None

        if not isinstance(data["args"], dict):
            return None

        log.info(f"Parsed tool call: {data['tool']} with args: {data['args']}")
        return data

    except json.JSONDecodeError as e:
        log.debug(f"Failed to parse tool call JSON: {e}")
        return None
    except Exception as e:
        log.warning(f"Unexpected error parsing tool call: {e}")
        return None


def extract_audio_marker(text: str) -> Optional[str]:
    """
    Extract text from AUDIO: marker if present.

    Format: AUDIO:text to speak

    Args:
        text: Response text

    Returns:
        Text to speak if marker found, None otherwise
    """
    if text.startswith("AUDIO:"):
        audio_text = text[6:].strip()
        log.info(f"Extracted audio marker: {audio_text[:50]}...")
        return audio_text
    return None
