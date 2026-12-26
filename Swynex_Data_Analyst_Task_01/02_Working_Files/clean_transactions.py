import pandas as pd
from pathlib import Path

# ==========================================
# 1. PROJECT PATHS
# ==========================================

BASE = Path(__file__).resolve().parents[1]

INPUT_FILE = BASE / "01_Raw_Data" / "retail-sales-raw.csv"

OUTPUT = BASE / "03_Output"
VALIDATION = BASE / "04_Validation"
DOCUMENTATION = BASE / "05_Documentation"

for folder in [OUTPUT, VALIDATION, DOCUMENTATION]:
    folder.mkdir(parents=True, exist_ok=True)

REQUIRED_COLUMNS = [
    "order_id", "date", "region", "category",
    "quantity", "unit_price", "unit_cost", "returned"
]


# ==========================================
# 2. DATA CLEANING FUNCTION
# ==========================================

def clean_data(df):

    if df.empty:
        raise ValueError("Input dataset is empty.")

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    work = df.copy()

    original_count = len(work)

    # Remove exact duplicate rows
    duplicate_mask = work.duplicated(keep="first")
    exact_duplicates = work[duplicate_mask].copy()

    work = work.drop_duplicates(keep="first").copy()

    # Inspect repeated Order IDs
    duplicate_id_mask = work["order_id"].duplicated(
        keep=False
    )

    duplicate_id_review = work[
        duplicate_id_mask
    ].copy()

    # Clean category spaces
    work["category"] = (
        work["category"]
        .astype("string")
        .str.strip()
    )

    # Convert dates
    work["date"] = pd.to_datetime(
        work["date"],
        errors="coerce"
    )

    # Convert numeric columns
    work["unit_price"] = pd.to_numeric(
        work["unit_price"],
        errors="coerce"
    )

    work["quantity"] = pd.to_numeric(
        work["quantity"],
        errors="coerce"
    )

    work["unit_cost"] = pd.to_numeric(
        work["unit_cost"],
        errors="coerce"
    )

    # Identify problems
    invalid_date = work["date"].isna()
    missing_price = work["unit_price"].isna()

    quarantine_mask = invalid_date | missing_price

    # Separate invalid records
    quarantine = work[quarantine_mask].copy()

    quarantine["issue"] = ""

    quarantine.loc[
        invalid_date.loc[quarantine.index],
        "issue"
    ] += "Invalid date; "

    quarantine.loc[
        missing_price.loc[quarantine.index],
        "issue"
    ] += "Missing or invalid unit_price; "

    # Accepted records
    clean = work[~quarantine_mask].copy()

    # Calculate sales for non-returned records
    returned_values = pd.to_numeric(
        clean["returned"],
        errors="coerce"
    )

    clean["sales_amount"] = pd.Series(
        pd.NA,
        index=clean.index,
        dtype="Float64"
    )

    non_returned = returned_values.eq(0)

    clean.loc[
        non_returned, "sales_amount"
    ] = (
        clean.loc[non_returned, "quantity"]
        * clean.loc[non_returned, "unit_price"]
    )

    # Summary
    stats = {
        "Original records": original_count,
        "Exact duplicate records removed": len(exact_duplicates),
        "Records after duplicate removal": len(work),
        "Repeated Order ID records for review": len(duplicate_id_review),
        "Invalid date records": int(invalid_date.sum()),
        "Missing or invalid unit_price records": int(missing_price.sum()),
        "Quarantined records": len(quarantine),
        "Accepted records": len(clean)
    }

    return clean, quarantine, exact_duplicates, duplicate_id_review, stats


# ==========================================
# 3. READ ORIGINAL EXCEL DATASET
# ==========================================

if not INPUT_FILE.exists():
    raise FileNotFoundError(
        f"Dataset not found: {INPUT_FILE}\n"
        "Check the filename and 01_Raw_Data folder."
    )

df = pd.read_csv(
    INPUT_FILE,
    dtype={"order_id": "string"}
)

if df.empty:
    raise ValueError("Original dataset is empty.")

print("Original dataset loaded successfully.")
print("Total input records:", len(df))


# ==========================================
# 4. CLEAN ORIGINAL DATA
# ==========================================

clean, quarantine, duplicates, duplicate_ids, stats = (
    clean_data(df)
)


# ==========================================
# 5. SAVE OUTPUT FILES
# ==========================================

clean.to_csv(
    OUTPUT / "cleaned-transactions.csv",
    index=False
)

quarantine.to_csv(
    OUTPUT / "quarantine-records.csv",
    index=False
)

duplicates.to_csv(
    OUTPUT / "exact-duplicates.csv",
    index=False
)

duplicate_ids.to_csv(
    OUTPUT / "duplicate-order-id-review.csv",
    index=False
)

quality_log = pd.DataFrame(
    list(stats.items()),
    columns=["metric", "count"]
)

quality_log.to_csv(
    OUTPUT / "quality-log.csv",
    index=False
)


# ==========================================
# 6. AUTOMATIC VALIDATION TESTS
# ==========================================

validation_results = []
test_log = []


def record_test(test_id, name, expected, observed,
                passed, evidence):

    result = {
        "test_id": test_id,
        "test_case": name,
        "expected": expected,
        "observed": observed,
        "pass_fail": "PASS" if passed else "FAIL",
        "evidence": evidence
    }

    validation_results.append(result)

    test_log.append(
        f"{test_id} - {name}: "
        f"{'PASS' if passed else 'FAIL'}\n"
        f"Expected: {expected}\n"
        f"Observed: {observed}\n"
    )


# T01: Normal input test

try:

    files_exist = all([
        (OUTPUT / "cleaned-transactions.csv").exists(),
        (OUTPUT / "quarantine-records.csv").exists(),
        (OUTPUT / "quality-log.csv").exists(),
        (OUTPUT / "exact-duplicates.csv").exists(),
        (OUTPUT / "duplicate-order-id-review.csv").exists()
    ])

    counts_match = (
        len(clean) + len(quarantine) == len(df) - len(duplicates)
    )

    passed = files_exist and counts_match

    record_test(
        "T01",
        "Normal input",
        "Dataset processed and all output files created",
        f"Accepted={len(clean)}, Quarantined={len(quarantine)}, "
        f"Output files created={files_exist}, "
        f"Record counts consistent={counts_match}",
        passed,
        "Python execution log and 03_Output files"
    )

except Exception as error:

    record_test(
        "T01",
        "Normal input",
        "Dataset processed successfully",
        str(error),
        False,
        "Python execution log"
    )


# T02: Empty input test

try:

    empty_df = pd.DataFrame(
        columns=REQUIRED_COLUMNS
    )

    clean_data(empty_df)

    record_test(
        "T02",
        "Empty input",
        "Program rejects empty dataset",
        "Empty dataset was accepted",
        False,
        "Python execution log"
    )

except ValueError as error:

    record_test(
        "T02",
        "Empty input",
        "Program rejects empty dataset",
        str(error),
        True,
        "Python execution log"
    )

except Exception as error:

    record_test(
        "T02",
        "Empty input",
        "Program rejects empty dataset",
        str(error),
        False,
        "Python execution log"
    )


# T03: Missing price constraint test

try:

    test_df = pd.DataFrame([{
        "order_id": "TEST001",
        "date": "2026-01-10",
        "region": "North",
        "category": "Office",
        "quantity": 2,
        "unit_price": None,
        "unit_cost": 100,
        "returned": 0
    }])

    test_clean, test_quarantine, _, _, _ = clean_data(
        test_df
    )

    correctly_quarantined = (
        len(test_quarantine) == 1
        and len(test_clean) == 0
        and test_quarantine["issue"].str.contains(
            "Missing or invalid unit_price"
        ).all()
    )

    record_test(
        "T03",
        "Missing price constraint",
        "Record with missing price is quarantined",
        f"Quarantined={len(test_quarantine)}, "
        f"Accepted={len(test_clean)}, "
        f"Correctly quarantined={correctly_quarantined}",
        correctly_quarantined,
        "Python execution log"
    )

except Exception as error:

    record_test(
        "T03",
        "Missing price constraint",
        "Record with missing price is quarantined",
        str(error),
        False,
        "Python execution log"
    )


# ==========================================
# 7. SAVE VALIDATION RESULTS
# ==========================================

validation_df = pd.DataFrame(validation_results)

validation_df.to_csv(
    VALIDATION / "validation-results.csv",
    index=False
)

with open(
    VALIDATION / "validation-test-log.txt",
    "w",
    encoding="utf-8"
) as file:

    file.write("SWYNEX TASK 01 - VALIDATION REPORT\n\n")

    file.write("\n".join(test_log))


# ==========================================
# 8. GENERATE README
# ==========================================

readme = f"""
# Retail Transaction Data Cleaning
## Swynex Technologies - Task 01

### Objective
Clean retail transaction records using Python and Pandas.

### Tools Used
- Python
- Pandas
- Microsoft Excel
- VS Code

### Input
- {INPUT_FILE.name}

### Cleaning Operations
- Exact duplicate removal
- Repeated Order ID inspection
- Category whitespace cleaning
- Invalid date identification
- Missing price identification
- Quarantine of invalid records
- Sales calculation for non-returned records

### Actual Data Quality Summary

{chr(10).join(f"- {key}: {value}" for key, value in stats.items())}

### Validation Tests
- T01: Normal input
- T02: Empty input
- T03: Missing price constraint

See 04_Validation/validation-results.csv for actual results.

### Output Files
- cleaned-transactions.csv
- quarantine-records.csv
- quality-log.csv
- exact-duplicates.csv
- duplicate-order-id-review.csv

### Assumptions
- Exact duplicates are removed, keeping the first copy.
- Different transactions are retained for review.
- Invalid dates and missing prices are quarantined.
- Returned transactions are excluded from the sales calculation.

### Conclusion
The project demonstrates data cleaning, quality inspection
and automated validation using Python and Pandas.
"""

with open(
    DOCUMENTATION / "README.md",
    "w",
    encoding="utf-8"
) as file:

    file.write(readme)


# ==========================================
# 9. FINAL SUMMARY
# ==========================================

print("\n================================")
print("SWYNEX TASK 01 COMPLETED")
print("================================")

for key, value in stats.items():
    print(f"{key}: {value}")

print("\nVALIDATION RESULTS")

for result in validation_results:
    print(
        result["test_id"],
        result["test_case"],
        result["pass_fail"]
    )

print("\nOutput folder:", OUTPUT)
print("Validation folder:", VALIDATION)
print("Documentation folder:", DOCUMENTATION)

print("\nCheck all output files before submission.")