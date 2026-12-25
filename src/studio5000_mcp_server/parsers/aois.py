"""Add-On Instruction parser for L5X projects."""

from __future__ import annotations

from typing import Any
from xml.etree.ElementTree import Element

from studio5000_mcp_server.l5x_parser import L5XProject, get_description
from studio5000_mcp_server.parsers.routines import PROTECTED_NOTE, _parse_rll, _parse_st, is_encoded


def list_aois(project: L5XProject) -> list[dict[str, Any]]:
    """List all Add-On Instructions with name, description, and revision."""
    results = []
    for aoi in _find_aois(project):
        entry: dict[str, Any] = {
            "name": aoi.get("Name", ""),
            "description": get_description(aoi),
            "revision": aoi.get("Revision", ""),
        }
        if is_encoded(aoi, "AddOnInstructionDefinition"):
            entry["sourceProtected"] = True
            entry["note"] = PROTECTED_NOTE
        results.append(entry)
    return results


def _find_aois(project: L5XProject) -> list[Element]:
    """All AOI elements, including the encrypted form used for source-protected ones."""
    return [
        el for el in project.controller.findall("AddOnInstructionDefinitions/*")
        if el.tag == "AddOnInstructionDefinition" or is_encoded(el, "AddOnInstructionDefinition")
    ]


def get_aoi(project: L5XProject, name: str) -> dict[str, Any] | None:
    """Get AOI definition with parameters and internal logic."""
    for aoi in _find_aois(project):
        if aoi.get("Name") != name:
            continue
        if is_encoded(aoi, "AddOnInstructionDefinition"):
            return {
                "name": name,
                "description": get_description(aoi),
                "revision": aoi.get("Revision", ""),
                "vendor": aoi.get("Vendor", ""),
                "sourceProtected": True,
                "note": PROTECTED_NOTE,
            }

        params = []
        for p in aoi.findall("Parameters/Parameter"):
            entry: dict[str, Any] = {
                "name": p.get("Name", ""),
                "dataType": p.get("DataType", ""),
                "usage": p.get("Usage", ""),
            }
            desc = get_description(p)
            if desc:
                entry["description"] = desc
            if p.get("Required") == "true":
                entry["required"] = True
            if p.get("Visible") == "false":
                entry["visible"] = False
            params.append(entry)

        local_tags = []
        for lt in aoi.findall("LocalTags/LocalTag"):
            lt_entry: dict[str, Any] = {
                "name": lt.get("Name", ""),
                "dataType": lt.get("DataType", ""),
            }
            desc = get_description(lt)
            if desc:
                lt_entry["description"] = desc
            local_tags.append(lt_entry)

        aoi_routines = []
        for routine in aoi.findall("Routines/Routine"):
            rtype = routine.get("Type", "")
            r: dict[str, Any] = {"name": routine.get("Name", ""), "type": rtype}
            if rtype == "RLL":
                r["rungs"] = _parse_rll(routine)
            elif rtype == "ST":
                r["code"] = _parse_st(routine)
            aoi_routines.append(r)

        return {
            "name": aoi.get("Name", ""),
            "description": get_description(aoi),
            "revision": aoi.get("Revision", ""),
            "vendor": aoi.get("Vendor", ""),
            "parameters": params,
            "localTags": local_tags,
            "routines": aoi_routines,
        }
    return None
