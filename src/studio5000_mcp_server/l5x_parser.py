"""Core L5X XML parser — load and cache Rockwell L5X project files."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


# eq=False keeps identity hashing, so derived indexes can be cached per project object.
@dataclass(eq=False)
class L5XProject:
    """Parsed L5X project with controller metadata and XML tree."""

    root: ET.Element
    controller: ET.Element
    name: str
    processor_type: str
    description: str
    major_rev: str
    minor_rev: str

    @property
    def target_name(self) -> str:
        return self.root.get("TargetName", self.name)


def get_description(el: ET.Element) -> str:
    """Get description from an element — handles both attribute and child element forms.

    Real L5X exports use <Description><![CDATA[...]]></Description> child elements.
    Some simplified exports use Description="..." attributes.
    """
    desc = el.get("Description", "")
    if not desc:
        desc_el = el.find("Description")
        if desc_el is not None and desc_el.text:
            desc = desc_el.text.strip()
    return desc


def load_l5x(path: str) -> L5XProject:
    """Parse an L5X file and return a cached L5XProject.

    Repeated calls for an unchanged file return the same instance. The cache key includes the
    file's modification time and size, so a re-export over the same filename is parsed again.
    """
    p = Path(path).resolve()
    if not p.exists():
        raise FileNotFoundError(f"L5X file not found: {path}")
    if not p.is_file():
        raise FileNotFoundError(f"Path is not a file: {path}")
    stat = p.stat()
    return _parse_l5x(str(p), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=8)
def _parse_l5x(path: str, mtime_ns: int, size: int) -> L5XProject:
    """Parse one version of a file. mtime_ns and size only identify that version."""
    tree = ET.parse(path)
    root = tree.getroot()

    if root.tag != "RSLogix5000Content":
        raise ValueError(f"Not an L5X file (root element is <{root.tag}>, expected <RSLogix5000Content>): {path}")

    ctrl = root.find("Controller")
    if ctrl is None:
        raise ValueError(f"No <Controller> element found in {path}")

    # Description can be an attribute or a child element
    desc = get_description(ctrl)

    return L5XProject(
        root=root,
        controller=ctrl,
        name=ctrl.get("Name", ""),
        processor_type=ctrl.get("ProcessorType", ""),
        description=desc,
        major_rev=ctrl.get("MajorRev", ""),
        minor_rev=ctrl.get("MinorRev", ""),
    )


load_l5x.cache_clear = _parse_l5x.cache_clear  # type: ignore[attr-defined]
