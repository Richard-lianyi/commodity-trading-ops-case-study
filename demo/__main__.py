"""Run the demo: python -m demo [--html report.html]"""
import argparse
from pathlib import Path

from .data import AS_OF, SAMPLE
from .guard import Evidence, allow_lookup, unsupported
from .pnl import grand_total, strategy_results
from .report import render

QUESTION = "How is Copper basis doing, and what is contract CU-1002 worth?"
# Scripted, so the demo needs no API key. The lookup ID and one figure are wrong on purpose.
MODEL_LOOKUP = "CU-1020"
MODEL_ANSWER = (
    "Copper basis is up about 20.0k: 28,000 on physical contracts, less a 6,200 futures loss and 1,840.50 in fees. "
    "Contract CU-1002 sold 120 t at 9,060, which is 1,078,200."
)


def money(value, missing: str = "unknown") -> str:
    return missing if value is None else f"{value:,.2f}"


def assistant_check() -> dict:
    evidence = Evidence()
    evidence.add_text(QUESTION)
    refusal = allow_lookup(MODEL_LOOKUP, evidence)
    copper = next(r for r in strategy_results(SAMPLE, AS_OF) if r.strategy == "Copper basis")
    contract = next(c for c in SAMPLE.contracts if c.id == "CU-1002")
    evidence.add_result({"spot": copper.spot, "futures": copper.futures, "fees": copper.fees, "total": copper.total})
    evidence.add_result({"id": contract.id, "quantity": contract.quantity, "price": contract.price, "value": contract.quantity * contract.price})
    return {"question": QUESTION, "lookup": MODEL_LOOKUP, "refusal": refusal, "answer": MODEL_ANSWER, "problems": unsupported(MODEL_ANSWER, evidence)}


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m demo")
    parser.add_argument("--html", type=Path, help="also write the results as a web page")
    args = parser.parse_args()

    views = {"Full access": strategy_results(SAMPLE, AS_OF), "Metals department only": strategy_results(SAMPLE, AS_OF, {"Metals"})}
    for title, results in views.items():
        print(f"\n{title}, as of {AS_OF}")
        print(f"  {'Strategy':<15}{'Physical':>13}{'Futures':>13}{'Fees':>13}{'Total':>13}")
        for r in results:
            missing = "not shown" if r.partial else "unknown"
            cells = "".join(f"{money(v, missing):>13}" for v in (r.spot, r.futures, r.fees, r.total))
            print(f"  {r.strategy:<15}{cells}  {r.note}".rstrip())
        total, left_out = grand_total(results)
        print(f"  Sum of known totals: {money(total)}" + (f" (not included: {', '.join(left_out)})" if left_out else ""))

    print("\nWhere the Copper basis total comes from")
    for step in views["Full access"][0].steps:
        print(f"  {step.label:<34}{money(step.value):>13}  <- {', '.join(step.sources)}")

    check = assistant_check()
    print(f"\nQuestion: {check['question']}")
    print(f"Model asks for {check['lookup']} -> refused: {check['refusal']}")
    print(f"Model answers: {check['answer']}")
    print(f"Not supported by the data: {', '.join(check['problems']) or 'nothing'}")

    if args.html:
        args.html.write_text(render(views, check, AS_OF), encoding="utf-8")
        print(f"\nWrote {args.html}")


if __name__ == "__main__":
    main()
