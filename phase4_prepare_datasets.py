"""Utility script to prepare Phase 4 datasets.

Outputs:
- outputs/phase4/phase4_ppgr_all.parquet
- outputs/phase4/phase4_gt_baseline_all.parquet
- outputs/phase4/phase4_ppgr_{train,val,test}.parquet
- outputs/phase4/phase4_gt_baseline_{train,val,test}.parquet
- outputs/phase4/phase4_participant_splits.csv
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parent
DATA_ROOT = ROOT / "CGMacros"
OUTPUT_DIR = ROOT / "outputs" / "phase4"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PHASE3_EVENTS_PATH = ROOT / "phase3_detection_events_all.csv"
PHASE3_FEATURES_PATH = ROOT / "phase3_ppgr_features_all.csv"

RAW_GT_COLS = {
    "Timestamp": "timestamp",
    "Meal Type": "meal_type",
    "Calories": "calories",
    "Carbs": "carbs",
    "Protein": "protein",
    "Fat": "fat",
    "Fiber": "fiber",
    "Amount Consumed": "amount_consumed",
    "Image path": "image_path",
}


def load_ppgr_events() -> pd.DataFrame:
    features = pd.read_csv(
        PHASE3_FEATURES_PATH,
        parse_dates=["event_time", "peak_time"],
    )
    events = pd.read_csv(
        PHASE3_EVENTS_PATH,
        parse_dates=["event_time"],
    )
    protected_cols = {"event_time", "participant_id"}
    duplicate_cols = [
        c for c in events.columns if c in features.columns and c not in protected_cols
    ]
    events = events.drop(columns=duplicate_cols, errors="ignore")
    merged = features.merge(events, on=["event_time", "participant_id"], how="left", suffixes=("", "_evt"))
    if "is_true_meal_evt" in merged.columns:
        merged["is_true_meal"] = merged["is_true_meal"].combine_first(merged["is_true_meal_evt"])
        merged = merged.drop(columns=["is_true_meal_evt"])
    merged["participant_id"] = merged["participant_id"].astype(str).str.zfill(3)
    merged = merged.sort_values(["participant_id", "event_time"]).reset_index(drop=True)
    return merged


def load_raw_gt_meals() -> pd.DataFrame:
    records: List[Dict] = []
    for csv_path in sorted(DATA_ROOT.glob("CGMacros-*.csv")):
        pid = csv_path.stem.split("-")[-1]
        pid = pid.zfill(3)
        df = pd.read_csv(csv_path)
        df.columns = [c.strip() for c in df.columns]
        if "Timestamp" not in df.columns or "Meal Type" not in df.columns:
            continue
        meal_mask = df["Meal Type"].notna() & (df["Meal Type"].astype(str).str.strip() != "")
        if not meal_mask.any():
            continue
        available_cols = [c for c in RAW_GT_COLS.keys() if c in df.columns]
        meal_df = df.loc[meal_mask, available_cols].copy()
        meal_df = meal_df.rename(columns={k: RAW_GT_COLS[k] for k in available_cols})
        meal_df["participant_id"] = pid
        meal_df["timestamp"] = pd.to_datetime(meal_df["timestamp"], errors="coerce")
        numeric_cols = ["calories", "carbs", "protein", "fat", "fiber", "amount_consumed"]
        for col in numeric_cols:
            if col in meal_df.columns:
                meal_df[col] = pd.to_numeric(meal_df[col], errors="coerce")
            else:
                meal_df[col] = np.nan
        meal_df["meal_type"] = meal_df["meal_type"].astype(str).str.strip().replace({"nan": None, "": None})
        meal_df = meal_df.dropna(subset=["timestamp"])
        meal_df["day"] = meal_df["timestamp"].dt.date
        meal_df["hour"] = meal_df["timestamp"].dt.hour
        meal_df["weekday"] = meal_df["timestamp"].dt.dayofweek
        meal_df["is_big_meal_carb30"] = meal_df["carbs"].ge(30)
        meal_df["is_big_meal_delta30"] = False  # Placeholder (PPGR delta not known in raw GT)
        records.append(meal_df)
    if not records:
        raise RuntimeError("No meal logs found in CGMacros directory.")
    gt_df = pd.concat(records, ignore_index=True)
    gt_df = gt_df.sort_values(["participant_id", "timestamp"]).reset_index(drop=True)
    return gt_df


def attach_gt_metadata(ppgr_df: pd.DataFrame, gt_df: pd.DataFrame, tolerance_minutes: int = 60) -> pd.DataFrame:
    merged = pd.merge_asof(
        ppgr_df.sort_values("event_time"),
        gt_df.sort_values("timestamp"),
        left_on="event_time",
        right_on="timestamp",
        by="participant_id",
        direction="nearest",
        tolerance=pd.Timedelta(minutes=tolerance_minutes),
        suffixes=("", "_gt"),
    )
    merged["matched_gt_time_diff_min"] = (
        (merged["event_time"] - merged["timestamp"]).abs() / pd.Timedelta(minutes=1)
    )
    column_renames = {
        "timestamp": "matched_meal_time",
        "meal_type": "matched_meal_type",
        "calories": "matched_calories",
        "carbs": "matched_carbs",
        "protein": "matched_protein",
        "fat": "matched_fat",
        "fiber": "matched_fiber",
        "amount_consumed": "matched_amount_consumed",
        "day_gt": "matched_day",
        "hour": "matched_hour",
        "weekday": "matched_weekday",
        "is_big_meal_carb30": "matched_is_big_meal_carb30",
    }
    merged = merged.rename(columns=column_renames)
    # Drop helper columns that still have _gt suffix duplicates
    to_drop = [col for col in merged.columns if col.endswith("_gt") and col not in column_renames.values()]
    merged = merged.drop(columns=to_drop)
    return merged


def assign_participant_splits(participants: List[str]) -> Dict[str, str]:
    participants = sorted(set(participants))
    if len(participants) < 2:
        return {p: "train" for p in participants}
    n_splits = min(5, len(participants))
    gkf = GroupKFold(n_splits=n_splits)
    participant_array = np.array(participants)
    fold_assignments = {}
    dummy_X = np.zeros(len(participant_array))
    for fold_idx, (_, test_idx) in enumerate(gkf.split(dummy_X, groups=participant_array)):
        for idx in test_idx:
            fold_assignments[participant_array[idx]] = fold_idx
    split_map = {}
    for pid, fold in fold_assignments.items():
        if fold == 0:
            split_map[pid] = "test"
        elif fold == 1:
            split_map[pid] = "val"
        else:
            split_map[pid] = "train"
    return split_map


def apply_splits(df: pd.DataFrame, split_map: Dict[str, str], participant_col: str = "participant_id") -> pd.DataFrame:
    df = df.copy()
    df["split"] = df[participant_col].map(split_map).fillna("train")
    return df


def save_split_files(df: pd.DataFrame, prefix: str) -> None:
    df.to_parquet(OUTPUT_DIR / f"{prefix}_all.parquet", index=False)
    for split in ["train", "val", "test"]:
        subset = df[df["split"] == split]
        if subset.empty:
            continue
        subset.to_parquet(OUTPUT_DIR / f"{prefix}_{split}.parquet", index=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare Phase 4 datasets")
    parser.add_argument("--tolerance", type=int, default=60, help="Matching tolerance in minutes for GT attachment")
    args = parser.parse_args()

    print("Loading Phase 3 PPGR events...")
    ppgr_df = load_ppgr_events()
    print(f"Loaded {len(ppgr_df)} PPGR events from Phase 3 outputs.")

    print("Loading raw meal logs (GT baseline)...")
    gt_df = load_raw_gt_meals()
    print(f"Loaded {len(gt_df)} raw meal log entries across {gt_df['participant_id'].nunique()} participants.")

    print("Attaching GT metadata to PPGR events...")
    ppgr_with_gt = attach_gt_metadata(ppgr_df, gt_df, tolerance_minutes=args.tolerance)
    print("Computing participant splits...")
    split_map = assign_participant_splits(list(set(ppgr_with_gt["participant_id"])) )
    split_df = pd.DataFrame(
        sorted(split_map.items()), columns=["participant_id", "split"]
    )
    split_df.to_csv(OUTPUT_DIR / "phase4_participant_splits.csv", index=False)

    print("Applying splits to PPGR dataset...")
    ppgr_with_gt = apply_splits(ppgr_with_gt, split_map)
    print("Applying splits to raw GT baseline dataset...")
    gt_with_splits = apply_splits(gt_df, split_map)

    print("Saving parquet files...")
    save_split_files(ppgr_with_gt, "phase4_ppgr")
    save_split_files(gt_with_splits, "phase4_gt_baseline")
    print("Phase 4 datasets saved to outputs/phase4/.")


if __name__ == "__main__":
    main()
 