# Diagnostic Electroencephalography After Cardiac Arrest: Utilization, Timing, and Clinical Correlates in a Public Intensive Care Database

Gorenshtein A, Adiniaev Y, Omar M, Barash Y, Klang E, Daniel O. Department of Neurology and BRIDGE GenAI Lab, Beth Israel Deaconess Medical Center, Harvard Medical School, Boston, MA, USA. Corresponding author: Alon Gorenshtein, MD (agorensh@bidmc.harvard.edu).

Background. Guidelines recommend EEG after cardiac arrest, but how often it is used in routine care has not been benchmarked against a complete intensive care denominator in a reproducible, publicly available dataset.

Conclusions. Diagnostic EEG was uncommon after cardiac arrest, including among ventilated comatose patients in whom it is most indicated, and tracked organ support rather than neurological specialty care. These findings, from a single academic center with an established EEG service, measure documented utilization, not quality of care, and provide a reproducible within-center benchmark rather than a national estimate.

## Data

This study uses the **MIMIC-IV v3.1** database, available to credentialed users from PhysioNet:

https://physionet.org/content/mimiciv/3.1/

Raw data are **not** included in this repository and cannot be redistributed under the PhysioNet data use agreement. Obtain credentialed access, download the dataset, and set the local data path in `code/config.py` (replace the `/path/to/mimic-iv-3.1` placeholder). 

## Reproducing the analysis

1. Use Python 3.9 or later. Install the scientific stack: `pandas numpy scipy scikit-learn statsmodels` (and `lifelines`, `torch` where the scripts require them).
2. Point the data-path variable at the top of `code/config.py` to your local copy of MIMIC-IV.
3. Run the scripts in `code/` in numeric order (`00_*`, `01_*`, ...). Intermediate and final outputs are written to `./output/`.

## Repository contents

- `code/` — the full analysis pipeline (cohort construction, extraction, statistics, and figures). Local file-system paths have been replaced with `/path/to/...` placeholders.


## Citation

Gorenshtein A, Adiniaev Y, Omar M, Barash Y, Klang E, Daniel O. Diagnostic Electroencephalography After Cardiac Arrest: Utilization, Timing, and Clinical Correlates in a Public Intensive Care Database. 2026.

## License

The code is released under an open-source license on publication.
