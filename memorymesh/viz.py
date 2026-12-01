"""Builds a Graphviz DOT string of the memory graph (Streamlit renders it, no install needed)."""
STYLE = {"current": ("#d1fae5", "#059669"), "historical": ("#e5e7eb", "#6b7280"),
         "disputed": ("#fed7aa", "#ea580c"), "needs_review": ("#fef08a", "#ca8a04"),
         "rejected": ("#fecaca", "#dc2626")}


def _esc(s) -> str:
    return str(s).replace("\\", "/").replace('"', "'")


def graph_dot(facts: list) -> str:
    ids = {f.id for f in facts}
    out = ['digraph G { rankdir=LR; bgcolor="transparent"; nodesep=0.35;',
           'node [fontname="Helvetica", fontsize=10, style="filled,rounded", shape=box];',
           'edge [fontname="Helvetica", fontsize=9, color="#6b7280"];']
    seen = set()
    for f in facts:
        e = f"e_{abs(hash(f.entity))}"
        if e not in seen:
            seen.add(e)
            out.append(f'{e} [label="{_esc(f.display_entity)}", shape=ellipse, fillcolor="#dbeafe", '
                       f'color="#2563eb", penwidth=2];')
        fill, line = STYLE.get(f.status, ("#fff", "#000"))
        span = f"{f.valid_from} to {f.valid_to or 'now'}"
        label = (f"{_esc(f.attribute)}: {_esc(f.value)}\\n{f.status} | {_esc(f.context)}\\n{span}\\n"
                 f"conf {f.confidence:.2f} | {_esc(f.source)}")
        dash = ', style="filled,rounded,dashed"' if f.status == "rejected" else ""
        out.append(f'f{f.id} [label="{label}", fillcolor="{fill}", color="{line}", penwidth=1.5{dash}];')
        out.append(f'{e} -> f{f.id} [arrowhead=none];')
        if f.supersedes in ids:
            out.append(f'f{f.supersedes} -> f{f.id} [label="superseded by", color="#059669"];')
        for dep in f.depends_on:
            if dep in ids:
                out.append(f'f{f.id} -> f{dep} [label="depends on", style=dashed, color="#ca8a04"];')
    out.append("}")
    return "\n".join(out)
