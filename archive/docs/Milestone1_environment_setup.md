# Experimental Environment Setup (Milestone 1)

## 1) Python Environment
- Recommended: Python 3.10+
- Create and activate a virtual environment (macOS/Linux):
```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 2) Install Dependencies
- Install from `requirements.txt`:
```bash
pip install -r requirements.txt
```

## 3) Dataset Location
- Place CGM CSV files under `CGMacros/` in the project root.
- Expected file pattern: `CGMacros-<ParticipantID>.csv`
- Participant metadata: `CGMacros/bio.csv`
- The notebook uses `data_root = "/Users/jiayugao/Desktop/AI-READI/CGMacros"` (absolute). You may change it to a relative path, e.g.:
```python
data_root = "CGMacros"
```

## 4) Running the Notebook
- Launch Jupyter:
```bash
jupyter notebook
```
- Open `Milestone1.ipynb` and run all cells.
- The notebook now prints Python and key library versions for reproducibility.

## 5) Library Versions (example output)
The notebook prints versions at runtime, e.g.:
- Python: X.Y.Z
- pandas: A.B.C
- numpy: A.B.C
- matplotlib: A.B.C
- seaborn: A.B.C
- scipy: A.B.C

## 6) Known Issues and Resolutions
- Path errors: Ensure `data_root` points to your `CGMacros/` directory.
- Missing packages: Run `pip install -r requirements.txt`.
- Plot rendering in some environments: If using remote terminals, ensure an interactive backend or save figures to files using `plt.savefig`.

## 7) Reproducibility Notes
- The preprocessing pipeline is deterministic given the same inputs.
- If you change sampling/filters, document parameter changes in the notebook summary section.
