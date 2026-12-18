# Dimensional Change Card Sort (DCCS): a PsychoPy task and analysis in Python

**Course:** Programming for Psychologists

This project is a computer version of the Dimensional Change Card Sort (DCCS) designed to be run on PsychoPy. DCCS is a classic test of how flexibly young children can switch rules. A child sorts picture cards by **shape**, then, the rule is switched and the child is asked to sort based on **color**. The PsychoPy task (`dccs_task.py`) runs the game, saves one row per trial and labels each trial as before or after the rule switch. The analysis comes in two versions that do the same thing: a script (`dccs_analysis.py`) that runs in PsychoPy, and a notebook (`dccs_analysis.ipynb`) that runs in Google Colab. Both clean the merged data, score each child (pass/fail, accuracy, reaction-time switch cost) and draw the figures shown below. No real participants have been tested yet, so the figures in the Results section were made from a **simulated data set** of 60 children. That data set is not included in this repository, and the figures show that the analysis code works, not a finding.

---

## Table of contents

1. [Background](#1-background)
2. [Hypothesis](#2-hypothesis)
3. [Task design](#3-task-design)
4. [Installation](#4-installation)
5. [How to run the experiment](#5-how-to-run-the-experiment)
6. [Data dictionary](#6-data-dictionary)
7. [How to run the analysis](#7-how-to-run-the-analysis)
8. [Results](#8-results)
9. [Repository layout, privacy and limitations](#9-repository-layout-privacy-and-limitations)
10. [References](#references)

---

## 1. Background

**What it measures.** The DCCS is a widely used measure of executive function, and in particular **cognitive flexibility** (also called set-shifting): the ability to drop one rule and follow another for the same objects. Executive function is the set of top-down processes that support goal-directed behavior, and it develops strongly in early childhood (Doebel & Zelazo, 2015).

**The paradigm.** Children see cards that differ on two dimensions (here: object and color). In the **pre-switch** phase they sort by one dimension (shape). In the **post-switch** phase they must sort the *same* cards by the other dimension (color). Before the switch, nearly all children aged 3 and over sort correctly, because they only have to follow one rule. After the switch, performance depends on age: most 3-year-olds keep sorting by the old rule (shape) and so get the new-rule trials wrong, while most 5-year-olds switch to the new rule (color) (Zelazo, 2006; Doebel & Zelazo, 2015). The usual outcome is **pass/fail** on the post-switch phase (in this project: at least 5 of 6 trials correct). Because the task is also run on a computer, reaction times add a second measure, the **switch cost** (how much slower a child is after the switch).

**Why it matters to the field.** The DCCS is quick, works across a wide age range, and is used to track the development of executive function and to study groups where it is impaired (Zelazo, 2006).

---

## 2. Hypothesis

- **H1 (accuracy).** Children are (generally) accurate before the switch at every age, but accuracy **after** the switch increases with age: the proportion of children who pass the post-switch phase (at least 5 of 6 correct) will be lowest in the youngest age group (3 years and under) and highest in the oldest (5 years and over).
- **H2 (speed).** Children will respond more slowly after the switch than before. This switch cost is hypothesized to get smaller with age. Speed is measured on **correct responses only**: for each child, take the **median** reaction time of their correct trials in each phase (switch cost = `rt_post` − `rt_pre`). The switch cost is the median correct post-switch RT minus the median correct pre-switch RT (a positive value means slower after the switch). A child is included if they have at least one correct response after the switch; children with none have no post-switch RT and are left out.

H1 is tested with Figures 1 and 2 (Figure 3 shows two example children); H2 with Figure 4.
H2 predicts mostly positive values, getting closer to 0 as children get older. The columns `rt_pre`, `rt_post` and `switch_cost_s` are in `dccs_child_summary.csv` (see the data dictionary).

---

## 3. Task design

### Stimuli

Two **sorting cards** are shown at the top of the screen: a **pink unicorn** (left) and a **purple star** (right). A **target card** appears at the bottom and matches one sorting card by object and the other by color:

| Target | Looks like | Matches by object | Matches by color |
|---|---|---|---|
| **A** | purple unicorn | left card (unicorn) | right card (purple) |
| **B** | pink star | right card (star) | left card (pink) |

So every target card has **two correct answers that conflict**. Which one is right depends only on the current rule.

### Rules and response keys

The child (or caregiver holding the keyboard for the child) presses a key to say which card the target belongs with.

| Game | Rule | Target A → | Target B → |
|---|---|---|---|
| **Shape game** (pre-switch) | match the **object** | **A** key (left) | **L** key (right) |
| **Color game** (post-switch) | match the **color** | **L** key (right) | **A** key (left) |

| Step | What is on screen | Duration |
|---|---|---|
| 1. Pre-stimulus | The two sorting cards only. There is no separate fixation cross: this fixed interval plays that role. | 1.0 s |
| 2. Stimulus and response | Target card at the bottom. A key press (`A` or `L`) ends the trial. Reaction time is measured from the moment the target appears. | until key press, max 10 s (`MAX_RT`) |
| 3. Movement / feedback | The target card moves (6 small steps of 0.09 s) to the card chosen. **Practice only:** the card goes to the *correct* card and the message **"Well done!"** (green) or **"Oops!"** (red) appears. **Real blocks give no feedback.** If there was no answer in time, nothing moves. | about 0.5 s |
| 4. Gap | Blank white screen before the next trial. | 0.5 s |

Press **Escape** at any point to stop. Data collected so far is saved.

![A practice trial: the target card moves to the matching card and "Well done!" appears](sample/figures/trial_screenshot.png)

### Blocks and number of trials

| Order | Screen text / block | Rule | Trials | Feedback | `block` | `phase` |
|---|---|---|---|---|---|---|
| 1 | Welcome and key instructions | – | – | – | – | – |
| 2 | **Practice** ("Shape game!") | shape | until **2 correct in a row**, at most 10 | yes | `practice` | `practice` |
| 3 | **Shape game** ("Now for real!") | shape | `N_TRIALS` = **6** | no | `shape` | `pre` |
| 4 | **Color game** ("Now we play the COLOR game") | color | `N_TRIALS` = **6** | no | `color` | `post` |
| 5 | **Caregiver questions** (2 yes/no questions, keys `Y` / `N`) | – | – | – | – | – |
| 6 | Thank-you screen | – | – | – | – | – |

- **Scored trials per child: 12** (6 pre-switch + 6 post-switch). Practice trials are saved but excluded from scoring.
- Within each block, half the trials are target A and half are target B, in a **random order** for every child (`SHUFFLE = True`).
- **Pass rule:** at least **5 of 6** post-switch trials correct (`PASS_CUTOFF = 5/6` in `dccs_analysis.py`).
- **Caregiver questions:** (1) *Did the child press the keys by themselves?* (2) *Did you help the child when switching to the color game?* Stored in `cg_pressed_self` and `cg_helped_switch`.
- For quick tests, set `N_TRIALS = 2` at the top of `dccs_task.py`. Set it back to 6 for real sessions.

### Participant IDs and age

On start, a dialog asks for a **participant name**, **birth month** and **birth year**. Age is worked out from the birth month and today's date (the day of the month is not collected, so age can be off by up to a month). Each child gets an anonymous ID (`sub-001`, `sub-002`, ...). A returning child (same name and birth month/year) keeps their ID. Names and birth dates are stored **only** in `private_key/participant_key.csv`, never in the data files.

---

## 4. Installation

| Component | Version used |
|---|---|
| Python (runs the experiment and `dccs_analysis.py`) | **3.10.11**, the Python that comes with PsychoPy |
| PsychoPy | **v2026.1.3** |
| pandas, numpy, matplotlib | the versions that come with PsychoPy (used by the task and the analysis script) |
| Google Colab | accessible here: <https://colab.research.google.com> |

**Get the files.** On the repository page choose **Code > Download ZIP** and unzip it (keep the folder structure as it is).

**Install PsychoPy.** Download PsychoPy (Standalone) from <https://www.psychopy.org/download.html>. It bundles its own Python and every package the task and the analysis script need (`psychopy`, `pandas`, `numpy`, `matplotlib`), so nothing else has to be installed. The experiment and the analysis are both run from PsychoPy (section 5 and section 7, Route 1).

**Google Colab (optional, analysis only).** To run the analysis without PsychoPy, upload `dccs_analysis.ipynb` to <https://colab.research.google.com>, which needs no installation (section 7, Route 2). The experiment itself always needs PsychoPy.

---

## 5. How to run the experiment

1. Open `dccs_task.py` in PsychoPy (**Coder** view).
2. Set PsychoPy's working directory to the repository folder, because the task uses relative folders (`stimuli/`, `data/`, `private_key/`, `merged_data/`). In Coder this is the folder the script is saved in.
3. In the dialog, enter the **participant name** and choose **birth month** and **year**, then click OK.
4. Hand the keyboard to the child (or the caregiver). The game runs through the welcome screen, practice, shape game, color game and the two caregiver questions (the **caregiver** answers `Y` or `N`).
5. When the thank-you screen is dismissed, the session file is finished and the merge step runs.

**What gets written**

| File | Contents | Share on GitHub? |
|---|---|---|
| `data/dccs_<sid>_<YYYYMMDD_HHMM>.csv` | One session, one row per trial. Saved after every trial. | No |
| `merged_data/dccs_data.csv` | All session files stacked, with a `source_file` column. Re-running only adds files not merged before. | No |
| `private_key/participant_key.csv` | Links names and birth dates to `sub-NNN` IDs. | **Never** |

**Stimuli.** The card pictures are included in the repository, in `stimuli/`, named `<color>_<object>.png`:

| File | Used as |
|---|---|
| `pink_unicorn.png` | left sorting card |
| `purple_star.png` | right sorting card |
| `purple_unicorn.png` | target card A |
| `pink_star.png` | target card B |

Each picture is shown at 150 × 150 pixels (`CARD_SIZE`). If a file is missing or misnamed, the task does not crash: it shows the object's name in its color instead, so check that the pictures appear when you run a test session. The pictures were drawn by the author in Canva.

---

## 6. Data dictionary

### Task output: `data/dccs_*.csv` and `merged_data/dccs_data.csv`

One row per trial.

| Column | Type | Values | Meaning |
|---|---|---|---|
| `sid` | text | `sub-001`, `sub-002`, ... | Anonymous participant ID (from `private_key/participant_key.csv`). |
| `age` | text | e.g. `4 years, 9 months` | Age at testing, as text. |
| `age_months` | integer | e.g. `57` | Age at testing in **total months** (years × 12 + months). |
| `block` | text | `practice`, `shape`, `color` | Which part of the task the trial belongs to. |
| `game` | text | `shape`, `color` | The rule in force on this trial. |
| `phase` | text | `practice`, `pre`, `post` | Before or after the rule switch. `pre` = shape game, `post` = color game. |
| `trial` | integer | 1, 2, 3, ... | Trial number **inside its block**, counted after shuffling. |
| `target` | text | `A`, `B` | Which target card was shown (A = purple unicorn, B = pink star). |
| `correct_key` | text | `a`, `l` | The key that was correct on this trial. |
| `key` | text | `a`, `l`, empty | Key pressed. Empty = no answer within `MAX_RT` (a time-out). |
| `rt_s` | number | seconds, 0 to 10, or empty | Reaction time from target onset to key press. Empty on a time-out. |
| `correct` | integer | `1`, `0` | 1 if `key` equals `correct_key`. A time-out counts as 0. |
| `cg_pressed_self` | text | `y`, `n` | Caregiver: did the child press the keys by themselves? Empty if the session ended early. |
| `cg_helped_switch` | text | `y`, `n` | Caregiver: did they help the child switch to the color game? Empty if the session ended early. |
| `session_complete` | integer | `1`, empty | Written as 1 on every row after the thank-you screen. Empty = the session was stopped early. |
| `source_file` | text | file name | **Merged file only.** Which session file the row came from. |

### Missing values and what they mean

Some empty cells are expected, and the analysis treats each kind differently. Both the script and the notebook print how much is missing in the raw data.

| Where | Why it is empty | What the analysis does |
|---|---|---|
| `key`, `rt_s` | **Time-out**: no answer within `MAX_RT` (10 s). | Kept as an **error** (`correct = 0`), but left out of reaction-time medians. |
| `cg_pressed_self`, `cg_helped_switch`, `session_complete` | The session was stopped before the caregiver questions. | The session is treated as **unfinished** and the child is excluded from scoring. |

Nothing is filled in (no imputation). Cases are dropped only for the variables the analysis uses.

### Private file: `private_key/participant_key.csv` (never uploaded)

| Column | Meaning |
|---|---|
| `sid` | Anonymous ID given to this participant. |
| `participant` | Name typed into the start dialog. |
| `dob` | Birth year and month, e.g. `2022-Mar`. |
| `age_formatted` | Age text when first tested. |
| `datestamp` | Date of first session (`YYYYMMDD`). |

### Analysis outputs

**`dccs_cleaned_data.csv`**: one row per *cleaned* trial (practice trials, unfinished sessions and children with too few answered trials removed). It has the task columns above plus:

| Column | Meaning |
|---|---|
| `age_group` | `3 & under` (under 48 months), `4` (48 to 59), `5 & over` (60 and above). |

**`dccs_child_summary.csv`**: one row per child.

| Column | Meaning |
|---|---|
| `sid`, `age_months`, `age_group` | As above. |
| `acc_pre`, `acc_post` | Proportion of answered trials correct before / after the switch. |
| `rt_pre`, `rt_post` | **Median** RT (seconds) of correct trials before / after the switch. |
| `pass_post` | `True` if `acc_post` is at least 5/6. |
| `switch_cost_s` | `rt_post - rt_pre` in seconds. Empty if the child had no correct post-switch trial. |
| `acc_post_z`, `switch_cost_s_z` | z-scores of those two measures across children. |

---

## 7. How to run the analysis

The script `dccs_analysis.py` (PsychoPy) and the notebook `dccs_analysis.ipynb` (Google Colab) read the files the task creates, clean them, score each child and make the four figures. They give the same cleaned data, child summary and figures, and need only pandas, numpy and matplotlib. In the notebook, the cleaning, the scoring and each figure are separate cells, so you can follow the steps one at a time. The notebook also looks at a log transform of the reaction times and writes a cleaning log; the script does not. The **notebook** only asks you to upload the file to analyse. The **script** looks for data in this order:

1. the file named in `USE_FILE` near the top (empty by default);
2. `merged_data/dccs_data.csv`, the merged file the task writes;
3. the session files `data/dccs_<sid>_<time>.csv`, one per session, which it combines itself;

### Route 1: in PsychoPy

1. Open `dccs_analysis.py` in PsychoPy (**Coder** view), saved in the repository folder (the same folder the experiment ran in, so `merged_data/` and `data/` are found).
2. Press **Run**. The script reads the task's files automatically, prints each cleaning decision, saves the figures and then **opens them in windows**. Close the windows to end the script.
3. To analyse a different file, near the top of the script write its path between the quotes of `USE_FILE` (for example `USE_FILE = "some_folder/my_data.csv"`), then press **Run**. The results are written to that file's folder. Change it back to `""` to analyse the task's own data.

### Route 2: Google Colab notebook (no PsychoPy needed)

1. Go to <https://colab.research.google.com>, choose **File > Upload notebook** and upload `dccs_analysis.ipynb`.
2. Choose **Runtime > Run all** (or run the cells one by one, top to bottom).
3. The "Read the data" cell opens a file chooser: choose the file to analyse from your computer, `dccs_data.csv` from the `merged_data/` folder (or several session files from `data/`).
4. The figures appear below their cells and are saved in a `results/` folder in Colab's file panel. The last cell downloads `dccs_cleaned_data.csv`, `dccs_child_summary.csv`, `dccs_cleaning_log.csv` and `figures.zip`, because Colab deletes its files when the session ends.

Upload only the task's data files (they contain `sub-NNN` IDs). **Never upload `private_key/`**, which holds names and birth dates.

### Where the results are saved

| You run | Results are saved in |
|---|---|
| the script on the task's real data | `results/`: `results/figures/`, `results/dccs_cleaned_data.csv`, `results/dccs_child_summary.csv` (made automatically, next to `data/` and `merged_data/`) 

| File (in `results/`, or in the named file's folder) | What it is |
|---|---|
| `figures/fig1_accuracy_by_trial.png` | Accuracy by trial, before vs after the switch, by age group |
| `figures/fig2_pass_rate_by_age.png` | Percentage of children passing the post-switch phase, by age group |
| `figures/fig3_youngest_vs_oldest.png` | Trial-by-trial correct/incorrect responses of the youngest and the oldest child |
| `figures/fig4_switch_cost_by_age.png` | Switch cost against age, one dot per child |
| `dccs_cleaned_data.csv` | Trial-level data, cleaned |
| `dccs_child_summary.csv` | One row per child |
| `dccs_cleaning_log.csv` | **Notebook only.** Every cleaning decision with the numbers from the run (values out of range, time-outs, practice trials, excluded children, outliers, transformations, derived variables) |

(For a named file, the same files are written next to it. In the notebook, the files are saved in a `results/` folder in Colab's file panel and the last cell must be run to download them locally.)

---

## 8. Results

> **Important:** these figures are made from a **simulated data set** (not included in this repository), not from children tested with this task. The patterns below were built into the simulation, so they show that the code works, not a finding. Re-run the script on `merged_data/dccs_data.csv` and replace the text below when real data are available.

### Figure 1: accuracy by trial, before and after the switch

![Accuracy by trial](sample/figures/fig1_accuracy_by_trial.png)

Before the switch, accuracy is near ceiling in all three age groups. After the switch, accuracy stays low for the youngest group (about 15% to 30% per trial), is about 40% to 55% in the 4-year-olds, and is above 80% in the oldest group, with little change across the six post-switch trials. This is the pattern H1 predicts, and it is built into the simulation.

### Figure 2: percentage of children passing, by age group

![Pass rate by age group](sample/figures/fig2_pass_rate_by_age.png)

The share of children who pass (at least 5 of 6 post-switch trials correct) rises with age: 10% of the 3-and-under group (2 of 20), 53% of the 4-year-olds (9 of 17) and 91% of the 5-and-over group (21 of 23). The sample sizes (n) are printed above the bars, and the groups are small, so differences should be read with that in mind. This matches H1.

### Figure 3: the youngest and the oldest child, trial by trial

![Youngest and oldest child, trial by trial](sample/figures/fig3_youngest_vs_oldest.png)

Each dot is one trial (blue = correct, orange = incorrect) and the dashed line marks the rule switch. The youngest child (3 years, 0 months) answers all six shape-game trials correctly and then gets every color-game trial wrong, which means they keep sorting by the old rule. The oldest child (5 years, 11 months) answers all twelve trials correctly. These two children illustrate the pattern behind H1; they are single examples, not evidence on their own, and they come from the simulated sample file.

### Figure 4: switch cost against age

![Switch cost by age](sample/figures/fig4_switch_cost_by_age.png)

Each dot is one child's switch cost (`rt_post` − `rt_pre`), with a fitted line. The median correct reaction time is slower after the switch than before in the two younger groups (about 1.31 s to 1.63 s and 1.21 s to 1.44 s) and almost unchanged in the oldest group (about 1.07 s to 1.08 s). Only 44 of the 60 children appear, because children with no correct post-switch trial have no post-switch reaction time, which removes many of the youngest children. The average switch cost falls from about 0.19 s (3 and under) to 0.09 s (4) to about 0 s (5 and over), and the line slopes downward by roughly 0.1 s per year of age. This matches H2 by construction, so H2 still has to be tested on real data.

---

## 9. Repository layout, privacy and limitations

```
dccs-project/
├── README.md
├── dccs_task.py
├── dccs_analysis.py
├── dccs_analysis.ipynb
├── stimuli/
│   ├── pink_star.png
│   ├── pink_unicorn.png
│   ├── purple_star.png
│   └── purple_unicorn.png
└── sample/
    └── figures/
        ├── fig1_accuracy_by_trial.png
        ├── fig2_pass_rate_by_age.png
        ├── fig3_youngest_vs_oldest.png
        ├── fig4_switch_cost_by_age.png
        └── trial_screenshot.png
```

**Privacy.** The data files contain only `sub-NNN` IDs. `data/`, `merged_data/`, `results/`, `private_key/` and every real data file stay on the computer that ran the experiment and should never be uploaded back into github. No data file is included in the repository: the figures in `sample/figures/` were made from a simulated data set that contains no real participants.

**Limitations.**
- Age is known only to the month (birth day is not collected). 
- There is no fixation cross. The 1.0 s display of the sorting cards before each target is used instead. A fixation cross could be added but was not put in this code since the design of the original experiment does not include such a component. 
- With 6 trials per phase, a child's accuracy can only take 7 values, so pass/fail is the more reliable outcome than accuracy.
- Fast responding on a keyboard is hard for the youngest children, so reaction times are noisy and the `cg_pressed_self` answer matters when deciding whether to trust them. A possible improvement would be utilizing a monitor that has touch screen capacity, however additional code would be required. 
- A counterbalance attempt would deviate from the design this experiment is modeled after. If counterbalance were to be added, it could be demonstrated by switching whether the game types for pre and post switch. In other words, half of the participants would have the color game in the pre-switch and the other half would have the shape game. Additionally, thought would need to be given to whether the practice blocks should follow the pre-switch game or remain as the shape game regardless.
- The possibility to add sounds and other helpful sensory input could be included as later variables to access what level of priming/prompting could possibly alter the results within age bands.

---

## References

-Doebel, S., & Zelazo, P. D. (2015). A meta-analysis of the Dimensional Change Card Sort: Implications for developmental theories and the measurement of executive function in children. *Developmental Review, 38*, 241–268. https://doi.org/10.1016/j.dr.2015.09.001

-Ezekiel, F., Bosma, R., & Morton, J. B. (2013). Dimensional Change Card Sort performance associated with age-related differences in functional
connectivity of lateral prefrontal cortex. *Developmental Cognitive Neuroscience, 5*, 40–50. https://doi.org/10.1016/j.dcn.2012.12.001

-Frye, D., Zelazo, P. D., & Palfai, T. (1995). Theory of mind and rule-based reasoning. *Cognitive Development, 10*(4), 483–527. http://doi.org/10.1016/0885-2014(95)90024-1

-Towse, J. N., Redbond, J., Houston-Price, C. M. T., & Cook, S. (2000). Understanding the Dimensional Change Card Sort: Perspectives from task
success and failure. *Cognitive Development, 15*, 347–365. https://doi.org/10.1016/S0885-2014(00)00021-6

-Zelazo, P. D. (2006). The Dimensional Change Card Sort (DCCS): A method of assessing executive function in children. *Nature Protocols, 1*(1), 297–301.             https://doi.org/10.1038/nprot.2006.46
