# Commodity Trading Operations Platform: Case Study

[中文版](README.zh-CN.md)

I worked on an internal web platform for a commodity trading company that hedges physical contracts with futures. It brings contracts, payments, positions, and profit and loss from separate Excel workbooks into one system, with an AI assistant that answers questions about the data.

> **About this repository.** The platform is private client work. There is no client code, data or name here. This page describes the engineering, and [`demo/`](demo) is new code written for this repository with made-up data.

<img src="docs/demo.png" width="760" alt="Demo page: strategy results for two access levels, the steps behind one total, and an assistant answer with an unsupported figure highlighted">

## My part

There were two of us, improving and extending an existing first version. I worked on:

- **Profit and loss rules**: one calculation behind every page, export and AI answer
- **AI assistant reliability**: checks on what the model looks up and what it says
- **Department-level access**: who can see which figures, including shared strategies
- **Futures market data**: daily quotes from a commercial provider, kept complete automatically
- **Traceability**: where every number came from, down to the spreadsheet row

The Excel import and the futures profit-and-loss module were mainly my colleague's work.

## Architecture

```mermaid
flowchart LR
  X[Excel workbooks] --> I[Import and merge]
  V[Market data provider] --> Q[Quote sync]
  I --> DB[(PostgreSQL)]
  Q --> DB
  DB --> C[Calculation services]
  C --> API[FastAPI]
  API --> W[Next.js web app]
  API --> E[Excel export]
  C --> T[AI query tools]
  T <--> M[Language model]
  T --> G[Answer checks] --> API
```

**Stack:** Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL, pandas · Next.js, React, TypeScript, Tailwind CSS · Docker, Nginx

## Problems worth describing

### The same number differed between pages

The dashboard and the position report each calculated a strategy's result their own way, so their totals disagreed. I moved both onto the same functions and wrote tests that compare the two pages row by row.

Edge cases mattered most. A position with no market price is now *unknown* and left out of the total with a note. Treating it as zero would have produced a figure that looked right and was not.

### The AI assistant sounded sure when it was wrong

In testing, the model sometimes changed a digit in a contract number, looked up the wrong contract, and told the user that theirs did not exist. It also added figures up itself, with nothing to confirm the result. Prompt instructions alone were not enough, so the checks moved into code:

1. A contract number is looked up only if it already appeared in the conversation.
2. Totals come from the backend, so the model has no reason to do arithmetic.
3. Every figure in an answer must match the data the model was given. Any that do not are listed under the answer.

### Hiding rows was not enough

A department user should see only their department. But a strategy can span departments, and its futures result cannot be divided between them. Showing the total would reveal the other department's position. Those strategies now show the user's own contracts and no total, with the reason on the page. The AI tools and dropdown lists follow the same rule.

### Market data arrives late, or not at all

An empty response can mean a holiday or data that is not published yet. The sync records the state of each day and exchange, and accepts "no data" only after two checks at least 12 hours apart. It backs off after failures, and does not overwrite good data with a response that looks incomplete.

### "Where does this number come from?"

The client needed to be able to explain the figures. Pages now carry more than 500 short explanations of formulas and sources, and imported records link back to their file, sheet and row, along with any later edits. A test fails if a page refers to an explanation that does not exist.

## Run the demo

The demo shows three of these ideas in a few hundred lines: one calculation with its steps, department access, and answer checks. It needs Python 3.10 or later and nothing else.

```bash
python -m demo                      # print the results
python -m demo --html report.html   # also write the page shown above
python -m unittest                  # run the tests
```

The model's reply in the demo is scripted, with two deliberate mistakes for the checks to catch, so no API key is needed.

| File | Contents |
| --- | --- |
| [`demo/pnl.py`](demo/pnl.py) | Strategy results, the steps behind them, and department access |
| [`demo/guard.py`](demo/guard.py) | Checks on the model's lookups and answers |
| [`demo/data.py`](demo/data.py) | Made-up contracts, prices and fees |
| [`tests/`](tests) | Tests for both |

## Author

Richard Chen · [GitHub](https://github.com/Richard-lianyi)
