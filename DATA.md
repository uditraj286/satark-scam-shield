# DATA.md: data kahan se aaya aur uski limits

Sab counts `scripts/build_data.py` ke asli output se hain (`reports/data_counts.json`), 22 Dec 2026.

## v3 ka data: 9,973 messages

Neeche ke 8,419 mein 200 AI-likhe Indian messages, phir 1,354 naye (asli scam reports aur service SMS) jode. Train: 5,765 safe, 1,457 scam, 565 ads. Val: 742/209/71. Holdout: 624/147/71.

| Naya source | License | Kya |
|---|---|---|
| [IMC 2025 smishing reports](https://github.com/reportsmishing/Smishing-Dataset-IMC25) | CC BY 4.0 | Logon ke report kiye asli SMS. Asli test (`real_test`, 282) bhi yahin se, training se pehle lock |
| [scam-shield-sms](https://huggingface.co/datasets/rasheq/scam-shield-sms) | CC BY 4.0 | Upar wale ke saaf labels, aur AI-likhe Indian service SMS (498 train, 67 val) |

Train aur val se 16 messages hataye jo test ke messages se bahut milte the. `data/test/user_100.csv` (team ke 100) kabhi train mein nahi jata.

## v4 ki koshish: 1,051 web messages (live nahi)

`scripts/add_web_data.py` inhe alag file `messages_v4.csv` mein rakhta hai. 770 asli, 281 synthetic. Train 805, val 118, naya locked test (`web_test`) 128 asli messages.

| Source | License | Kitne | Note |
|---|---|---|---|
| Upar wale IMC / scam-shield ke bache hue asli SMS | CC BY 4.0 | 770 | Bharat ke aur doosre deshon ke. Label AI (Claude) ne padhkar lagaye (`web_real_labels.tsv`), team ne check nahi kiye. 154 messages source mein "scam" the par asli alert nikle |
| [FinnAI bank SMS](https://huggingface.co/datasets/finndot/finnai-slm-data-v3) | Apache 2.0 | 139 | Synthetic asli-jaise alerts, har template ke max 4 |
| [bolewara Hinglish](https://huggingface.co/datasets/bolewara/hinglish-scam-text-dataset) | CC BY 4.0 | 84 | Baaki UCI hi tha, hataya |
| [Roman Urdu Phishing SMS](https://zenodo.org/records/21810885) | CC BY 4.0 | 58 | Pakistan ke bank, sirf 16 template |

`data/test/file_200.csv` (team ki 200 wali Word file) sirf test hai. Usme messages nahi, messages ke **varnan** hain, aur file khud kehti hai ki training se alag rakho.

## Pehla version (v1) ke numbers

20,587 rows load hui. 85 bahut chhoti, 10,235 same (numbers/links hatane ke baad), 620 repeat call scripts aur 1,228 near-duplicate rows hatayi. **8,419 messages bache.**

| Language | safe | spam (ads) | scam | Total |
|---|---|---|---|---|
| English | 5,297 | 701 | 701 | 6,699 |
| Hindi | 336 | 0 | 272 | 608 |
| Hinglish | 608 | 6 | 498 | 1,112 |

| Split | safe | spam | scam |
|---|---|---|---|
| train | 4,993 | 565 | 1,177 |
| val (cutoffs set karne ke liye) | 624 | 71 | 147 |
| holdout (andar ka test) | 624 | 71 | 147 |

Milte-julte messages ek hi `group_id` mein hain, aur ek group kabhi do splits mein nahi jaata.

## Sources

| Source | License | Kaise bana | Load | Bache | Note |
|---|---|---|---|---|---|
| [UCI SMS Spam Collection](https://archive.ics.uci.edu/dataset/228) | CC BY 4.0 | Real, UK/Singapore, 2011 | 5,574 | 75 | Kam isliye bache kyunki wahi messages Mendeley mein bhi hain, aur wahan label zyada saaf hai |
| [Mendeley SMS Phishing](https://data.mendeley.com/datasets/f45bkkt8pr) (Mishra, Soni) | CC BY 4.0 | Internet images se text, zyadatar UCI jaisa | 5,971 | 5,425 | smishing = `scam` |
| [anmolshrivastav 14 languages](https://huggingface.co/datasets/anmolshrivastav/scam_ham_india_14_languages) | MIT | Synthetic | 3,000 | 1,179 | Sirf English, Hindi, Hinglish liye |
| [Ridham115 audited](https://huggingface.co/datasets/Ridham115/indian-scam-sms-synthetic-audited) | CC BY 4.0 | LLM-written (Gemini, gpt-oss-120b) | 1,068 | 1,068 | Google/Groq ki output terms bhi lag sakti hain. Zyadatar rows insaan ne nahi padhi |
| [sidzzz07 ScamShield](https://huggingface.co/datasets/sidzzz07/scamshield-dataset): `Synthetic_Tier_C` | MIT | Template se bana | 3,720 | 138 | Same template baar-baar tha |
| sidzzz07 ke andar: [ysangam calls](https://huggingface.co/datasets/ysangam/Indian_Cyber_Scam_PhoneCall_Hinglish_Dataset) | Apache 2.0 | Card par saaf nahi likha; template jaisa dikhta hai, isliye `synthetic` mark | 743 | 112 | Call scripts. Asal mein sirf 41 alag lines thi, har ek ke max 3 version rakhe |
| [carnageiron](https://huggingface.co/datasets/carnageiron/scam-ham-india), asal source [junioralive](https://github.com/junioralive/india-spam-sms-classification) | Apache 2.0 / MIT | Real + synthetic mix | 381 | 292 | Sirf saaf brand ads, label `spam` |
| Hamare digital arrest examples (`data/handmade/digital_arrest.tsv`) | Hamare | Claude (AI) ne likhe | 40 | 40 | 20 English, 20 Hindi |
| Hamare hard safe examples (`data/handmade/hard_safe.tsv`) | Hamare | Claude (AI) ne likhe | 90 | 90 | 30 per language; bank, OTP, courier, school |

## Kya drop kiya aur kyun

- **sidzzz07 ka `Smishing_Dataset` (69,418 rows):** [asal GitHub repo](https://github.com/shaghayegh-hp/Smishing_Dataset) par koi license nahi. Labels bhi keywords se lage hain.
- **sidzzz07 ka `Kaggle_Hindi_Merged` (4,567):** license pata nahi chala, aur text kharab machine translation hai.
- **sidzzz07 ka `UCI` aur `Indian_Telecom` hissa:** ye sources humne alag se liye hain.
- **sidzzz07 ka `Benchmark_Ground_Truth` (45):** source saaf nahi, kuch labels galat lage.
- **carnageiron ke baaki rows:** `spam` label mein scam, ads, OTP aur sarkari safety messages sab mile hue hain.

## Limits (judges ko bhi batana)

1. **Hindi aur Hinglish ke asli messages ab bhi bahut kam hain.** v1 mein Hindi ka ek bhi nahi tha; v3 mein kuch jude. Indian scams zyadatar synthetic hain.
2. Real messages zyadatar purane UK/Singapore English SMS hain, aaj ke Indian SMS jaise nahi.
3. Isliye val/holdout ka score asli duniya se **zyada accha** dikh sakta hai. Bharosa team ke hand-written test par karna hai.
4. **Digital arrest** public data mein lagbhag sirf Hinglish mein tha (2 English, 2 Hindi), isliye 40 examples humne khud jode. Ye real calls nahi hain.
5. Mendeley ke `scam` mein purane ringtone/prize ads bhi hain; 32 bahut milte-julte jodon ke labels alag hain.
6. Masking rules se hoti hai, 100% nahi. Naam sirf "Dear Rahul," jaisi jagah pakde jaate hain. UCI mein kuch gande (adult) messages hain, class mein raw data na dikhayein.
7. Language hamara code guess karta hai. Jin messages mein Hindi ke 1-2 hi shabd hain, woh English gine ja sakte hain.

## Scam types (Phase 2)

1,471 scam messages ko meaning ke hisaab se 16 groups mein baanta (KMeans) aur naam rakhkar 9 types banaye. Source ne type diya ho to wahi rakha, warna cluster ka type.

| other | lottery | kyc | job | digital_arrest | otp | delivery | bill | loan |
|---|---|---|---|---|---|---|---|---|
| 304 | 251 | 181 | 135 | 134 | 134 | 130 | 108 | 94 |

Check: jin unseen messages ka type pehle se pata tha, unme 112 mein se 98 ka cluster type sahi nikla. Kamzor: digital arrest 3/6, other 1/5.

## Dobara banana

```bash
./scripts/download_data.sh && .venv/bin/python scripts/build_data.py
```

Team test set: `data/test/README.md`. Uska text training mein kabhi use nahi hoga.
