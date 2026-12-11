# Validation Record: Documents and attendance (Slice 026)

Built as slices 024 and 025 were: the code is written on the first PC, every check runs on GitHub's CI. Built in three
deliveries on one branch (PR #52): A receipts and the public check, B attendance and what families see, C letters and
identity cards. Certificates are not part of it (docs/11 V14).

| Criterion | Measured by | Status |
|---|---|---|
| SC-001 a receipt in under 1 minute at the desk | `e2e/setu.spec.ts` times it from "New receipt" to the made paper | ✅ full run |
| SC-002 30 students, 3 absent, saved in under 30 s | the E2E times one batch from the course list to "saved" (it has 1 student, one tap each); the owner with Shreeji's batch | ✅ CI (1 student); owner ⏳ |
| SC-003 numbers without gaps, two financial years apart | `test_documents.py`: fifty receipts by eight threads; 31 March and 1 April at once | ✅ quick run |
| SC-004 other institutes find nothing; the check shows no person | `test_apart.py` walks every new address; `test_documents.py` | ✅ quick run |
| SC-005 every paper prints in Hindi and English | `test_pdf.py`: receipt, both letters, the card (pictures looked at), ten cards on one A4 sheet; attendance sheet made in tests | ✅; real printer (owner) ⏳ |
| SC-006 no totals of receipts | `test_source.py` refuses sums in the documents code; the list carries no amounts | ✅ |
| SC-007 home page budget, earlier tests | the full run | ✅ |

## Found on the way and repaired
- A check answer cached by the browser would keep reading "valid" after a cancel: the answer is now `no-store`, the
  browser asks itself (so the hourly limit counts each person's address) and the server forgets its own copy on cancel.
- The receipt spilled onto a second A5 page once the check line was added; made tighter.
- Cancelling a paper read the request before finding the paper, so another institute's number answered 400 instead of 404.
- An identity card past its "valid until" day now checks as "Real, but its time has run out".

## Changed while building
- The admission date field is `start`, not `from` (a Python word); the contract says so.
- The 025 form and slip carry the same letterhead as the new papers; their pictures were made again and looked at.

## Full run and merge
- PR #52, full run 48882970440: every job passed; two Lighthouse legs (catalog-en, answers) first stopped at the Microsoft
  package server (403) before measuring anything and passed when repeated alone.
- Merged 2026-12-11 22:52 UTC as 011d67f; `main` run 48892963100 decides the deploy.

## Owed
- The owner tries it with Shreeji (quickstart) and prints a card sheet on a real printer.
- 30 students in under 30 s on a real phone.
