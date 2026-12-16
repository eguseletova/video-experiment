from os import environ
from pathlib import Path

# Study-identifying details (consent form contacts, IRB number, Prolific code)
# are NOT stored in this repository. Put them in a local file `study.env`
# (KEY=VALUE lines, git-ignored) or set them as environment variables on the
# server. Missing values show as placeholders.
_env_file = Path(__file__).resolve().parent / 'study.env'
if _env_file.exists():
    for _line in _env_file.read_text().splitlines():
        if '=' in _line and not _line.strip().startswith('#'):
            _k, _v = _line.split('=', 1)
            environ.setdefault(_k.strip(), _v.strip())

def _prolific_url(code_var):
    # Prolific completion codes (same for every pilot version): PROLIFIC_COMPLETION_CODE
    # (finished the study), PROLIFIC_ATTENTION_FAIL_CODE (failed an attention check) and
    # PROLIFIC_TECH_FAIL_CODE (left at the camera/microphone check)
    code = environ.get(code_var)
    if code:
        return f'https://app.prolific.com/submissions/complete?cc={code}'
    return environ.get('PROLIFIC_COMPLETION_URL', 'https://app.prolific.com/')


STUDY = dict(
    completion_url=_prolific_url('PROLIFIC_COMPLETION_CODE'),
    attention_fail_url=_prolific_url('PROLIFIC_ATTENTION_FAIL_CODE'),
    tech_fail_url=_prolific_url('PROLIFIC_TECH_FAIL_CODE'),
    consent_institutions=environ.get('CONSENT_INSTITUTIONS', '[university names]'),
    consent_study_id=environ.get('CONSENT_STUDY_ID', '[IRB study number]'),
    consent_sponsor=environ.get('CONSENT_SPONSOR', '[sponsor]'),
    consent_disclosing_institution=environ.get('CONSENT_DISCLOSING_INSTITUTION', '[university]'),
    consent_contact_name=environ.get('CONSENT_CONTACT_NAME', '[researcher name]'),
    consent_contact_email=environ.get('CONSENT_CONTACT_EMAIL', '[researcher email]'),
    consent_irb_contact=environ.get('CONSENT_IRB_CONTACT', '[IRB office, email and phone]'),
)

APPS = ['intro', 'project', 'stage2', 'post']
OLD_APPS = ['intro', 'screening', 'stage2', 'post']   # earlier designs (separate screening tasks)

COMMON = dict(
    app_sequence=APPS,
    # Prolific completion redirect and consent-form details (see STUDY above)
    **STUDY,
    # Changes with every deploy so browsers load the current scripts (cache busting)
    asset_version=(environ.get('RENDER_GIT_COMMIT') or str(int(__import__('time').time())))[:10],
    # Participants are screened out once they have failed this many attention checks
    # (1 = any failed check). They see the AttentionFailed page, are paid the amount
    # below, and are sent to Prolific with the attention-fail completion code.
    attention_fails_to_exclude=1,
    attention_fail_payment='$0.30',
    # Beliefs about own performance: one belief question is picked at random after
    # the study and pays this prize with a probability that rises with accuracy
    # (binarized scoring rule; see screening.BELIEF_RULE). Second math task: unpaid.
    belief_prize='$1.00',
    # Video-vs-task price list after the send choice: chance that a random row of
    # the list is carried out instead of the participant's own choice.
    vt_mpl_prob=0.05,
    # Anti-cheating: no copy/paste, screen blurs when the window loses focus, etc.
    anti_cheat=True,
    # Send each final video to the server -> Box (see video_upload.py).
    video_upload=True,
    # Walk-through mode: click through without answering (see walkthrough.py).
    walkthrough=False,
    # Stage 1 tasks: any of 'quant' (math / Optimization), 'error' (Error Detection
    # = accuracy), 'comm' (Research Communication). To bring a task back, add it here.
    # Each task adds a badge to the participant's CV. To drop a task, delete it here.
    stage1_tasks=['quant', 'error', 'comm'],
    # Optimization (math) task: guesses per round, and time limit per round in
    # SECONDS (e.g. 45 or 30; None = untimed). The instructions, comprehension
    # questions and timer all follow these two numbers.
    opt_max_guesses=10,
    opt_round_seconds=60,
    # Design: 'project' = current (one work-sample project, one "best fit" video,
    # then send the video or spend more time on the project). Earlier designs:
    # 'fit' (badges + extra math task), 'cv' / 'goals' / 'access' (see OLD_SESSION_CONFIGS)
    prompt_set='project',
    # Project: time for the project, extra time if chosen instead of the video
    # (both in SECONDS), and how many randomly drawn questions' score the
    # recruiter sees (10 = full score).
    project_seconds=600,
    project_extra_seconds=300,
    project_pay_per_correct=0.10,  # bonus per correct project answer (10-minute answers only)
    signal_items=3,
)

SESSION_CONFIGS = [
    dict(
        COMMON,
        name='video_experiment',
        display_name='Video Experiment',
        num_demo_participants=1,
    ),
    dict(
        COMMON,
        name='video_experiment_walkthrough',
        display_name='WALK-THROUGH (no answers required) — Video Experiment',
        num_demo_participants=1,
        walkthrough=True,
    ),
    # Stage 2 only: CV, video and the choice (no upload to Box)
    dict(
        COMMON,
        name='preview_cv_video_choice',
        display_name='PREVIEW: CV + video + choice (Stage 2 only)',
        app_sequence=['stage2'],
        num_demo_participants=1,
        walkthrough=True,
        video_upload=False,
        preview_pages=True,
    ),
]

# ---------------------------------------------------------------------------
# Earlier versions, hidden from the admin panel. To bring them back, set the
# environment variable SHOW_OLD_VERSIONS=1 (locally or on Render) and restart.
# They use the original settings: all three Stage 1 tasks, 15 untimed guesses.
OLD = dict(COMMON, app_sequence=OLD_APPS, stage1_tasks=['quant', 'error', 'comm'], opt_max_guesses=15,
           opt_round_seconds=None, num_demo_participants=1)
# the badge design (Dec 2026): three screening tasks with skill badges, one video,
# then send it or do a second math task
OLD_FIT = dict(COMMON, app_sequence=OLD_APPS, prompt_set='fit', num_demo_participants=1)
PREVIEW = dict(app_sequence=['stage2'], walkthrough=True, video_upload=False, preview_pages=True)
OLD_SESSION_CONFIGS = [
    dict(OLD_FIT, name='old_v4_badges', display_name='OLD Version 4: skill badges + second math task'),
    dict(OLD_FIT, name='old_v4_badges_walkthrough', display_name='OLD WALK-THROUGH Version 4', walkthrough=True),
    dict(OLD, name='old_v1_cv', display_name='OLD Version 1: CV prompts (3 videos)', prompt_set='cv'),
    dict(OLD, name='old_v2_goals', display_name='OLD Version 2: goal prompts (3 videos)', prompt_set='goals'),
    dict(OLD, name='old_v3_access', display_name='OLD Version 3: video first vs. profile first (1 video)',
         prompt_set='access'),
    dict(OLD, name='old_v1_cv_walkthrough', display_name='OLD WALK-THROUGH Version 1', prompt_set='cv',
         walkthrough=True),
    dict(OLD, name='old_v2_goals_walkthrough', display_name='OLD WALK-THROUGH Version 2', prompt_set='goals',
         walkthrough=True),
    dict(OLD, name='old_v3_access_walkthrough', display_name='OLD WALK-THROUGH Version 3', prompt_set='access',
         walkthrough=True),
    dict(OLD, **PREVIEW, name='old_preview_v3_video_first', display_name='OLD PREVIEW Version 3: video first',
         prompt_set='access', access_treatment='video_first'),
    dict(OLD, **PREVIEW, name='old_preview_v3_profile_first', display_name='OLD PREVIEW Version 3: profile first',
         prompt_set='access', access_treatment='resume_access'),
    dict(OLD, **PREVIEW, name='old_preview_v1_cv', display_name='OLD PREVIEW Version 1: CV prompts',
         prompt_set='cv'),
    dict(OLD, **PREVIEW, name='old_preview_v2_goals', display_name='OLD PREVIEW Version 2: goal prompts',
         prompt_set='goals'),
]
SHOW_OLD_VERSIONS = environ.get('SHOW_OLD_VERSIONS') == '1'
if SHOW_OLD_VERSIONS:
    SESSION_CONFIGS += OLD_SESSION_CONFIGS

SESSION_CONFIG_DEFAULTS = dict(
    real_world_currency_per_point=1.00, participation_fee=3.00, doc=""
)

PARTICIPANT_FIELDS = [
    'workerid',         # Qualtrics embedded data "workerid" (random ID 10000-10322)
    'attention_fails',  # number of failed attention checks
    'quant_pct',        # Quantitative Analysis score 0-100 (shown on the participant's profile)
    'error_score',      # Attention to Detail score 0-10 (shown on the participant's profile)
]
SESSION_FIELDS = []

# Prolific study URL for each version:
# https://<server>/room/<room name>?participant_label={{%PROLIFIC_PID%}}
# For the CV avatar, run one Prolific study per screened sex and add a tag:
#   ...participant_label={{%PROLIFIC_PID%}}_f   (women)   /   ..._m   (men)
ROOMS = [dict(name='video_experiment', display_name='Video Experiment (Prolific)')]
if SHOW_OLD_VERSIONS:
    ROOMS += [dict(name=f'old_{n}', display_name=f'OLD {n} (Prolific)')
              for n in ['v1_cv', 'v2_goals', 'v3_access']]

LANGUAGE_CODE = 'en'
REAL_WORLD_CURRENCY_CODE = 'USD'
USE_POINTS = False

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = environ.get('OTREE_ADMIN_PASSWORD')

DEMO_PAGE_INTRO_HTML = """
oTree reproduction of the Qualtrics survey <i>Video Experiment</i>.
"""

SECRET_KEY = environ.get('OTREE_SECRET_KEY', 'local-development-only')

INSTALLED_APPS = ['otree']
