#!/bin/bash
# Download the raw datasets, pinned to the exact versions used here.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/raw
cd data/raw
mkdir -p uci mendeley anmol scamshield ridham carnageiron imc scamshield_sms finndot bolewara roman_urdu
HF=https://huggingface.co/datasets
get() { curl -fsSL "$1" -o "$2"; }
pids=()
get https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip uci/uci.zip & pids+=($!)
get https://data.mendeley.com/public-api/zip/f45bkkt8pr/download/1 mendeley/all.zip & pids+=($!)
get $HF/anmolshrivastav/scam_ham_india_14_languages/resolve/34e2c413aefd2e8f2a6e93177a155f29733290a5/scam_ham_india_14_languages.csv anmol/data.csv & pids+=($!)
for f in train val test; do
  get $HF/sidzzz07/scamshield-dataset/resolve/059dee884476a45e380808e68d09e74baff67291/$f.jsonl scamshield/$f.jsonl & pids+=($!)
done
get $HF/Ridham115/indian-scam-sms-synthetic-audited/resolve/45e92c38ba20e973ef3ff5d1893a0a710f622018/data/synthetic_audited.csv ridham/data.csv & pids+=($!)
get $HF/carnageiron/scam-ham-india/resolve/3034b86e21ec64e13f374be89742cb8b2bebcbbb/scam_hum_india.csv carnageiron/data.csv & pids+=($!)
get https://raw.githubusercontent.com/reportsmishing/Smishing-Dataset-IMC25/a6175560b57387199871e51fbef6bc523d2516b4/dataset/final_dataset_output.csv imc/data.csv & pids+=($!)
for f in train val test; do
  get $HF/rasheq/scam-shield-sms/resolve/596ea9aab799041e8629e77b22e43909c008bc36/$f.csv scamshield_sms/$f.csv & pids+=($!)
done
# v4 try only (finndot is pinned). scripts/add_web_data.py also needs bolewara/rows.json and roman_urdu/ru.csv,
# which were saved by hand from the pages linked in DATA.md.
get $HF/finndot/finnai-slm-data-v3/resolve/8d3da0177a7e23361cf87de9d716c62ee6bf4058/train.jsonl finndot/train.jsonl & pids+=($!)
for p in "${pids[@]}"; do wait "$p"; done
mkdir -p uci/x mendeley/x
unzip -qo uci/uci.zip -d uci/x
unzip -qo mendeley/all.zip -d mendeley/x
unzip -qo mendeley/x/*/Dataset_5971.zip -d mendeley/x
echo "All datasets downloaded."
