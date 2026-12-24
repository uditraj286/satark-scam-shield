# Team test set: rules

Team in messages ko **apne haath se** `team_test.csv` mein likhegi. AI se mat likhwana, warna test fair nahi rahega.

- Kam se kam 100 messages: aadhe `safe`, aadhe `scam`.
- Teeno languages: `en`, `hi`, `hinglish` (har ek mein approx 17 safe + 17 scam).
- Real private message bina permission ke nahi. Naam, phone aur account number hamesha nakli rakho.
- Mushkil safe messages bhi likho: OTP delivery, bank debit alert, courier, school notice.
- Website se copy mat karo; training data mein wahi message ho sakta hai.

Columns: `text`, `label` (safe/scam), `language` (en/hi/hinglish),
`scam_type` (kyc, otp, job, lottery, delivery, digital_arrest, loan, bill, other; safe ho to khali), `writer` (initials).

Check: `.venv/bin/python scripts/check_test_set.py`
Final hone par lock: `.venv/bin/python scripts/check_test_set.py --freeze`
