"""Fictional fixed-template review. The input CSV retains the original Excel row."""
import csv

HEADERS = ["source_row", "rule_description", "additional_details", "rule_type", "denominator", "grouping"]


def review(stream):
    rows = csv.DictReader(stream)
    if rows.fieldnames != HEADERS:
        raise ValueError("Unexpected tranche template columns")
    results = []
    for row in rows:
        disposition = "ready to code"
        comment = ""
        if row["rule_type"] == "concentration" and not row["denominator"].strip():
            disposition = "client clarification"
            comment = "Which denominator applies?"
        results.append((int(row["source_row"]), disposition, comment))
    return results
