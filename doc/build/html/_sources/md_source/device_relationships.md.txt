# 🌟 Device Relationship Graph

This page shows an interactive graph of the device classes exposed by `MultiCircuit`.
It combines:

- only the final device classes exposed by `MultiCircuit`
- only typed references declared through `LOCAL_PROPERTY_DECLARATIONS`
- inherited typed references declared by parent classes are included
- only relationships that resolve to another exposed final device class

Use the controls on the left to filter by node kind, edge kind, and device category. Click a node to inspect its incoming and outgoing relationships.

The graph is generated from the source tree during the documentation build:

- Graph view: [standalone HTML](../_static/device_relationships.html)
- Raw data: [JSON](../_static/device_relationships.json)

---

## 0. Zero-to-Hero Guide: Device Relationship Graph

This section explains how VeraGrid's `MultiCircuit` device schema is structured as a typed relationship graph and how to explore it interactively or programmatically.

### 0.1 Conceptual & Mathematical Foundations

#### Level 1 — Why a Device Schema Graph Matters
A full power-system model contains dozens of interconnected device classes: buses, branches, injections, substations, voltage levels, dynamic templates, contingencies, and measurements. When writing Python automation scripts, merging external models (such as CIM/CGMES), or debugging orphaned elements, guessing which object holds a reference to which other object—and in what direction—leads to broken links and silent data errors.

#### Level 2 — Core Schema Graph Model
VeraGrid's data model can be represented as a directed property graph $G_{\text{schema}} = (\mathcal{D}, \mathcal{R})$:

- **Nodes ($\mathcal{D}$)**: The final device classes exposed by `MultiCircuit` (for example, `Bus`, `Line`, `Generator`, `Substation`, `VoltageLevel`, `Area`).
- **Edges ($\mathcal{R}$)**: Typed object references declared on a class, $d_u \xrightarrow{p} d_v$, meaning device class $d_u$ declares a property $p$ whose target type resolves to another exposed final device class $d_v$.
- **Inheritance Closure**: If a parent class declares a typed reference $p \to d_v$, every child device class $d_u$ inherits that outgoing edge, ensuring the graph captures both direct and inherited dependencies.

#### Level 3 — How VeraGrid Generates the Graph
During the documentation build, VeraGrid introspects the source tree to extract the schema automatically rather than maintaining a hand-drawn diagram:
1. It collects **only the final device classes** exposed by `MultiCircuit`.
2. It inspects **`LOCAL_PROPERTY_DECLARATIONS`** on each class and its parent classes (so inherited typed references are included).
3. It retains **only relationships that resolve to another exposed final device class**, filtering out primitive types (`float`, `str`, `bool`, enums).
4. It exports the resulting graph as raw JSON ([device_relationships.json](../_static/device_relationships.json)) and renders it in the interactive HTML viewer ([device_relationships.html](../_static/device_relationships.html)).

#### Level 4 — Pitfalls & Edge Cases
- **Non-Device Properties Are Excluded**: Scalar attributes (`Vnom`, `P`, `r`, `x`) and profile containers do not appear as graph edges—only typed references to other exposed final device classes do.
- **Inherited vs. Direct Edges**: An edge shown on a concrete device (such as a branch or injection) may be declared on a shared base class rather than on the leaf class itself; use the **edge kind** filter to distinguish direct from inherited references.
- **Build-Time Snapshot**: The graph reflects the `MultiCircuit` schema at documentation build time; if you add custom local device classes in a branch, rebuild the docs to regenerate `device_relationships.json`.

---

### 0.2 Step-by-Step Practical Guide

#### Prerequisites Checklist
1. Open this page in the built HTML documentation (or open [standalone HTML](../_static/device_relationships.html) directly in a browser).
2. For programmatic inspection, ensure you have access to [device_relationships.json](../_static/device_relationships.json) (located in `_static/device_relationships.json` of the built docs).

#### Path A — Interactive Viewer Workflow
1. **Open the Graph**: Scroll to the embedded interactive viewer below, or open [standalone HTML](../_static/device_relationships.html) in a full browser tab for larger networks.
2. **Filter by Node Kind**: Use the **node kind** control on the left panel to isolate specific device roles.
3. **Filter by Edge Kind**: Use the **edge kind** control to separate direct `LOCAL_PROPERTY_DECLARATIONS` references from inherited parent-class references.
4. **Filter by Device Category**: Narrow the view by **device category** (e.g., topology, branches, injections, or dynamics) to reduce visual clutter.
5. **Inspect Incoming & Outgoing Links**: Click any node in the graph to highlight its **incoming and outgoing relationships** and trace how it connects to the rest of `MultiCircuit`.

#### Path B — Programmatic Inspection (Python)
Query the exported schema JSON in Python to audit outgoing or incoming references for any device class (e.g., `Bus`):

```python
import json
from pathlib import Path

# 1. Load the generated schema graph JSON
schema_path = Path("_static/device_relationships.json")
data = json.loads(schema_path.read_text(encoding="utf-8"))

# 2. Inspect top-level keys and sample nodes/edges
nodes = data.get("nodes", [])
edges = data.get("edges", [])
print(f"Total exposed device classes: {len(nodes)}, typed relationships: {len(edges)}")

# 3. List all outgoing and incoming relationships for 'Bus'
target = "Bus"
outgoing = [e for e in edges if e.get("source") == target]
incoming = [e for e in edges if e.get("target") == target]

print(f"\nOutgoing from {target}:")
for edge in outgoing:
    print(f"  --[{edge.get('label', edge.get('property', ''))}]--> {edge.get('target')}")

print(f"\nIncoming to {target}:")
for edge in incoming:
    print(f"  {edge.get('source')} --[{edge.get('label', edge.get('property', ''))}]-->")
```

#### Interpreting Results
| Observation in Graph | Meaning in `MultiCircuit` | Practical Use |
| :--- | :--- | :--- |
| **Many incoming edges to `Bus`** | `Bus` is the central topological anchor for injections, branches, and measurements | When deleting or merging a `Bus`, update all referencing objects first. |
| **Inherited edge on a leaf device** | Relationship is declared on a parent class in `LOCAL_PROPERTY_DECLARATIONS` | Check the parent class definition when tracing where a property is registered. |
| **Isolated or low-degree node** | Metadata or auxiliary template class with few typed links to core topology | Safe to inspect independently without traversing the full bus-branch graph. |

---

<iframe
    src="../_static/device_relationships.html"
    title="Interactive device relationship graph"
    style="width: 100%; height: 920px; border: 1px solid #d7ccbc; border-radius: 12px; background: #f3efe6;"
></iframe>
