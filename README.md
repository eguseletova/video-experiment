# Video Experiment (oTree)

An oTree survey: a screening task, a short self-introduction video recorded with automatic background blur (Chrome), a choice between sending the video and doing another task, and post-survey questionnaires.

## Run locally

```
pip install -r requirements.txt
otree devserver
```

Open http://localhost:8000/demo and use Google Chrome. The walk-through sessions let you click through without answering. Earlier versions of the study are hidden; set `SHOW_OLD_VERSIONS=1` to show them.

## Configuration

Study-specific details are not stored in this repository. Set them as environment variables, or in a local `study.env` file (git-ignored):

`PROLIFIC_COMPLETION_CODE`, `PROLIFIC_ATTENTION_FAIL_CODE`, `PROLIFIC_TECH_FAIL_CODE`, `CONSENT_INSTITUTIONS`, `CONSENT_STUDY_ID`, `CONSENT_SPONSOR`, `CONSENT_DISCLOSING_INSTITUTION`, `CONSENT_CONTACT_NAME`, `CONSENT_CONTACT_EMAIL`, `CONSENT_IRB_CONTACT`

Videos are uploaded to a Box folder if Box credentials are set (in a git-ignored `box.env`). See the top of `video_upload.py` for setup.

## Deploy

`render.yaml` deploys a free demo on Render (New → Blueprint).
