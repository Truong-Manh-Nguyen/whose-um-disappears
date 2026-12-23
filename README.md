# Whose "um" disappears?

Work in progress. For the same filled pause ("um" or "uh"), do speech recognisers miss it more often when the speaker is not a native English speaker?

No results yet. The protocol is not locked, and the main set stays closed until it is (`src/whose_um/lock.py`).

## Run

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r requirements.lock && uv pip install --no-deps -e .
python -m pytest
python -m whose_um.download data/edacc         # about 7 GB
python -m whose_um.check_counts data/edacc     # must end with ALL COUNTS MATCH
python -m whose_um.check_audio data/edacc
python -m whose_um.run_asr S1 --subset pilot   # S1 to S4, needs a GPU
python -m whose_um.pilot                       # pooled results and the primary system
```

`notebooks/pilot_colab.ipynb` runs the pilot on Google Colab. The mixed-model check needs R with `lme4`.

## Licences

EdAcc is CC BY-SA. CrisperWhisper 2.0 weights are for non-commercial research only.
