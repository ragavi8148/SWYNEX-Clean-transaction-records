
SWYNEX – Task 01: Clean Transaction Records

Project Overview

This project focuses on cleaning and validating a simulated retail transaction dataset as part of the Data Analyst Internship.

Input Dataset

- File: retail-sales-raw.csv
- Original records: 525
- Fields: 8

Tools Used

- Python
- Pandas
- VS Code
- CSV files

Data Cleaning Process

1. Loaded the original retail sales dataset.
2. Identified and removed 25 exact duplicate records.
3. Checked for repeated Order IDs.
4. Validated transaction dates.
5. Identified missing or invalid unit prices.
6. Quarantined invalid records.
7. Generated the cleaned transaction dataset.

Results

- Original records: 525
- Exact duplicates removed: 25
- Records after duplicate removal: 500
- Quarantined records: 17
- Accepted records: 483

Validation

- T01: Normal input – PASS
- T02: Empty input – PASS
- T03: Missing price constraint – PASS

Output

The project generates a cleaned CSV file, quarantine records and a quality log.

Assumptions and Limitations

- The dataset is a fictional practice dataset.
- No real customer or business information was used.
- Invalid records are separated for review rather than silently deleted.

Reproducibility

The original input, Python cleaning script, output files and validation evidence are retained to allow the workflow to be reviewed and reproduced.