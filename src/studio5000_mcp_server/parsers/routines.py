"""Routine parser for L5X projects — ladder NeutralText + ST code extraction."""

from __future__ import annotations

from typing import Any
from xml.etree.ElementTree import Element

from studio5000_mcp_server.l5x_parser import L5XProject, get_description

PROTECTED_NOTE = "Source-protected: the logic is encrypted in this export and cannot be read."


def is_encoded(el: Element, encoded_type: str) -> bool:
    """True if the element is the encrypted placeholder Studio 5000 writes for protected source."""
    return el.tag == "EncodedData" and el.get("EncodedType") == encoded_type


def _find_routines(project: L5XProject, program: str = "") -> list[tuple[str, Element]]:
    """Find routine elements, optionally filtered by program name.

    Returns list of (program_name, routine_element) tuples. Source-protected routines are
    included; they are exported as <EncodedData EncodedType="Routine"> instead of <Routine>.
    """
    results = []
    for prog in project.controller.findall("Programs/Program"):
        prog_name = prog.get("Name", "")
        if program and prog_name != program:
            continue
        for routine in prog.findall("Routines/*"):
            if routine.tag == "Routine" or is_encoded(routine, "Routine"):
                results.append((prog_name, routine))
    return results


def list_routines(
    project: L5XProject, program: str = ""
) -> list[dict[str, Any]]:
    """List routines with type and rung count."""
    results = []
    for prog_name, routine in _find_routines(project, program):
        rtype = routine.get("Type", "")
        rung_count = len(routine.findall("RLLContent/Rung")) if rtype == "RLL" else 0
        line_count = len(routine.findall("STContent/Line")) if rtype == "ST" else 0
        entry: dict[str, Any] = {
            "program": prog_name,
            "name": routine.get("Name", ""),
            "type": rtype,
            "description": get_description(routine),
        }
        if is_encoded(routine, "Routine"):
            entry["sourceProtected"] = True
            entry["note"] = PROTECTED_NOTE
        elif rtype == "RLL":
            entry["rungCount"] = rung_count
        elif rtype == "ST":
            entry["lineCount"] = line_count
        results.append(entry)
    return results


def get_routine(
    project: L5XProject, program: str, routine_name: str
) -> dict[str, Any] | None:
    """Get routine logic — NeutralText for ladder, raw code for ST."""
    for prog_name, routine in _find_routines(project, program):
        if routine.get("Name") != routine_name:
            continue
        rtype = routine.get("Type", "")
        result: dict[str, Any] = {
            "program": prog_name,
            "name": routine_name,
            "type": rtype,
            "description": get_description(routine),
        }
        if is_encoded(routine, "Routine"):
            result["sourceProtected"] = True
            result["note"] = PROTECTED_NOTE
        elif rtype == "RLL":
            result["rungs"] = _parse_rll(routine)
        elif rtype == "ST":
            result["code"] = _parse_st(routine)
        else:
            result["note"] = f"{rtype} detailed parsing not yet supported"
        return result
    return None


def _parse_rll(routine: Element) -> list[dict[str, Any]]:
    """Extract NeutralText + comments from ladder rungs."""
    rungs = []
    for rung in routine.findall("RLLContent/Rung"):
        entry: dict[str, Any] = {"number": int(rung.get("Number", "0"))}
        comment = _rung_comment(rung)
        if comment:
            entry["comment"] = comment
        text_el = rung.find("Text")
        entry["text"] = text_el.text.strip() if text_el is not None and text_el.text else ""
        rungs.append(entry)
    return rungs


def _rung_comment(rung: Element) -> str:
    """Get a rung comment from either the attribute or the child element form.

    Studio 5000 exports write rung comments as a <Comment><![CDATA[...]]></Comment>
    child element. Projects with multiple documentation languages nest the text in
    <LocalizedComment Lang="..."> elements instead; the first non-empty one is used.
    """
    comment = rung.get("Comment", "")
    if comment:
        return comment
    comment_el = rung.find("Comment")
    if comment_el is None:
        return ""
    if comment_el.text and comment_el.text.strip():
        return comment_el.text.strip()
    for localized in comment_el.findall("LocalizedComment"):
        if localized.text and localized.text.strip():
            return localized.text.strip()
    return ""


def _parse_st(routine: Element) -> str:
    """Extract Structured Text code from ST routine."""
    lines = []
    for line in routine.findall("STContent/Line"):
        lines.append(line.text if line.text else "")
    return "\n".join(lines)
