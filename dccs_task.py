from psychopy import visual, core, event, gui
from datetime import datetime, date #get todays date
from psychopy.hardware import keyboard
from pathlib import Path
import pandas as pd
import random
import os
import csv
import numpy as np
import glob

#set up
OBJECTS = ['unicorn', 'star']  # the two objects (shape game)
COLORS = ['pink', 'purple']    # the two colors (color game)
IMAGE_FOLDER = 'stimuli'       # images named color_object.png, e.g. purple_start.png
CARD_SIZE = (150, 150)         # size of the pictures in pixels

N_TRIALS = 6                   # trials per rule. Standard DCCS: 6 before and 6 after the switch (pass = 5 of 6 after). Use 2 while testing to run through faster
SHUFFLE = True                 # True = random order for each participant
MAX_RT = 10                    # maximum number of seconds to answer
LEFT_KEY = 'a'
RIGHT_KEY = 'l'

# Block name -> phase label saved in the data. The shape game comes first, then the color game (the switch).
# The analysis compares pre vs post, so the task labels every trial with its phase.
PHASE = {'practice': 'practice', 'shape': 'pre', 'color': 'post'}

kb=keyboard.Keyboard()

#DOB set up
now = datetime.now()
datestamp = datetime.now().strftime("%Y%m%d")

months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun','Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
years = [str(y) for y in range(2026, 2016, -1)] # -1 lists recent years first

#intake window
info = {'participant': '', 'Birth Month': months, 'Birth Year': years}
dlg = gui.DlgFromDict(info, title='Dimensional Change Card Sort Experiment', order=['participant', 'Birth Month', 'Birth Year'])
if not dlg.OK:
    core.quit()

dob_str = f"{info['Birth Year']}-{info['Birth Month']}"
dob = datetime.strptime(dob_str, "%Y-%b").date()

today = date.today()
if dob > today:
    print('The birth month/year is in the future. Please restart and check it.')
    core.quit()
years_old = today.year - dob.year
months_old = today.month - dob.month
if months_old < 0:
    years_old -= 1
    months_old += 12

age_today = f"{years_old} years, {months_old} months"

info['dob'] = dob_str
info['age_formatted'] = f"{years_old} years, {months_old} months"
info['age_years'] = years_old
info['age_months'] = years_old * 12 + months_old   # age in months only

#create file folders
os.makedirs('private_key', exist_ok=True)
os.makedirs('data', exist_ok=True)

key_file = os.path.join('private_key', 'participant_key.csv')
clean_name = info['participant'].strip()
sid = None
is_new_participant = True

#check the single participant_key.csv to see if this participant already has an SID
if os.path.isfile(key_file):
    key_df = pd.read_csv(key_file, dtype=str)
    if not key_df.empty and {'participant', 'dob'}.issubset(key_df.columns):
        match = key_df[
            (key_df['participant'].str.strip().str.lower() == clean_name.lower()) &
            (key_df['dob'].str.strip() == info['dob'])
        ]
    else:
        match = key_df.iloc[0:0]   # empty table: nobody matched
    if not match.empty:
        sid = match.iloc[0]['sid']  # Pull existing SID from key file
        is_new_participant = False
    else:
        sid = f"sub-{len(key_df) + 1:03d}"  # Next sequential SID based on key rows
else:
    sid = "sub-001"  #only happens when setting up first participant

info['sid'] = sid

#Add/append to the single participant_key.csv (if not already in the key)
file_exists = os.path.isfile(key_file)

if is_new_participant:
    with open(key_file, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['sid', 'participant', 'dob', 'age_formatted', 'datestamp'])
        writer.writerow([
            sid,
            clean_name,
            info['dob'],
            info['age_formatted'],
            datestamp
        ])

# Creates an individual anonymized CSV for THIS experiment session using the pulled or generated SID
timestamp = datetime.now().strftime("%Y%m%d_%H%M") #includes time in case participant does more than one run in a day
data_file = os.path.join('data', f"dccs_{sid}_{timestamp}.csv")
data_rows = []
caregiver_answers = {}

win = visual.Window(size=(1500, 900), color='white', units='pix')
message = visual.TextStim(win, text='', color='blue', height=32, wrapWidth=800)

# MAKING THE CARDS
def make_card(color, obj): #Picture card. If the image file is missing, show the object's name in its color
    path = os.path.join(IMAGE_FOLDER, color + '_' + obj + '.png')
    if os.path.exists(path):
        return visual.ImageStim(win, image=path, size=CARD_SIZE)
    return visual.TextStim(win, text=obj, color=color, height=40, bold=True)

# The two sorting cards at the top of the screen
left_card = make_card(COLORS[0], OBJECTS[0])
right_card = make_card(COLORS[1], OBJECTS[1])
left_card.pos = (-200, 150)
right_card.pos = (200, 150)

# The target cards will appear at the bottom
# Each target matches one top card by object and the OTHER top card by color.
targets = {
    'A': make_card(COLORS[1], OBJECTS[0]),   # same object as left, same color as right
    'B': make_card(COLORS[0], OBJECTS[1]),   # same object as right, same color as left
}

# TRIAL LIST
def correct_key(game, target):
    """Which key is right for this card. Shape game: A is left, B is right. Color game: swapped.
    The analysis does not recompute it; it reads the saved correct_key column."""
    if game == 'shape':
        return LEFT_KEY if target == 'A' else RIGHT_KEY
    return RIGHT_KEY if target == 'A' else LEFT_KEY

def make_trials(game, n):
    """Half A targets, half B targets. game is 'shape' or 'color'."""
    trials = []
    for i in range(n):
        target = 'A' if i % 2 == 0 else 'B'
        trials.append({'game': game, 'target': target, 'correct_key': correct_key(game, target)})
    if SHUFFLE:
        random.shuffle(trials)
    for number, trial in enumerate(trials, start=1):   # trial number inside this block, after shuffling
        trial['trial'] = number
    return trials

# HELPER FUNCTIONS

def save_data():
    pd.DataFrame(data_rows).to_csv(data_file, index=False)

def quit_experiment():
    save_data()
    win.close()
    core.quit()

def show_text(text, keys=('space',)):
    """Show a message and wait for one of the keys. Returns the key pressed."""
    message.text = text
    message.draw()
    win.flip()
    pressed = event.waitKeys(keyList=list(keys) + ['escape'])
    if pressed[0] == 'escape':
        quit_experiment()
    return pressed[0]

def draw_cards():
    left_card.draw()
    right_card.draw()

def fly(card, key, text=None):
    #"""Move the card to the left or right top card (1 second)."""
    end_x = -200 if key == LEFT_KEY else 200
    for step in range(1, 7):
        x = end_x * step / 6
        y = -150 + 300 * step / 6
        card.pos = (x, y)
        draw_cards()
        card.draw()
        if text is not None:
            text.draw()
        win.flip()
        core.wait(0.09)

def run_trial(trial, block, feedback):
    """One trial. Returns True if the answer was correct."""
    # 1. top cards only
    draw_cards()
    win.flip()
    core.wait(1)

    # 2. target card appears at the bottom
    card = targets[trial['target']]
    card.pos = (0, -150)
    draw_cards()
    card.draw()
    win.flip()

    # 3. wait for a key and measure the reaction time
    kb.clock.reset()
    event.clearEvents()
    pressed = kb.waitKeys(maxWait=MAX_RT, waitRelease=False, keyList=[LEFT_KEY, RIGHT_KEY, 'escape'])

    if pressed is None:                       # no answer in time
        key, rt, correct = None, None, False
    else:
        key = pressed[0].name
        rt = pressed[0].rt
        if key == 'escape':
            quit_experiment()
        correct = (key == trial['correct_key'])

    # 4. what happens after the answer
    if feedback and key is not None:
        message.text = 'Well done!' if correct else 'Oops!'
        message.color = 'green' if correct else 'red'
        message.pos = (0, -250)
        fly(card, trial['correct_key'],text=message)       # practice: card goes to the correct place
        message.color, message.pos = 'black', (0, 0)
    elif key is not None:
        fly(card, key)   # real game: card goes where the child chose

    win.flip()
    core.wait(0.5)

    # 5. save the trial
    data_rows.append({
        'sid' : info ['sid'],
        'age': info['age_formatted'],
        'age_months': info['age_months'],
        'block': block,
        'game': trial['game'],
        'phase': PHASE[block],
        'trial': trial['trial'],
        'target': trial['target'],
        'correct_key': trial['correct_key'],
        'key': key,
        'rt_s': None if rt is None else rt,
        'correct': int(correct),
    })
    save_data()
    return correct

# PHASES OF THE STUDY
def step_1_welcome():
    show_text('Welcome to the card game!\n\n'
              'Press ' + LEFT_KEY.upper() + ' for the LEFT card and '
              + RIGHT_KEY.upper() + ' for the RIGHT card.\n\nPress SPACE to start.')

def step_2_practice():
    """Shape game with feedback, until 2 correct in a row (max 10 trials)."""
    show_text('Shape game!\nPut each card with the SAME OBJECT.\n\nPress SPACE.')
    in_a_row = 0
    for trial in make_trials('shape', 10):
        if run_trial(trial, 'practice', feedback=True):
            in_a_row += 1
        else:
            in_a_row = 0
        if in_a_row == 2:
            break

def step_3_shape_game():
    """Shape game, no feedback."""
    show_text('Now for real!\nGo as fast as you can.\n\nPress SPACE.')
    for trial in make_trials('shape', N_TRIALS):
        run_trial(trial, 'shape', feedback=False)

def step_4_color_game():
    """Switch to the color game, no feedback."""
    show_text('Well done!\n\nNow we play the COLOR game.\n'
              'Put each card with the SAME COLOR.\n\nPress SPACE.')
    for trial in make_trials('color', N_TRIALS):
        run_trial(trial, 'color', feedback=False)

def step_5_caregiver_questions():
    questions = {
        'cg_pressed_self': 'Did the child press the keys by themselves?',
        'cg_helped_switch': 'Did you help the child when switching to the color game?',
    }
    for col_name, question_text in questions.items():
        answer = show_text('Caregiver:\n' + question_text + '\n\nY = yes     N = no',
                           keys=('y', 'n'))
        caregiver_answers[col_name] = answer

    for row in data_rows:
        row.update(caregiver_answers)
    save_data()

def step_6_seeya():
    show_text('Thank you!\n\nPress SPACE to finish.')
    for row in data_rows:          # mark the session as finished (empty = it was stopped early)
        row['session_complete'] = 1
    save_data()

# RUN THE STUDY - the order of the steps is set here
step_1_welcome()
step_2_practice()
step_3_shape_game()
step_4_color_game()
step_5_caregiver_questions()
step_6_seeya()

#DATA MERGING
folder_path = Path("data")
output_dir  = Path("merged_data")
output_file = output_dir / "dccs_data.csv"

output_dir.mkdir(parents=True, exist_ok=True)

all_files = sorted(folder_path.glob("*.csv"))

def load(file):
    return pd.read_csv(file).assign(source_file=file.name)

if not output_file.exists():
    # No master yet: build it from every file
    new_files = all_files
    dccs_data = pd.DataFrame()
    print("No dccs_data file found. Creating it.")
else:
    # Master exists: find files that aren't in it yet
    dccs_data = pd.read_csv(output_file)
    already_merged = set(dccs_data["source_file"].unique())
    new_files = [f for f in all_files if f.name not in already_merged]
    print(f"dccs_data has {len(already_merged)} files. {len(new_files)} new.")

if new_files:
    new_df = pd.concat([load(f) for f in new_files], ignore_index=True)
    merged_df = pd.concat([dccs_data, new_df], ignore_index=True)
    merged_df.to_csv(output_file, index=False)
    print(f"Added: {[f.name for f in new_files]}")
    print(f"dccs_data now has {len(merged_df)} rows.")
else:
    print("Nothing new to add.")


quit_experiment()