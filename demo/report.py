"""Renders the demo results as one static web page."""
from html import escape

STYLE = """
:root{--ink:#1c2733;--soft:#5b6b7a;--line:#dfe5ea;--bg:#f4f6f8;--card:#fff;--accent:#1f5f8b;--bad:#b3261e;--warn:#8a5a00;--warnbg:#fff6e0}
@media(prefers-color-scheme:dark){:root{--ink:#e6ebf0;--soft:#9fb0bf;--line:#2f3b46;--bg:#12181e;--card:#1a222a;--accent:#7dbbe6;--bad:#ff8a80;--warn:#f0c46c;--warnbg:#33290f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:980px;margin:auto;padding:32px 20px}h1{font-size:24px;margin:0}h2{font-size:17px;margin:0 0 12px}
p{margin:4px 0}.soft{color:var(--soft)}section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin-top:18px;overflow-x:auto}
table{border-collapse:collapse;width:100%}th,td{padding:8px 10px;border-top:1px solid var(--line);text-align:left;vertical-align:top}
thead th{border:0;color:var(--soft);font-weight:500;font-size:13px}.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.neg{color:var(--bad)}.note{color:var(--warn);font-size:13px}summary{cursor:pointer;color:var(--accent)}
mark{background:var(--warnbg);color:var(--warn);padding:0 4px;border-radius:4px;font-weight:600}.flag{background:var(--warnbg);color:var(--warn);border-radius:8px;padding:10px 12px;margin-top:10px}
"""


def _money(value, missing: str = "unknown") -> str:
    if value is None:
        return f'<td class="n soft">{missing}</td>'
    return f'<td class="n{" neg" if value < 0 else ""}">{value:,.2f}</td>'


def _table(results) -> str:
    rows = []
    for r in results:
        note = f'<div class="note">{escape(r.note)}</div>' if r.note else ""
        missing = "not shown" if r.partial else "unknown"
        cells = "".join(_money(v, missing) for v in (r.spot, r.futures, r.fees, r.total))
        rows.append(f"<tr><td>{escape(r.strategy)}{note}</td>{cells}</tr>")
    head = '<tr><th>Strategy</th><th class="n">Physical</th><th class="n">Futures</th><th class="n">Fees</th><th class="n">Total</th></tr>'
    return f"<table><thead>{head}</thead><tbody>{''.join(rows)}</tbody></table>"


def _trace(result) -> str:
    rows = "".join(
        f'<tr><td>{escape(s.label)}</td>{_money(s.value)}<td class="soft">{escape(", ".join(s.sources))}</td></tr>' for s in result.steps
    )
    head = '<tr><th>Step</th><th class="n">Amount</th><th>Source</th></tr>'
    return f"<details open><summary>Where the {escape(result.strategy)} total comes from</summary><table><thead>{head}</thead><tbody>{rows}</tbody></table></details>"


def render(views: dict, check: dict, as_of) -> str:
    answer = escape(check["answer"])
    for problem in check["problems"]:
        answer = answer.replace(escape(problem), f"<mark>{escape(problem)}</mark>")
    tables = "".join(f"<section><h2>{escape(title)}</h2>{_table(results)}</section>" for title, results in views.items())
    trace = _trace(next(iter(views.values()))[0])
    flagged = escape(", ".join(check["problems"])) or "nothing"
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Strategy results demo</title><style>{STYLE}</style>
<main><h1>Strategy results</h1><p class="soft">As of {as_of}. All data is made up.</p>
{tables}
<section>{trace}</section>
<section><h2>Assistant answer, checked</h2>
<p><b>Question:</b> {escape(check["question"])}</p>
<p><b>Lookup refused:</b> {escape(check["refusal"] or "none")}</p>
<p><b>Answer:</b> {answer}</p>
<div class="flag">Not supported by the data: {flagged}</div></section>
</main></html>
"""
