# RESULTS.md: sirf naape hue numbers

Machine: Apple M2, 8 GB RAM. Date: 22 Dec 2026. Live model: **v3**. Raw output: `reports/versions.json`, `reports/choose_model.json`, `reports/full_system.json`.

![v1, v2, v3](reports/versions.png)

## v3 ab (rules + classifier)

| Test | | Scam bola | Suspicious bola | Safe bola |
|---|---|---|---|---|
| Asli Indian SMS | 155 scam | 128 | 23 | 4 |
| | 127 asli | 5 | 25 | 97 |
| Purana test | 147 scam | 127 | 15 | 5 |
| | 624 asli | 3 | 18 | 603 |
| | 71 ads | 3 | 18 | 50 |
| Naya web test | 71 scam | 30 | 19 | 22 |
| | 47 asli | 4 | 9 | 34 |

- v2 se tulna, asli Indian SMS: chhoote scam 12 se 4, galat Scam 23 se 5 (aaj ke rules ke saath; v3 banate waqt v2 ke 24 the).
- Nuksaan, purana test: 6 scam Scam se Suspicious hue, aur 12 aur asli messages Suspicious hue.
- v3 ne isi source ke doosre messages dekhe hain, isliye asli test ki badhat ka kuch hissa us style ko jaanne se hai. Labels AI ki madad se lage hain.
- Pehli baar naapne par galat Scam 6 the. Ek Hindi advisory ("OTP saajha karne ke liye nahi kehta") isi test mein dekhkar theek hui.

## Team ke 100 messages (English)

`data/test/user_100.csv`, `scripts/user_100.py`. 93 scam, 6 theek, 1 "context par". Titles ("Fake refund") hata diye. Rules sirf odd number wale dekhkar sudhare; even wale sirf gine gaye. Even messages rules likhne se pehle list mein padhe ja chuke the, isliye ye poori tarah anjaan test nahi hai.

| 93 scam | Scam | Suspicious | Safe |
|---|---|---|---|
| Sudhaar se pehle | 39 | 36 | 18 |
| Baad mein, sab | 67 | 20 | 6 |
| Odd (46): pehle, baad | 19, 37 | 21, 9 | 6, 0 |
| Even (47): pehle, baad | 20, 30 | 15, 11 | 12, 6 |

6 theek messages mein 5 Safe, 1 Scam ("The message I received claims my Aadhaar will be blocked...", jo ek scam ke baare mein sawaal hai). Sabhi scam messages mein link ya number nahi hai, isliye kai asli company ke message jaise hi dikhte hain.

Naya: password, PIN, CVV ya OTP dene ko kehna ab kam se kam 75, Scam. Delivery, gas aur cab ka OTP isse bahar hai. Bank/card number ke saath PAN, Aadhaar, janam tithi ya phone number maangna ab kam se kam 65, Scam. Naya flag "Verification story": ye mile to app Safe nahi bolta. Train aur val ke 6,507 asli messages mein 2 Safe se Suspicious hue, koi naya Scam nahi.

## v4: 1,051 naye web messages ke saath (live nahi kiya)

Niyam result se pehle `scripts/compare_v4.py` mein likha. Khatarnak galti = scam ko Safe + asli ko Scam. Har khane mein: scam ko Safe / asli ko Scam.

| Test | Scam, asli | v3 (live) | v4, naye cut-off 30/60 | v4, purane cut-off 20/55 |
|---|---|---|---|---|
| Naya web test | 71, 47 | 24 / 4 | 10 / 2 | 7 / 4 |
| Purana test | 147, 624 | 5 / 3 | 10 / 3 | 5 / 5 |
| India jode | 20, 20 | 3 / 0 | 2 / 0 | 2 / 0 |
| Asli Indian SMS | 155, 127 | 4 / 5 | 9 / 1 | 7 / 4 |
| Team ke 100 | 93, 6 | 6 / 1 | 6 / 1 | 4 / 1 |
| Word file ke 200 varnan | 125, 75 | 18 / 4 | 18 / 1 | 8 / 4 |

- Niyam: purane teen test mein koi galti 1 se zyada na badhe, aur unka total na badhe. Total: v3 20, v4 25 aur 23. **Dono fail, isliye v3 live hai.**
- Doosri koshish (purane cut-off) pehla result dekhne ke baad ki gayi.
- Naya web test v4 ke data wale source se hi hai, isliye wahan v4 ko thoda fayda hai. Usme videshi messages bhi hain.
- v4 `models/candidates/v4` mein rakha hai, app use nahi karta.

## Bada model (transformer) kyun nahi

| Anjaan source par galti % | Ridham | anmol | Mendeley | IMC (asli) |
|---|---|---|---|---|
| A: TF-IDF (live) | 17.2 | 9.1 | 25.9 | 15.9 |
| B: transformer | 17.9 | 6.5 | 22.0 | 22.9 |
| C: dono ka average | 16.0 | 3.4 | 25.8 | 18.8 |

Pehle se tay niyam: kam se kam 2.0 point ki badhat. B: -0.3, C: +1.04. Isliye nahi lagaya (`docs/ADR-002.md`). MuRIL is Mac ki GPU memory mein nahi aaya (4.27 GB chahiye, limit 3.73 GB).

## Clusters

16 groups rakhe. 8 se 30 groups try kiye: dobara naapne par (`scripts/cluster_score.py`, 10 baar ka average) sab 73% se 76% ke beech, 12 groups 76%, 16 groups 74%. Yaani 16 sabse accha **nahi**, bas barabar ka hai. (Pehle likha 0.803 alag tareeke se naapa tha aur uski script saved nahi thi.) Saare unseen messages par 16 groups: 253/349 sahi (72%). Unseen messages: purane groups 97/112 sahi, naye data se bane 95/112. India test par dono 11/20.

## Internet band test

Network poori tarah block karke (macOS sandbox, bahar ka connection "Operation not permitted") app chala aur v1, v2, v3 teeno ne sahi jawab diya. **Sudhaar:** Phase 6 ka purana test asal mein internet block nahi kar raha tha; ye naya test uski jagah hai.

## Final result

Team ke 100 messages, locked: 50 scam mein 48 Scam, 2 Suspicious, 0 Safe. 50 safe mein 44 Safe, 6 Suspicious, 0 Scam. Poori baat neeche "Sheet ke 100 messages, locked" mein.
Chalana: `.venv/bin/python scripts/evaluate_team_test.py`

# Purane numbers (v1)

## Poora system v1 (Phase 4)

Holdout, 842 messages. Score = 50% classifier + 50% rules. 45 se upar Scam, 20 se 44 Suspicious, 20 se neeche Safe.

| Asli label | Language | Scam bola | Suspicious bola | Safe bola |
|---|---|---|---|---|
| Scam | Sab | 134 | 8 | 5 |
| Scam | English | 59 | 6 | 5 |
| Scam | Hindi | 27 | 1 | 0 |
| Scam | Hinglish | 48 | 1 | 0 |
| Safe | Sab | 2 | 9 | 613 |
| Safe | English | 1 | 4 | 524 |
| Safe | Hindi | 1 | 1 | 32 |
| Safe | Hinglish | 0 | 4 | 57 |
| Ads | Sab | 1 | 20 | 50 |
| Ads | English | 1 | 19 | 50 |
| Ads | Hinglish | 0 | 1 | 0 |

- 5 scams Safe bole gaye: paancho purane UK dating/ad SMS hain, jinhe source ne scam label diya hai.
- 4 safe messages Scam bole gaye: KYC, bank details ya bill link maangne wale messages, jo source mein safe hain par scam jaise hi dikhte hain.
- Scam type: rules ke saath 129/147, akela model 125/147. (Val par ulta: 117 vs 121, yaani rules se type mein saaf fayda sabit nahi hua.)

Settings `val` aur "anjaan source" wale val messages par chuni gayi, holdout par nahi. Rules ke weights haath se rakhe gaye aur sirf training data par check hue.

**Phase 6 ka badlav:** Phase 5 mein chhoote hue 5-6 red flags rules mein jode. Scam ko Scam bolna 131 se 134 hua. Ye badhat bharose layak nahi hai, kyunki wo kamiyan isi holdout ke messages padhkar mili thi. `val` ka cost bilkul nahi badla (0.1743).

**Asli SBI message wali galti (22 Dec):** ek asli loan reminder 76, Scam aaya, kyunki rule `.sbi` ending ko nahi pehchanta tha. `.sbi` ka maalik State Bank of India hai (IANA registry). Ab official link wale message ko sirf shabdon ke dum par Scam nahi bolte, jab tak koi bada red flag, phone number ya email na ho. Wahi message (naam aur ID badalkar) ab 44, Suspicious aata hai. Safe ko galti se Scam bolna 4 se 2 hua. Nuksaan: `val` ka ek scam bhi Scam se Suspicious ho gaya.

**Password wali galti (22 Dec):** "requires your email, password and one-time verification code" 37, Suspicious aaya tha. Rule mein ye wording jodi, ab 72, Scam. `val` aur holdout ke kisi verdict mein badlav nahi aaya.

**Dhyan dein:** holdout ek se zyada baar dekha gaya hai, isliye ye number thoda zyada accha lag sakta hai. Isi liye team ka test zaroori hai.

## Classifier akela

TF-IDF (word 1-2, character 2-5) + logistic regression. 18 settings `val` par compare ki; cut-off 0.22 bhi `val` par. "Scam nahi" mein safe aur ads dono hain.

Phase 4 mein ek kami mili: `2,500.00` jaise numbers tukdon mein toot rahe the aur asli bank alerts Suspicious aa rahe the. Ise theek karke model dobara train kiya. Holdout par false alarms 14 se 20 hue, par chhupaye hue anmol source mein scam pakadna 68.0% se 77.7% hua.

| Language | Scam pakde | Scam chhoote | False alarms | Sahi chhode | Precision | Recall | False alarm rate |
|---|---|---|---|---|---|---|---|
| Sab | 142 | 5 | 20 | 675 | 87.7% | 96.6% | 2.9% |
| English | 65 | 5 | 15 | 584 | 81.2% | 92.9% | 2.5% |
| Hindi | 28 | 0 | 1 | 33 | 96.6% | 100.0% | 2.9% |
| Hinglish | 49 | 0 | 4 | 58 | 92.5% | 100.0% | 6.5% |

### Anjaan source test (zyada sakht)

Ek poora source training se hatakar usi par test kiya. App ka final model sab sources par trained hai.

| Chhupaya source | Scam pakde | False alarms |
|---|---|---|
| Ridham | 507/537 (94.4%) | 245/531 (46.1%) |
| anmol | 313/403 (77.7%) | 3/776 (0.4%) |
| Mendeley | 192/317 (60.6%) | 366/5108 (7.2%) |

Matlab: naye style ke messages par classifier akela bharose layak nahi. Isliye rules aur "Suspicious" zaroori hain.

### Scam type model

Holdout ke 147 scams mein 125 ka type sahi. Kamzor: otp 17/27, kyc 8/12, other 22/27. Kai type labels khud clustering se aaye hain.

### Speed (Phase 4)

Poora system, local server par 200 requests: median 3.9 ms, 95% requests 4.5 ms ke andar.

## Chhota LLM vs templates (Phase 5)

Model: `mlx-community/Qwen3.5-0.8B-4bit` (Apache 2.0, revision da28692), bina training ke, poori tarah local.

30 holdout messages (har language ke 10: 8 scam, 2 safe), padhne se pehle fixed seed se chune. Saare outputs: `reports/llm_vs_template.md`.

| Kya naapa | LLM | Template |
|---|---|---|
| Sahi JSON format | 30/30 | zaroorat nahi |
| Automatic safety checks pass | 28/30 | sab (test se check) |
| Padhne par: theek | 10 | 14 (saaf, sahi wajah) |
| Padhne par: kamzor | 5 | 16 (sahi, par aam ya adhoori wajah) |
| Padhne par: galat, banayi hui ya tooti bhasha | **15** | **0** |

Rating Claude ne haath se di hai, kisi doosre insaan ne nahi. Dono column ka paimana thoda alag hai: template ke 16 mein 7 Safe cards aur 9 aise hain jahan rules ko koi saaf ya poora sanket nahi mila.

Doosra prompt (sahi wajah pehle se dekar, sirf dobara likhwana) 12 validation messages par bhi fail hua: loan aur parcel ke messages mein "car jeetne ka lalach" likh diya, jo prompt ke udaharan se copy tha.

**Faisla:** templates default. LLM band hai; `SATARK_LLM=1` se chalu hota hai, aur tab bhi sirf wajah badal sakta hai, verdict ya score nahi. LoRA training plan se pehle hi hata di gayi thi, isliye trained model ka koi number nahi hai.

| LLM mode ki speed aur RAM | |
|---|---|
| Model load | 1.0 s |
| Ek wajah, ek language | median 0.61 s, max 0.69 s |
| Poora jawab, dono languages (12 requests) | median 1.07 s, max 1.42 s |
| Model ki peak memory (MLX) | 1.04 GB |
| Server ka memory footprint | 940 MB |

## Demo ki taiyari (Phase 6)

| Check | Result |
|---|---|
| `./start.sh` se app ready hone tak | 2.2 s |
| Internet band karke | Ye test galat tha, upar "Internet band test" dekhein |
| Port 8000 par koi doosra app ho | Agla port khud chuna |
| App pehle se chal raha ho | Naya server nahi khola, page dikhaya |
| Data dobara banana (khali copy mein, download 16 s) | Chala. 8,419 ki jagah 8,410 messages aaye, kyunki `.fun` links ab pehchane jaate hain |

## Team ki sheet ke 50 AI-likhe messages (22 Dec 2026)

`data/test/file_50.csv`, `scripts/file_50.py`. 24 scam, 26 safe. Sheet khud kehti hai "test only", isliye training mein kabhi nahi. Ye haath se likha team test **nahi** hai.

| | Scam ko Scam | Safe ko Safe | Safe ko Suspicious | Khatarnak galti |
|---|---|---|---|---|
| v3 (live) | 24/24 | 22/26 | 4 | 0 |
| v4 | 24/24 | 18/26 | 8 | 0 |

Scam wale aasaan hain: zyada mein seedha OTP, PIN, CVV ya paisa manga gaya hai.

### Uske baad: salah wale messages ka sudhaar (rules, naya model nahi)

"OTP kisi ko na batayein" jaise vaakya hatakar bache message ko alag se score kiya jata hai (`config/rules.yaml` ka `advice`, `scripts/compare_advice.py`). Isi file ko dekhkar banaya, isliye file_50 ab anjaan test nahi hai.

- file_50: safe ko Safe 22/26 se 25/26. Scam 24/24 wahi.
- Baaki sab tests + train + val: sirf 1 aur verdict badla (file_200, safe: Suspicious se Safe). Kisi scam ka verdict nahi badla.
- Abhi bhi galat (pehle bhi the): "OTP kisi ko mat batana, mujhe bhejo", "Never share your OTP except our bank officer", "QR scan karke UPI PIN daalein" (English mein), aur "Hi Mum" wala scam Safe aate hain.

### 4 chaalbaaz scam ke rules

"OTP kisi ko mat batana, mujhe bhejo", "OTP kisi ko nahi, sirf bank officer ko", "refund ke liye QR scan karke PIN daalo", aur "Hi Mum, naya number" (`tests/test_sly_scams.py`, `scripts/compare_rules.py`). Naya model nahi, v3 hi hai.

- Rules se pehle likhe 20 scam: Safe bola 18 se 0. Inme se 6 dekhkar rules likhe, 14 baad mein gine. Sab Claude ne likhe hain, ye team test nahi hai.
- Milte-julte 17 asli messages: galat alarm 3 se 1. Bacha hua: "Dukaan par QR scan karke UPI PIN daala..." (model ki galti).
- Baaki sab data: 9 verdict badle, sab scam the. Web test mein scam ko Safe: 24 se 22. Kisi asli message ka verdict nahi badla.
- "Hi Mum" Suspicious aata hai, Scam nahi: asli bachche bhi aisa message bhej sakte hain.
- Ek purani galti theek: rule Scam bole aur model ko kuch na dikhe to app "check nahi kar paya" bolta tha.

## Sheet ke 100 messages, locked (22 Dec 2026)

`data/test/sheet_100.csv` (lock: `sheet_100.lock.json`), `reports/sheet_100.json`. 102 mein se 2 (No. 70, 91) result dekhne se pehle hataye: training se 0.80+ milte the. Rules aur model is test se pehle rok diye gaye the.

| Poora app, v3 | Scam | Suspicious | Safe |
|---|---|---|---|
| 50 scam | 48 | 2 | 0 |
| 50 safe | 0 | 6 | 44 |

Scam type sahi: 38/50. 6 galat shak mein se 5 Hindi ke hain.

Team ne 22 Dec 2026 ko bataya ki messages khud likhe hain, isliye yahi ab final team test hai: `data/test/team_test.csv`, `reports/team_test.json` (wahi 100 messages, wahi result). 5 messages mein "[link removed]" likha hai, aur sab par ek hi writer (UR) hai. Ab ise dekhkar rules ya model nahi badalne.
