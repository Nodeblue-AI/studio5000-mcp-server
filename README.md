# studio5000-mcp-server

> An MCP server that lets an AI agent read Studio 5000 L5X exports: tags, UDTs, routines, AOIs, and I/O modules.

[![PyPI](https://img.shields.io/pypi/v/studio5000-mcp-server.svg)](https://pypi.org/project/studio5000-mcp-server/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Nodeblue-AI/studio5000-mcp-server/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![MCP](https://img.shields.io/badge/protocol-MCP-green.svg)](https://modelcontextprotocol.io/)

> Built by [Nodeblue](https://www.nodeblue.ai), an independent applied research lab. [Nexus](https://www.nodeblue.ai/nexus), our research system for understanding control systems, was first built on these connectors.

### The Nodeblue open-source connectors

| Connector | What it does |
|---|---|
| **studio5000-mcp-server** (this repo) | Rockwell/Allen-Bradley Studio 5000 — parse L5X exports: tags, UDTs, routines, AOIs, cross-references |
| [ignition-mcp-server](https://github.com/Nodeblue-AI/ignition-mcp-server) | Ignition SCADA — views, scripts, tags, UDTs, alarms, live gateway read/write |
| [bridge-mcp-server](https://github.com/Nodeblue-AI/bridge-mcp-server) | Correlates Ignition SCADA tags with Studio 5000 PLC logic end-to-end |

---

## What This Does

`studio5000-mcp-server` connects AI agents (Claude, GPT, local LLMs) to your Rockwell/Allen-Bradley PLC projects via the [Model Context Protocol](https://modelcontextprotocol.io/). It parses L5X project exports and gives the AI structured access to:

- **Tags**: controller-scoped and program-scoped tags with data types, descriptions, and values
- **UDTs**: User Defined Type definitions with member details
- **Routines**: ladder logic as compact NeutralText (not raw XML), Structured Text as-is
- **Programs & Tasks**: program structure, task scheduling, and assignments
- **Rung Comments**: per-rung documentation extracted alongside logic

### Smart Chunking

L5X wraps every ladder rung in XML. This server extracts the compact **NeutralText** representation instead, one line per rung:

```
XIC(StartPB) XIO(StopPB) XIO(EmergencyStop) OTE(SystemRunning) ;
```

The agent requests one routine or search result at a time, which keeps context windows small.

Works with **L5X exports** from Studio 5000 Logix Designer v20+ and RSLogix 5000 v17+.

## Why This Exists

We wanted to find out how well a language model can explain PLC logic when it can look up the exact rung instead of guessing from a pasted file.

L5X exports are XML, and larger projects don't fit in a model's context window. This server parses the export with ordinary code and returns only the part the agent asks for, along with the program, routine, and rung it came from. The lookup is repeatable. The model's explanation can still be wrong, so check it against the rung.

It reads export files only and does not connect to a controller.

---

## Installation

```bash
pip install studio5000-mcp-server
```

Requires Python 3.10+.

To install from source instead:

```bash
git clone https://github.com/Nodeblue-AI/studio5000-mcp-server.git
cd studio5000-mcp-server
pip install .
```

---

## Quick Start

### stdio (local)

```bash
studio5000-mcp-server
```

### SSE (remote — server on one machine, agent on another)

```bash
studio5000-mcp-server --transport sse --port 8080
```

---

## Configuration

Install the package first, then add it to the tool you use.

### Claude Code

```bash
claude mcp add studio5000 -- studio5000-mcp-server
```

### Codex

```bash
codex mcp add studio5000 -- studio5000-mcp-server
```

### Grok Build

```bash
grok mcp add studio5000 -- studio5000-mcp-server
```

### Cursor and Claude Desktop

Add to `~/.cursor/mcp.json` for Cursor, or `claude_desktop_config.json` for Claude Desktop:

```json
{
  "mcpServers": {
    "studio5000": {
      "command": "studio5000-mcp-server",
      "args": []
    }
  }
}
```

### VS Code (GitHub Copilot)

Add to `.vscode/mcp.json` in your workspace:

```json
{
  "servers": {
    "studio5000": {
      "type": "stdio",
      "command": "studio5000-mcp-server",
      "args": []
    }
  }
}
```

Any other client that supports MCP over stdio can run the `studio5000-mcp-server` command directly.

### SSE (remote)

Start the server on your engineering workstation. It has no login of its own, so keep it on a network you trust:

```bash
studio5000-mcp-server --transport sse --host 0.0.0.0 --port 8080
```

Connect from any MCP client using the SSE URL: `http://<host>:8080/sse`

---

## Available Tools

### `ping`
Health check. Returns `"pong"`.

### `load_project(l5x_path)`
Parse an L5X file and return a project summary — controller name, processor type, firmware version, programs, tasks, UDT count, tag count.

### `get_tags(l5x_path, scope?, data_type?)`
List tags from the project. Filter by scope (`"controller"` or a program name) and/or data type (`"BOOL"`, `"DINT"`, `"Motor_UDT"`, etc.).

```
get_tags("/path/to/project.l5x", "controller", "BOOL")
get_tags("/path/to/project.l5x", "MainProgram")
```

### `get_tag(l5x_path, tag_name)`
Get details for a specific tag — data type, description, scope, radix.

### `get_udts(l5x_path)`
List all User Defined Type names.

### `get_udt(l5x_path, udt_name?)`
Get UDT definition(s) with member details — name, data type, dimension, description.

### `get_routines(l5x_path, program?)`
List routines with type (RLL/ST/FBD/SFC) and size info. Filter by program name.

### `get_routine(l5x_path, program, routine_name)`
Get routine logic. Ladder routines return compact NeutralText with rung comments. Structured Text routines return raw code.

```
get_routine("/path/to/project.l5x", "MainProgram", "MainRoutine")
```

### `get_aois(l5x_path)`
List all Add-On Instructions with name, description, and revision.

### `get_aoi(l5x_path, aoi_name)`
Get an AOI definition with parameters (name, data type, usage), local tags, vendor info, and internal routine logic.

### `list_modules(l5x_path)`
List all I/O modules with catalog numbers, slot assignments, and descriptions.

### `search_logic(l5x_path, pattern)`
Search for a tag, AOI, or regex pattern across all routines and AOIs. Returns every rung/line that references matching symbols with full context.

```
search_logic("/path/to/project.l5x", "Motor_1")
search_logic("/path/to/project.l5x", "Motor_\\d")
```

Returns:
```json
[
  {
    "symbol": "Motor_1",
    "program": "MainProgram",
    "routine": "MainRoutine",
    "rung": 1,
    "context": "Motor_Control(Motor1_AOI,SystemRunning,...)"
  },
  {
    "symbol": "Motor_1.Faulted",
    "program": "MainProgram",
    "routine": "FaultHandler",
    "line": 1,
    "context": "IF Motor_1.Faulted THEN"
  }
]
```

### `get_routine` response example
```json
{
  "program": "MainProgram",
  "name": "MainRoutine",
  "type": "RLL",
  "rungs": [
    {
      "number": 0,
      "comment": "System start/stop - start seals in through SystemRunning, stop or E-stop breaks circuit",
      "text": "[XIC(StartPB) ,XIC(SystemRunning) ][XIO(StopPB) XIO(EmergencyStop) XIO(FaultActive) OTE(SystemRunning) ];"
    }
  ]
}
```

---

## Example Conversation

Using the [sample project](https://github.com/Nodeblue-AI/studio5000-mcp-server/blob/main/tests/fixtures/sample.l5x) in this repo:

```
You: Load the sample project and tell me what it is.

Agent calls: load_project("/projects/sample.l5x")

Agent: This is a CompactLogix 1769-L33ER project with 2 programs
(MainProgram and MotorProgram), 18 tags, 2 UDTs, and 1 AOI.

You: What can stop the system once it's running?

Agent calls: search_logic("/projects/sample.l5x", "SystemRunning")
Agent calls: search_logic("/projects/sample.l5x", "FaultActive")

Agent: Three things break the seal-in on MainRoutine rung 0:
- StopPB
- EmergencyStop
- FaultActive, which rung 2 sets when Motor_1 or Motor_2 faults

You: What else does SystemRunning drive?

Agent: Three more rungs in MainRoutine:
- Rung 1: runs Motor 1 through the Motor_Control AOI
- Rung 4: runs the 1-second heartbeat timer
- Rung 6: sets LineSpeed to 60.0
```

---

## Roadmap

### v0.1 — Core L5X Parsing ✅
- [x] L5X XML parser with LRU caching
- [x] Controller-scoped and program-scoped tag extraction
- [x] UDT definitions with member details
- [x] Ladder logic as NeutralText + rung comments (smart chunking)
- [x] Structured Text routines returned as-is
- [x] Program and task structure
- [x] Structured error handling on all tools
- [x] 48 tests

### v0.2 — AOIs & Modules ✅
- [x] Add-On Instruction definitions with parameters, local tags, and internal logic
- [x] I/O module tree (catalog numbers, slot assignments)
- [x] 66 tests

### v0.3 — Cross-Reference Engine ✅
- [x] `search_logic(pattern)` — find all routines/rungs referencing a tag, AOI, or pattern
- [x] Tag→usage index built on first parse for instant queries
- [x] 79 tests

### v0.4 — Cross-Platform Intelligence ✅
- [x] Cross-reference Ignition tags with Studio 5000 L5X PLC logic via [bridge-mcp-server](https://github.com/Nodeblue-AI/bridge-mcp-server)
- [x] "This alarm fires when tag X goes true — here's the PLC logic that drives X"

### Maintenance
- [ ] FBD and SFC detailed parsing (contributions welcome)
- [x] PyPI publication (`pip install studio5000-mcp-server`)
- [ ] New Studio 5000 / L5X schema versions as they come out
- [ ] Bug fixes and edge cases from real exports — [issues welcome](https://github.com/Nodeblue-AI/studio5000-mcp-server/issues)

If an export doesn't parse correctly, please open an issue with a small, anonymized sample. Fixes to AOI parsing and rung comments both came from outside contributors.

---

## Where This Fits

This connector reads one L5X export at a time. It doesn't see the running controller, the HMI, or your documentation. [bridge-mcp-server](https://github.com/Nodeblue-AI/bridge-mcp-server) adds the Ignition side.

The larger question we're working on is whether a machine can understand a control system as a whole, across vendors, and cite where each answer came from. That work is [Nexus](https://www.nodeblue.ai/nexus), and it's ongoing. You can read more about [the research](https://www.nodeblue.ai/research), and we're glad to [compare notes](https://www.nodeblue.ai/contact).

---

## Development

```bash
git clone https://github.com/Nodeblue-AI/studio5000-mcp-server.git
cd studio5000-mcp-server
pip install -e .
python -m pytest tests/ -v
```

### Project Structure

```
src/studio5000_mcp_server/
├── __init__.py
├── __main__.py          # CLI entry point (stdio/SSE)
├── server.py            # FastMCP server with 12 tool definitions
├── l5x_parser.py        # Core L5X XML parser (LRU-cached)
└── parsers/
    ├── tags.py          # Controller + program-scoped tags
    ├── udts.py          # UDT definitions with members
    ├── routines.py      # Ladder NeutralText + ST code
    ├── programs.py      # Program/task structure
    ├── aois.py          # Add-On Instruction definitions
    ├── modules.py       # I/O module tree
    └── xref.py          # Cross-reference index (tag→usage)

tests/
├── test_server.py       # Parsers, tools, error handling
└── fixtures/
    └── sample.l5x       # Synthetic L5X with all resource types
```

---

## License

MIT, see [LICENSE](https://github.com/Nodeblue-AI/studio5000-mcp-server/blob/main/LICENSE).

---

<p align="center">
  <i>Built by <a href="https://www.nodeblue.ai">Nodeblue</a>, the lab behind <a href="https://www.nodeblue.ai/nexus">Nexus</a>.</i>
</p>
