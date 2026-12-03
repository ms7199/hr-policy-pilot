# Zentrova HR test dataset

Fictional company for testing the HRM RAG pipeline. Zentrova Technologies is invented: 420 employees, offices in
Bengaluru, Ahmedabad, London and Dubai. All people, phone numbers, insurers and email addresses are made up
(emails use the reserved `.example` domain). Statutory figures (leave, sick pay, gratuity, POSH time limits, 2027
holidays) were checked against public sources in November 2026; company-level numbers (bands, allowances, limits)
are invented but kept consistent across documents.

## policies/ (14 files, 77 pages)

| File | Format | Pages | Tables | Charts | Notes |
|---|---|---|---|---|---|
| ZT-HR-001 Employee Handbook v5.2 | PDF | 9 | 9 | 2 | Overview; headcount-by-year exists only in a chart |
| ZT-HR-002 Leave Policy v3.0 | PDF | 9 | 7 | 1 | Current version; India, UK and UAE sections |
| ZT-HR-002 Leave Policy v2.1 SUPERSEDED | PDF | 9 | 6 | 1 | Old version with different numbers; use for replace/delete tests |
| ZT-HR-003 Code of Conduct v4.0 | DOCX | 5 | 4 | 1 | Gifts, grievances, disciplinary process |
| ZT-HR-004 POSH and Dignity at Work v3.1 | PDF | 5 | 3 | 1 | India POSH Act, UK, UAE |
| ZT-HR-005 Attendance and Working Hours v2.3 | DOCX | 4 | 4 | 1 | Hours, shifts, overtime |
| ZT-HR-006 Hybrid and Remote Work v2.0 | DOCX | 4 | 2 | 1 | Anchor days, allowances, work from abroad |
| ZT-HR-007 Travel and Expense v4.1 | PDF | 5 | 6 | 1 | Limits by grade and location |
| ZT-HR-008 Compensation, Payroll and Benefits v3.2 | PDF | 6 | 6 | 2 | Salary bands, CTC split, payroll dates |
| ZT-HR-009 Performance Management v2.4 | DOCX | 4 | 5 | 1 | Ratings, increment matrices, bonus formula |
| ZT-HR-010 IT and Information Security v5.0 | DOCX | 4 | 2 | 1 | Passwords, data classes, AI tools, incidents |
| ZT-HR-011 Separation and Exit v3.0 | DOCX | 5 | 3 | 1 | Notice periods, final settlement, gratuity |
| ZT-HR-012 Holiday Calendar 2027 | PDF | 4 | 5 | 1 | Per-office holiday tables |
| ZT-HR-013 Medical Insurance Guide SCANNED | PDF | 4 | 2 | 0 | Image-only (no text layer), two-column, merged-cell tables; needs OCR |

## employee_data/

- `employees.csv`: 420 employees (id, name, email, country, office, department, designation, grade, manager, joining date, type, status, work arrangement). Office and department counts match the handbook.
- `leave_balances.csv`: balances per employee and leave type for leave year 2026, as of 31 October 2026. Entitlements follow Leave Policy v3.0.
- `leave_requests.csv`: 2,745 leave requests for 2026 with status (Approved, Pending, Rejected, Cancelled).

## test_questions/

`test_questions.csv`: 73 questions with expected answer, source document, section, country and type.

| Type | Count | What it tests |
|---|---|---|
| text | 19 | Answer is in a paragraph or bullet |
| table | 27 | Answer is in a table cell |
| chart | 4 | Answer exists only inside a chart image |
| calculation | 3 | Needs a small calculation from the rule |
| multi_doc | 2 | Needs two documents |
| version_trap | 5 | Old leave policy gives a different (wrong) answer |
| scanned_doc | 4 | Answer is in the image-only PDF |
| unanswerable | 5 | Not in any document; expect the "contact HR" reply |
| needs_employee_data | 4 | Needs the CSV data, not RAG (router test) |

## Suggested test order

1. Ingest everything except the SUPERSEDED and SCANNED files; run text and table questions.
2. Add the SUPERSEDED leave policy and confirm version_trap questions still return v3.0 answers, or test your replace flow by uploading v2.1 first and then v3.0.
3. Add the SCANNED file to test OCR.
4. Run chart, unanswerable and needs_employee_data questions last; these show the limits of plain text RAG.
