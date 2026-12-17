import os
import glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# settings (carried over from dccs_task.py)
LEFT_KEY = "a"
RIGHT_KEY = "l"
MAX_RT = 10

# analysis settings
# Where the data comes from. The task writes one file per session to data/ and merges them into
# merged_data/dccs_data.csv. The script uses, in this order: the file named in USE_FILE below,
# the merged file, or the session files in data/.
USE_FILE = ""  #To analyse a particular file, write its path here, e.g. USE_FILE = "sample/dccs_practice_data.csv". Leave it empty ("") to use the task's own data.
MERGED_FILE = os.path.join("merged_data", "dccs_data.csv")
SESSION_FILES = os.path.join("data", "dccs_*.csv")

# Where the results are saved. With real data they go in results/ (figures in results/figures/).
# If you name a file elsewhere, they go in that file's folder, so a sample file keeps its results to itself
# (sample/dccs_practice_data.csv -> sample/figures/, sample/dccs_cleaned_data.csv, ...).
OUT_FOLDER = os.path.dirname(USE_FILE)
if OUT_FOLDER in ("", "data", "merged_data"):                   # real data: results go in results/
    OUT_FOLDER = "results"
FIG_FOLDER = os.path.join(OUT_FOLDER, "figures")
OUT_CLEANED = os.path.join(OUT_FOLDER, "dccs_cleaned_data.csv")         # one row per cleaned trial
OUT_CHILD = os.path.join(OUT_FOLDER, "dccs_child_summary.csv")    # one row per child

MIN_TRIALS = 3 # answered trials needed in EACH phase (pre and post)
EXCLUDE_INCOMPLETE = True # drop sessions stopped early (session_complete)
PASS_CUTOFF = 5 / 6  # DCCS convention: at least 5 of 6 post-switch trials correct
MAX_PLOT_TRIAL = 6  # only plot the first 6 trials of each phase
AGE_BINS = [0, 48, 60, 200] # months
AGE_LABELS = ["3 & under", "4", "5 & over"]


def parse_age_to_months(text): #example: 4 years, 9 months becomes 57 months
    parts = str(text).replace(",", " ").split()
    try:
        return int(parts[0]) * 12 + int(parts[2])
    except (IndexError, ValueError):
        return np.nan

#read the data
print("\n1. Read the data")


def read_files(paths):
    """Read one or more task files into one table. Session files get a source_file column, like the merge step."""
    tables = []
    for path in paths:
        table = pd.read_csv(path)
        if "source_file" not in table.columns:
            table["source_file"] = os.path.basename(path)
        tables.append(table)
    return pd.concat(tables, ignore_index=True)


if USE_FILE:                                      # 1. the file named in USE_FILE
    if not os.path.isfile(USE_FILE):
        raise FileNotFoundError(f"Cannot find {USE_FILE}.")
    DATA_FILE, raw_df = USE_FILE, read_files([USE_FILE])
elif os.path.isfile(MERGED_FILE):                 # 2. the merged file the task makes
    DATA_FILE, raw_df = MERGED_FILE, read_files([MERGED_FILE])
elif glob.glob(SESSION_FILES):                    # 3. the one-file-per-session files the task makes
    DATA_FILE, raw_df = SESSION_FILES, read_files(sorted(glob.glob(SESSION_FILES)))
else:
    raise FileNotFoundError(f"Cannot find {MERGED_FILE} or any {SESSION_FILES}. Run the experiment first, "
                            "or set USE_FILE near the top to the file you want to analyse.")
print(f"Read {DATA_FILE}: {len(raw_df)} rows, {raw_df['sid'].nunique()} children")

#checks
print("\n2. Checks")
if {"age", "age_months"}.issubset(raw_df.columns):
    age_from_text = raw_df["age"].apply(parse_age_to_months)
    n_mismatch = (raw_df["age_months"].notna() & (raw_df["age_months"] != age_from_text)).sum()
    print(f"{n_mismatch} rows where age_months disagrees with the age text")

checks = {
    "block":       raw_df["block"].isin(["practice", "shape", "color"]),
    "game":        raw_df["game"].isin(["shape", "color"]),
    "phase":       raw_df["phase"].isin(["practice", "pre", "post"]),
    "trial":       raw_df["trial"] >= 1,
    "target":      raw_df["target"].isin(["A", "B"]),
    "correct_key": raw_df["correct_key"].isin([LEFT_KEY, RIGHT_KEY]),
    "key":         raw_df["key"].isin([LEFT_KEY, RIGHT_KEY]) | raw_df["key"].isna(),      # empty key = time-out
    "correct":     raw_df["correct"].isin([0, 1]),
    "rt_s":        raw_df["rt_s"].between(0, MAX_RT) | raw_df["rt_s"].isna(),
}
print("Rows that break the rule, per column:")
print((~pd.DataFrame(checks)).sum().to_string())

#missing data
print("\n3. Missing data and finished sessions")
# Missing data: how much is missing, and where? Some gaps have a known cause (see the README):
# key and rt_s are empty on a time-out, and cg_pressed_self and cg_helped_switch are empty if the session was stopped early.
def missing_table(table):
    missing = table.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)
    if missing.empty:
        return "no missing values"
    return pd.DataFrame({"n_missing": missing, "percent": (missing / len(table) * 100).round(1)}).to_string()

print("Missing values in the raw data:")
print(missing_table(raw_df))

# Time-outs (no key pressed within MAX_RT) are real responses: they stay in the accuracy scores as errors,
# but they have no reaction time. Nothing is filled in, and rows are only left out where the analysis needs them.
print(f"\n{raw_df['key'].isna().sum()} time-out trials (no key pressed) are kept as errors")

# The task writes session_complete = 1 at the very end. Empty means the session was stopped early
if "session_complete" not in raw_df.columns:         # no session in the file has been finished yet
    raw_df["session_complete"] = np.nan
raw_df["session_complete"] = raw_df["session_complete"].fillna(0).astype(bool)
print("Sessions (complete = True):")
print(raw_df.groupby("sid")["session_complete"].first().value_counts().to_string())

#clean the trials
print("\n4. Clean the trials")
cleaned_df = raw_df[raw_df["phase"] != "practice"].copy()                 # drop practice trials
if EXCLUDE_INCOMPLETE:
    cleaned_df = cleaned_df[cleaned_df["session_complete"]]               # drop sessions stopped early

answered = cleaned_df[cleaned_df["key"].notna()]
counts = (answered.groupby(["sid", "phase"]).size().unstack(fill_value=0)
          .reindex(columns=["pre", "post"], fill_value=0))
keep = counts[(counts["pre"] >= MIN_TRIALS) & (counts["post"] >= MIN_TRIALS)].index

dropped = sorted(set(raw_df["sid"].dropna()) - set(keep))
print(f"Kept {len(keep)} children. Dropped {len(dropped)} "
      f"(incomplete session, or too few answered trials in pre or post): {dropped}")
cleaned_df = cleaned_df[cleaned_df["sid"].isin(keep)].copy()                 # keep children with enough answered trials
if cleaned_df.empty:
    raise ValueError("No child has a finished session with enough trials yet, so there is nothing to analyse. "
             "Run a full session of the task first (or set USE_FILE to the sample file).")

#derived variables
print("\n5. Score each child (derived variables)")
cleaned_df["age_group"] = pd.cut(cleaned_df["age_months"], bins=AGE_BINS, labels=AGE_LABELS, right=False)

acc = cleaned_df.pivot_table(index="sid", columns="phase", values="correct", aggfunc="mean")
rt = (cleaned_df[cleaned_df["correct"] == 1]                      # RTs from correct trials only
      .pivot_table(index="sid", columns="phase", values="rt_s", aggfunc="median"))

child_df = (cleaned_df.groupby("sid")
       .agg(age_months=("age_months", "first"), age_group=("age_group", "first"))
       .join(acc.add_prefix("acc_"))
       .join(rt.add_prefix("rt_")))
child_df["pass_post"] = child_df["acc_post"] >= PASS_CUTOFF
child_df["switch_cost_s"] = child_df["rt_post"] - child_df["rt_pre"]
for col in ["acc_post", "switch_cost_s"]:
    child_df[col + "_z"] = (child_df[col] - child_df[col].mean()) / child_df[col].std()
print(child_df.round(2).head(10).to_string())

#figures
print("\n6. Figures")
os.makedirs(FIG_FOLDER, exist_ok=True)
colors = ["tab:blue", "tab:orange", "tab:green"]


def save(fig, name):
    path = os.path.join(FIG_FOLDER, name)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    print("Saved", path)


# Figure 1: accuracy by trial, before vs after the switch, for each age group
acc_trial = (cleaned_df[cleaned_df["trial"] <= MAX_PLOT_TRIAL]
             .groupby(["phase", "age_group", "trial"], observed=True)["correct"].mean().reset_index())
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for ax, phase, title in zip(axes, ["pre", "post"], ["Before the switch", "After the switch"]):
    for label, color in zip(AGE_LABELS, colors):
        d = acc_trial[(acc_trial["phase"] == phase) & (acc_trial["age_group"] == label)]
        ax.plot(d["trial"], d["correct"], marker="o", color=color, label=label)
    ax.set_title(title)
    ax.set_xlabel("Trial in block")
    ax.set_ylim(0, 1.05)
    ax.grid(alpha=0.3)
axes[0].set_ylabel("Proportion correct")
fig.suptitle("Accuracy by trial, before and after the switch")
axes[1].legend(title="Age group", loc="center left", bbox_to_anchor=(1, 0.5))
fig.tight_layout(rect=[0, 0, 1, 0.94])
save(fig, "fig1_accuracy_by_trial.png")

# Figure 2: percentage of children who pass the post-switch phase, by age group
pass_rate = child_df.groupby("age_group", observed=True)["pass_post"].agg(["mean", "count"]).reset_index()
pass_rate["percent"] = pass_rate["mean"] * 100
fig, ax = plt.subplots(figsize=(5, 4.5))
ax.bar(pass_rate["age_group"].astype(str), pass_rate["percent"], color="tab:blue")
for i, r in pass_rate.iterrows():
    ax.text(i, r["percent"] + 2, f"{r['percent']:.0f}%\nn = {int(r['count'])}", ha="center")
ax.set_ylim(0, 115)
ax.set_title("Children passing the post-switch phase,\nby age group")
ax.set_xlabel("Age group (years)")
ax.set_ylabel(f"Children passing (%)\n(>= {PASS_CUTOFF:.0%} correct after the switch)")
ax.grid(axis="y", alpha=0.3)
save(fig, "fig2_pass_rate_by_age.png")

# Figure 3: one example child from the youngest and one from the oldest, trial by trial.
# Each dot is one trial (blue = correct, orange = incorrect); the dashed line marks the rule switch.
trials = cleaned_df.copy()
trials["phase"] = pd.Categorical(trials["phase"], ["pre", "post"], ordered=True)
trials = trials.sort_values(["sid", "phase", "trial"])
trials["n"] = trials.groupby("sid").cumcount() + 1            # trial number across the whole session (practice excluded)
children_by_age = trials.drop_duplicates("sid")
picked = [children_by_age.loc[children_by_age["age_months"].idxmin(), "sid"],
          children_by_age.loc[children_by_age["age_months"].idxmax(), "sid"]]
fig, axes = plt.subplots(2, 1, sharex=True, figsize=(8, 4))
for ax, sid, name in zip(axes, picked, ["Youngest", "Oldest"]):
    d = trials[trials["sid"] == sid]
    ax.scatter(d["n"], d["correct"], s=60, c=np.where(d["correct"] == 1, "tab:blue", "tab:orange"))
    ax.axvline(d.loc[d["phase"] == "pre", "n"].max() + 0.5, ls="--", color="k")   # the rule switch
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["Incorrect", "Correct"])
    ax.set_ylim(-0.3, 1.3)
    ax.set_title(f"{name} child: {sid}, {d['age'].iloc[0]}")
axes[1].set_xlabel("Trial (practice excluded)")
fig.suptitle("Trial-by-trial responses of the youngest and the oldest child")
fig.text(0.5, -0.02, "blue = correct, orange = incorrect, dashed line = rule switch", ha="center")
fig.tight_layout(rect=[0, 0, 1, 0.94])
save(fig, "fig3_youngest_vs_oldest.png")

# Figure 4: switch cost against age (one dot per child). Children with no correct post-switch trial have no RT
sc = child_df.dropna(subset=["age_months", "switch_cost_s"])
fig, ax = plt.subplots(figsize=(6, 4.5))
ax.scatter(sc["age_months"], sc["switch_cost_s"], alpha=0.6)
if len(sc) > 2:
    slope, intercept = np.polyfit(sc["age_months"], sc["switch_cost_s"], 1)
    xs = np.array([sc["age_months"].min(), sc["age_months"].max()])
    ax.plot(xs, intercept + slope * xs, color="tab:blue")
ax.axhline(0, color="k", ls="--", lw=1)
ax.set_title("Switch cost by age")
ax.set_xlabel("Age (months)")
ax.set_ylabel("Switch cost (s) = median RT after the switch - before")
ax.grid(alpha=0.3)
save(fig, "fig4_switch_cost_by_age.png")

#save the cleaned data
print("\n7. Save the cleaned data")
cleaned_df.to_csv(OUT_CLEANED, index=False)
child_df.to_csv(OUT_CHILD)
print(f"Saved {OUT_CLEANED}: {cleaned_df.shape[0]} rows, {cleaned_df.shape[1]} columns")
print(f"Saved {OUT_CHILD}: {child_df.shape[0]} rows, {child_df.shape[1]} columns")

#show the figures
print("\nShowing the figures. Close the windows to finish.")
plt.show()
