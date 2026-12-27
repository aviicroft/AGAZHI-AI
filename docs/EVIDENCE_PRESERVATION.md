# Preservation and verification

Original message rows have no edit or delete endpoint. Findings are separate. A status change also appends a review event with actor, timestamp and remark. The package records events through snapshot time. The subsequent export event stores the whole-file SHA-256 digest.

```mermaid
flowchart LR
 Message --> Snapshot
 Findings --> Snapshot
 Events --> Snapshot
 Snapshot --> JSON --> Manifest --> ZIP --> ExportEvent
```

Run `.venv\Scripts\python backend\reports.py samples\example.zip` against a trusted local export. Compare the ZIP digest separately with the corresponding audit entry using Get-FileHash. The utility reads members without extracting them. A mismatched member fails verification. A party controlling the archive can rewrite its manifest. Independent retention, signing, secure timestamping and legal chain of custody are outside this prototype. Protect the database and downloaded copies separately.
