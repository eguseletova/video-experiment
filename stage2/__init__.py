from otree.api import *
import random
import walkthrough
import video_upload
import badges
from screening import optimization as opt
from project import data as pdata

doc = """
Current design (prompt_set 'fit'): CV with task badges + ONE video ("why you
are the best fit"), then the option to do another math task instead of sending
the video (recruiter then sees the CV only, with an extra badge), the choice,
the extra task if chosen, and the reason for the choice.

Earlier versions ('cv', 'goals', 'access'):
Stage 2: Resume + three video introductions (A, B, C), each answering a
different prompt, recorded with automatic background blur (max 1 minute,
max 2 re-recordings each). After all three videos: hiring likelihood per
video, then a ranking of the three videos. Then the participant chooses ONE
video to send (video_sent),
followed by a multiple price list (MPL) eliciting willingness to pay to send
an ADDITIONAL video.

Video is purely cosmetic for now: recordings never leave the participant's
browser (kept in the browser's IndexedDB only so they can be replayed on the
choice page). Nothing is uploaded to the oTree server.
"""


class C(BaseConstants):
    NAME_IN_URL = 'stage2'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1
    VIDEO_MAX_SECONDS = 60
    VIDEO_MAX_TAKES = 3  # 1 original recording + 2 re-recordings
    # Video prompts per study version (session config 'prompt_set')
    PROMPT_SETS = {
        # Current design ('project'): one video, then the option to spend more time
        # on the Stage 1 project instead of sending it.
        'project': {
            'a': 'Explain why you are the best fit for this job.',
        },
        # Earlier design: one video, then the option to do another math task
        # instead of sending it (see the 'fit' pages below).
        'fit': {
            'a': 'Explain why you are the best fit for this job.',
        },
        'cv': {
            'a': 'Tell the recruiter about one of the skills presented in your CV.',
            'b': 'Tell the recruiter something they would not be able to tell from your CV.',
            'c': 'Tell the recruiter why you would be a good fit for this role.',
        },
        'goals': {
            'a': 'Your goal is to appear competent.',
            'b': 'Your goal is to appear likeable.',
            'c': 'Your goal is to be hired.',
        },
    }
    # Treatment version (prompt_set 'access'), between subjects: each participant
    # records ONE video, randomly told either that the employer sees the video
    # first or that the employer already has their profile. Same goal (be hired).
    # Session config 'access_treatment' can fix the condition (used by previews).
    ACCESS_PROMPTS = {
        'video_first': 'Your goal is to be hired by the employer. Record a video of up to one minute. '
                       'Remember that the employer will watch your video first, and will then decide '
                       'whether to look at your profile.',
        'resume_access': 'Your goal is to be hired by the employer. Record a video of up to one minute. '
                         'Remember that the employer already has access to your profile and will watch '
                         'your video alongside it.',
    }
    # Badges on the participant's CV ('fit' version): one per completed task.
    # key: (icon, label, colour class). 'extra' = the optional second math task.
    BADGES = badges.BADGES  # see badges.py
    # Video-vs-task price list ('fit' version). Each row: send video vs. do the
    # math task, with a bonus added to one side. Positive = bonus if the video is
    # sent; negative = bonus if the task is done. Ordered from most to least
    # attractive for the video, so a consistent participant switches once.
    VT_MPL_BONUSES = [1.00, 0.75, 0.50, 0.25, 0.00, -0.25, -0.50, -0.75, -1.00]
    # MPL: price (USD) of sending one additional video, one row per price
    MPL_PRICES = [0.00, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.00]
    # Comprehension check: (field, question, choices, correct)
    COMPREHENSION = [
        ('comp_1', 'How many videos will you record?',
         [[1, '1'], [2, '2'], [3, '3'], [4, '4']], 3),
        ('comp_2', 'What is the maximum length of each video?',
         [[1, '30 seconds'], [2, '1 minute'], [3, '2 minutes'], [4, '5 minutes']], 2),
        ('comp_3', 'How many times can you re-record each video?',
         [[1, 'Not at all'], [2, 'Once'], [3, 'Up to 2 times'], [4, 'As many times as I like']], 3),
        ('comp_4', 'Which of the following should you NOT include in your videos?',
         [[1, 'Information about your skills'],
          [2, 'Your full name, contact information, or age'],
          [3, 'Why you would be a good fit for the role']], 2),
    ]


class Subsession(BaseSubsession):
    pass


def creating_session(subsession: Subsession):
    prob = subsession.session.config.get('vt_mpl_prob', 0.05)
    for p in subsession.get_players():
        p.vt_mpl_selected = random.random() < prob
        p.vt_mpl_row = random.randint(1, len(C.VT_MPL_BONUSES))
        p.hidden_score = bool(subsession.session.config.get('hidden_score', False))
        p.prompt_set = subsession.session.config.get('prompt_set', 'cv')
        if p.prompt_set == 'access':
            p.access_treatment = (subsession.session.config.get('access_treatment')
                                  or random.choice(['video_first', 'resume_access']))


class Group(BaseGroup):
    pass


def hire_belief_field(letter):
    return models.IntegerField(
        label=f'How likely do you think you will be hired if the recruiter only saw Video {letter.upper()}?',
        min=0,
        max=100,
    )


def comp_field(i):
    _, q, choices, _ = C.COMPREHENSION[i]
    return models.IntegerField(label=q, choices=choices, widget=widgets.RadioSelect)


def vt_field():
    return models.StringField(choices=[['video', 'Send video'], ['task', 'Do the math task']],
                              widget=widgets.RadioSelectHorizontal)


def mpl_field(price):
    return models.IntegerField(
        label=f'${price:.2f}',
        choices=[[1, f'Pay ${price:.2f} and send an additional video'], [0, 'Do not send an additional video']],
    )


def rank_field(letter):
    return models.IntegerField(
        label=f'Rank of Video {letter.upper()} (1 = most likely to get you hired)',
        choices=[1, 2, 3],
    )


class Player(BasePlayer):
    prompt_set = models.StringField(doc="Video prompt version: 'cv' or 'goals'")

    # Comprehension check
    comp_1 = comp_field(0)
    comp_2 = comp_field(1)
    comp_3 = comp_field(2)
    comp_4 = comp_field(3)
    comp_failed_attempts = models.IntegerField(initial=0)

    # Name or alias used in the videos
    # treatment version: condition (video_first / resume_access)
    access_treatment = models.StringField(blank=True)

    video_name = models.StringField(
        label='Please enter the name or alias you would like to use in your videos.'
    )

    # Per video: recording made? length of final take (s), number of takes
    video_a_recorded = models.BooleanField(blank=True)
    video_b_recorded = models.BooleanField(blank=True)
    video_c_recorded = models.BooleanField(blank=True)
    video_a_seconds = models.FloatField(blank=True)
    video_b_seconds = models.FloatField(blank=True)
    video_c_seconds = models.FloatField(blank=True)
    video_a_takes = models.IntegerField(blank=True)
    video_b_takes = models.IntegerField(blank=True)
    video_c_takes = models.IntegerField(blank=True)
    # Set by the server once the final take reached the oTree server (it is then
    # forwarded to Box in the background; see video_upload.py), and the file name
    video_a_uploaded = models.BooleanField(blank=True)
    video_b_uploaded = models.BooleanField(blank=True)
    video_c_uploaded = models.BooleanField(blank=True)
    video_a_file = models.StringField(blank=True)
    video_b_file = models.StringField(blank=True)
    video_c_file = models.StringField(blank=True)

    # Beliefs after all three videos: hiring likelihood per video (0-100 %) ...
    hire_belief_a = hire_belief_field('a')
    hire_belief_b = hire_belief_field('b')
    hire_belief_c = hire_belief_field('c')
    # ... and ranking if the recruiter only saw one video (1 = most likely hired)
    rank_a = rank_field('a')
    rank_b = rank_field('b')
    rank_c = rank_field('c')

    # Which single video the participant chose to send
    video_sent = models.StringField(choices=[['a', 'Video A'], ['b', 'Video B'], ['c', 'Video C']])

    # MPL: willingness to pay to send an ADDITIONAL video (1 = pay & send, 0 = don't)
    mpl_1 = mpl_field(C.MPL_PRICES[0])
    mpl_2 = mpl_field(C.MPL_PRICES[1])
    mpl_3 = mpl_field(C.MPL_PRICES[2])
    mpl_4 = mpl_field(C.MPL_PRICES[3])
    mpl_5 = mpl_field(C.MPL_PRICES[4])
    mpl_6 = mpl_field(C.MPL_PRICES[5])
    mpl_7 = mpl_field(C.MPL_PRICES[6])
    mpl_8 = mpl_field(C.MPL_PRICES[7])
    mpl_9 = mpl_field(C.MPL_PRICES[8])
    mpl_10 = mpl_field(C.MPL_PRICES[9])
    mpl_11 = mpl_field(C.MPL_PRICES[10])
    mpl_max_wtp = models.FloatField(
        doc='Highest price at which the participant chose to pay (None if never).', blank=True
    )
    # ---- 'fit' version: send the video, or do another math task instead ----
    send_choice = models.StringField(
        label='What would you like to do?',
        choices=[  # (the 'project' design uses send_choice_choices below)
            ['video', 'Send my video. The recruiter will evaluate me based on my CV and my video.'],
            ['task', 'Complete another math task instead. My video will not be sent, and the recruiter '
                     'will evaluate me based on my CV only (with the extra badge).'],
        ],
        widget=widgets.RadioSelect,
    )
    # Video-vs-task price list: answers per row ('video'/'task'), whether a row is
    # carried out (vt_mpl_selected, drawn at session start) and which one, the
    # resulting bonus, and what actually happens (final_choice).
    vt_mpl_1 = vt_field(); vt_mpl_2 = vt_field(); vt_mpl_3 = vt_field()
    vt_mpl_4 = vt_field(); vt_mpl_5 = vt_field(); vt_mpl_6 = vt_field()
    vt_mpl_7 = vt_field(); vt_mpl_8 = vt_field(); vt_mpl_9 = vt_field()
    vt_mpl_selected = models.BooleanField()
    vt_mpl_row = models.IntegerField()
    vt_mpl_bonus = models.FloatField(blank=True)
    vt_mpl_switch_bonus = models.FloatField(blank=True,
        doc='Video-side bonus at the first row where the task is chosen (None = always video).')
    final_choice = models.StringField(blank=True)
    # 'project' design: answers after the extra minutes (if the participant
    # worked more), final score (0-10), and the score on the randomly drawn
    # questions that the recruiter sees (noisy signal)
    f_q1 = models.StringField(blank=True); f_q2 = models.StringField(blank=True)
    f_q3 = models.StringField(blank=True); f_q4 = models.StringField(blank=True)
    f_q5 = models.StringField(blank=True); f_q6 = models.StringField(blank=True)
    f_q7 = models.StringField(blank=True); f_q8 = models.StringField(blank=True)
    f_q9 = models.StringField(blank=True); f_q10 = models.StringField(blank=True)
    f_q11 = models.StringField(blank=True); f_q12 = models.StringField(blank=True)
    project_score_start = models.IntegerField(blank=True)
    project_answered_final = models.IntegerField(blank=True)
    project_steps_final = models.StringField(blank=True)  # badges earned, e.g. "p_analysis,p_stats"
    project_score_final = models.IntegerField(blank=True)
    signal_items = models.StringField(blank=True)
    signal_score = models.IntegerField(blank=True)
    # Variant: the Math Skill II badge carries the second-task score, which the
    # recruiter sees but the participant does not (session config 'hidden_score';
    # in walk-through mode it can be switched on/off on the DemoToggle page).
    hidden_score = models.BooleanField(
        blank=True, label='Show the hidden-score version?',
        choices=[[False, 'OFF: standard version'],
                 [True, 'ON: Math Skill II badge shows a score the recruiter sees but the participant does not']],
        widget=widgets.RadioSelect)
    choice_reason = models.LongStringField(label='Please explain in 2–3 sentences why you made this choice.')
    # extra math task = one more Optimization round (function opt.EXTRA_FUNCTION)
    extra_function = models.StringField(blank=True)
    extra_guesses = models.LongStringField(blank=True)
    extra_final = models.FloatField(blank=True)
    extra_final_value = models.FloatField(blank=True)
    extra_score = models.FloatField(blank=True)
    extra_timed_out = models.BooleanField(blank=True)
    extra_focus_lost = models.IntegerField(blank=True)
    extra_copy_paste = models.IntegerField(blank=True)

    mpl_extra_video = models.StringField(
        label='If you send an additional video, which one would you send?',
        widget=widgets.RadioSelect,
    )


LETTERS = ['a', 'b', 'c']
MPL_FIELDS = [f'mpl_{i + 1}' for i in range(len(C.MPL_PRICES))]
COMP_FIELDS = [c[0] for c in C.COMPREHENSION]


def mpl_extra_video_choices(player: Player):
    return [[l, f'Video {l.upper()}'] for l in LETTERS if l != player.field_maybe_none('video_sent')]


def is_access(player):
    return player.session.config.get('prompt_set', 'cv') == 'access'


def is_fit(player):
    return player.session.config.get('prompt_set', 'cv') == 'fit'


def is_project(player):
    return player.session.config.get('prompt_set', 'cv') == 'project'


def has_choice(player):
    """Designs with the send-video-or-work-more choice."""
    return is_fit(player) or is_project(player)


def chose_task(player):
    """What actually happens: the participant's choice, or the price-list row."""
    return has_choice(player) and (player.field_maybe_none('final_choice')
                                   or player.field_maybe_none('send_choice')) == 'task'


def letters(player):
    return ['a'] if is_access(player) or is_fit(player) or is_project(player) else LETTERS


def extra_minutes(player):
    return player.session.config.get('project_extra_seconds', 300) // 60


def task_words(player):
    """How the alternative to sending the video is described, per design."""
    if is_project(player):
        m = extra_minutes(player)
        return dict(task_short=f'Spend {m} more minutes on the project',
                    task_long=f'spend {m} more minutes improving your project',
                    task_done=f'spend {m} more minutes on your project',
                    task_cv='the recruiter sees your CV (badges and project score) only')
    return dict(task_short='Do the math task', task_long='complete the math task',
                task_done='complete another math task',
                task_cv='the recruiter sees your CV only, with the extra badge')


def prompts(player):
    if is_access(player):
        return {'a': C.ACCESS_PROMPTS[player.field_maybe_none('access_treatment') or 'video_first']}
    return C.PROMPT_SETS[player.session.config.get('prompt_set', 'cv')]


def video_list(player):
    pr = prompts(player)
    return [dict(letter=l, upper=l.upper(), prompt=pr[l], n=i + 1) for i, l in enumerate(letters(player))]


def badge_list(player, extra=False, new=False):
    keys = [k for k in ['quant', 'comm', 'error'] if k in player.session.config.get('stage1_tasks', ['quant'])]
    if extra:
        keys.append('extra')
    hidden = bool(player.field_maybe_none('hidden_score'))
    return [dict(icon=C.BADGES[k][0], label=C.BADGES[k][1], cls=C.BADGES[k][2], new=new and k == 'extra',
                 hidden_score=hidden and k == 'extra')
            for k in keys]


def project_badges(player):
    """The project-step badges for the CV: earned ones in colour, the others greyed out."""
    done = player.participant.vars.get('project_steps_done') or []
    return [dict(icon=C.BADGES[st['key']][0], label=C.BADGES[st['key']][1], cls=C.BADGES[st['key']][2],
                 earned=st['key'] in done) for st in pdata.STEPS]


def profile_vars(player, extra=None, new=False):
    """extra: show the second-math-task badge (default: if the participant did it)."""
    pv = player.participant.vars
    if extra is None:
        extra = chose_task(player) and player.field_maybe_none('extra_score') is not None
    return dict(
        cv_id=player.participant.vars.get('workerid') or player.participant.id_in_session,
        cv_quant=pv.get('quant_pct', 72),
        cv_error=pv.get('error_score', 8),
        badge_cv=is_fit(player),
        project_cv=is_project(player),
        nickname=pv.get('nickname', 'Candidate'),
        initials=(''.join(ch for ch in (pv.get('nickname') or 'C') if ch.isalnum())[:2] or 'C').upper(),
        location='United States',
        avatar=pv.get('avatar', 'neutral'),
        project_badges=project_badges(player),
        n_answered=pdata.n_answered(pv.get('proj_answers') or [None] * pdata.N_ITEMS),
        n_items=pdata.N_ITEMS,
        prolific_since=pv.get('prolific_since') or '',
        hobby=pv.get('hobby', ''),
        signal_k=player.session.config.get('signal_items', 3),
        badges=badge_list(player, extra, new),
        hidden_score=bool(player.field_maybe_none('hidden_score')),
        walkthrough=walkthrough.is_on(player),
        recruiter_score=(str(round(player.extra_score * 100)) if player.field_maybe_none('extra_score') is not None
                         else '–'),
    )


def count_vars(player):
    n = len(letters(player))
    return dict(n_videos=n, n_word={1: 'one', 2: 'two'}.get(n, 'three'),
                video_names={1: 'Video A', 2: 'Video A and Video B'}.get(n, 'Video A, Video B, and Video C'))


def length_text(seconds):
    if seconds % 60:
        return f'{seconds} seconds'
    m = seconds // 60
    return '1 minute' if m == 1 else f'{m} minutes'


# ---------- PAGES ----------
class JobPosting(Page):
    pass


class ResumeInfo(Page):
    @staticmethod
    def vars_for_template(player):
        return profile_vars(player)


class VideoInstructions(Page):
    @staticmethod
    def vars_for_template(player):
        return count_vars(player)


class Comprehension(Page):
    form_model = 'player'
    form_fields = COMP_FIELDS

    @staticmethod
    def vars_for_template(player: Player):
        return dict(questions=[dict(field=c[0], text=c[1]) for c in C.COMPREHENSION], **count_vars(player))

    @staticmethod
    def error_message(player: Player, values):
        correct_for = {f: (len(letters(player)) if f == 'comp_1' else correct)
                       for f, _, _, correct in C.COMPREHENSION}
        wrong = [f for f in correct_for if values[f] != correct_for[f]]
        if wrong:
            player.comp_failed_attempts += 1
            return (
                f'{len(wrong)} of your answers {"is" if len(wrong) == 1 else "are"} incorrect. '
                'Please review the instructions (click "Review the instructions" above) and try again.'
            )


class VideoName(Page):
    form_model = 'player'
    form_fields = ['video_name']


class VideoPage(Page):
    form_model = 'player'
    template_name = 'stage2/VideoRecord.html'
    letter = 'a'

    @classmethod
    def get_form_fields(cls, player):
        l = cls.letter
        return [f'video_{l}_recorded', f'video_{l}_seconds', f'video_{l}_takes']

    @classmethod
    def vars_for_template(cls, player):
        return dict(
            letter=cls.letter,
            upper=cls.letter.upper(),
            number=LETTERS.index(cls.letter) + 1,
            n_videos=len(letters(player)),
            prompt=prompts(player)[cls.letter],
            max_seconds=C.VIDEO_MAX_SECONDS,
            max_length=length_text(C.VIDEO_MAX_SECONDS),
            max_takes=C.VIDEO_MAX_TAKES,
            max_rerecords=C.VIDEO_MAX_TAKES - 1,
            video_name=player.field_maybe_none('video_name') or '',
            upload=bool(player.session.config.get('video_upload', True)),
            **profile_vars(player),
        )

    @staticmethod
    def live_method(player, data):
        return video_upload.live_method(player, data)


class VideoA(VideoPage):
    letter = 'a'


class VideoB(VideoPage):
    letter = 'b'

    @staticmethod
    def is_displayed(player):
        return 'b' in letters(player)


class VideoC(VideoPage):
    letter = 'c'

    @staticmethod
    def is_displayed(player):
        return 'c' in letters(player)


class HireBeliefs(Page):
    """After all three videos: hiring likelihood if the recruiter only saw that video."""

    form_model = 'player'

    @staticmethod
    def get_form_fields(player):
        return [f'hire_belief_{l}' for l in letters(player)]

    @staticmethod
    def vars_for_template(player: Player):
        return dict(videos=video_list(player), **count_vars(player))


class HireRanking(Page):
    """Rank the three videos (if the recruiter only saw one)."""

    form_model = 'player'

    @staticmethod
    def get_form_fields(player):
        return [f'rank_{l}' for l in letters(player)]

    @staticmethod
    def vars_for_template(player: Player):
        return dict(videos=video_list(player), **count_vars(player))

    @staticmethod
    def error_message(player: Player, values):
        n = len(letters(player))
        if sorted(values[f'rank_{l}'] for l in letters(player)) != list(range(1, n + 1)):
            return 'Please give each video a different rank.'


class ChooseVideo(Page):
    form_model = 'player'
    form_fields = ['video_sent']

    @staticmethod
    def vars_for_template(player: Player):
        return dict(videos=video_list(player))


class AdditionalVideoMPL(Page):
    form_model = 'player'
    form_fields = MPL_FIELDS + ['mpl_extra_video']

    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            rows=[
                dict(field=f, price=f'${p:.2f}', i=i + 1)
                for i, (f, p) in enumerate(zip(MPL_FIELDS, C.MPL_PRICES))
            ],
            sent_upper=(player.field_maybe_none('video_sent') or 'a').upper(),
        )

    @staticmethod
    def error_message(player: Player, values):
        choices = [values[f] for f in MPL_FIELDS]
        # single switching point: once "do not send" is chosen, all higher prices must be "do not send"
        if any(choices[i] == 0 and choices[i + 1] == 1 for i in range(len(choices) - 1)):
            return (
                'Please choose consistently: if you would not pay a given price, '
                'you should not pay any higher price either.'
            )

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        paid = [p for f, p in zip(MPL_FIELDS, C.MPL_PRICES) if getattr(player, f) == 1]
        player.mpl_max_wtp = max(paid) if paid else None


# ---------- 'fit' version: offer, choice, extra math task, reason ----------
class DemoToggle(Page):
    """Walk-through only: switch the hidden-score variant on or off (for coauthors)."""
    form_model = 'player'
    form_fields = ['hidden_score']

    @staticmethod
    def is_displayed(player):
        return is_fit(player) and walkthrough.is_on(player)


class HiddenScoreInfo(Page):
    @staticmethod
    def is_displayed(player):
        return is_fit(player) and bool(player.field_maybe_none('hidden_score'))


class ExtraTaskOffer(Page):
    @staticmethod
    def is_displayed(player):
        return is_fit(player)

    @staticmethod
    def vars_for_template(player):
        return profile_vars(player, extra=True, new=True)


class SendChoice(Page):
    form_model = 'player'
    form_fields = ['send_choice']

    @staticmethod
    def is_displayed(player):
        return is_fit(player)


def send_choice_choices(player):
    if is_project(player):
        w = task_words(player)
        return [['video', 'Send my video. The recruiter will see my CV (with my badges and project score) '
                          'and my video.'],
                ['task', f'{w["task_short"]} instead. My video will not be sent; the recruiter will see my CV '
                         'with my (possibly improved) badges and project score.']]
    return [['video', 'Send my video. The recruiter will evaluate me based on my CV and my video.'],
            ['task', 'Complete another math task instead. My video will not be sent, and the recruiter '
                     'will evaluate me based on my CV only (with the extra badge).']]


class ProjectChoice(Page):
    form_model = 'player'
    form_fields = ['send_choice']

    @staticmethod
    def is_displayed(player):
        return is_project(player)

    @staticmethod
    def vars_for_template(player):
        return dict(minutes=extra_minutes(player), **profile_vars(player))


F_FIELDS = [f'f_q{i}' for i in range(1, pdata.N_ITEMS + 1)]


def finalize_project(player):
    """Final answers (after extra work, if any), final score and the recruiter's signal."""
    pv = player.participant.vars
    start = pv.get('proj_answers') or [None] * pdata.N_ITEMS
    if chose_task(player):
        answers = [player.field_maybe_none(f) for f in F_FIELDS]
    else:
        answers = start
        for f, a in zip(F_FIELDS, start):
            setattr(player, f, a or '')
    items = pv.get('signal_items') or pdata.draw_signal_items(player.session.config.get('signal_items', 3))
    player.project_score_start = pdata.score(start)
    player.project_score_final = pdata.score(answers)
    player.signal_items = ','.join(map(str, items))
    player.signal_score = sum(pdata.is_correct(pdata.ITEMS[i - 1], answers[i - 1]) for i in items)
    player.project_answered_final = pdata.n_answered(answers)
    player.project_steps_final = ','.join(pdata.steps_done(answers))
    pv['project_steps_done'] = pdata.steps_done(answers)
    pv['proj_answers_final'] = answers


class ProjectMore(Page):
    """The extra minutes on the project (instead of sending the video)."""
    form_model = 'player'
    form_fields = F_FIELDS + ['extra_focus_lost', 'extra_copy_paste']
    template_name = 'project/ProjectWork.html'

    @staticmethod
    def is_displayed(player):
        return is_project(player) and chose_task(player)

    @staticmethod
    def get_timeout_seconds(player):
        return player.session.config.get('project_extra_seconds', 300)

    @staticmethod
    def vars_for_template(player):
        from project import work_vars
        secs = player.session.config.get('project_extra_seconds', 300)
        start = player.participant.vars.get('proj_answers') or [None] * pdata.N_ITEMS
        return dict(heading='Your Project: Extra Time', time_text=f'{secs // 60}:{secs % 60:02d}', extra=True,
                    ac_prefix='extra', **work_vars(start, field_prefix='f_q'))

    @staticmethod
    def before_next_page(player, timeout_happened):
        player.extra_timed_out = bool(timeout_happened)
        finalize_project(player)


VT_FIELDS = [f'vt_mpl_{i + 1}' for i in range(len(C.VT_MPL_BONUSES))]


def vt_label(b, side, player=None):
    if side == 'video':
        return 'Send video' + (f' + ${b:.2f} bonus' if b > 0 else '')
    short = task_words(player)['task_short'] if player is not None else 'Do the math task'
    return short + (f' + ${-b:.2f} bonus' if b < 0 else '')


class VideoTaskMPL(Page):
    form_model = 'player'
    form_fields = VT_FIELDS

    @staticmethod
    def is_displayed(player):
        return has_choice(player)

    @staticmethod
    def vars_for_template(player):
        return dict(rows=[dict(i=i + 1, field=f, video=vt_label(b, 'video'), task=vt_label(b, 'task', player))
                          for i, (f, b) in enumerate(zip(VT_FIELDS, C.VT_MPL_BONUSES))],
                    pct=round(player.session.config.get('vt_mpl_prob', 0.05) * 100), **task_words(player))

    @staticmethod
    def error_message(player, values):
        c = [values[f] for f in VT_FIELDS]
        if any(c[i] == 'task' and c[i + 1] == 'video' for i in range(len(c) - 1)):
            return ('Please choose consistently: once you choose the option on the right in a row, '
                    'choose it in all rows below as well.')

    @staticmethod
    def before_next_page(player, timeout_happened):
        c = [getattr(player, f) for f in VT_FIELDS]
        switch = next((i for i, x in enumerate(c) if x == 'task'), None)
        player.vt_mpl_switch_bonus = C.VT_MPL_BONUSES[switch] if switch is not None else None
        if player.vt_mpl_selected:
            row = player.vt_mpl_row
            choice = c[row - 1]
            b = C.VT_MPL_BONUSES[row - 1]
            player.final_choice = choice
            player.vt_mpl_bonus = (b if choice == 'video' and b > 0 else
                                   -b if choice == 'task' and b < 0 else 0.0)
        else:
            player.final_choice = player.send_choice
            player.vt_mpl_bonus = 0.0
        if is_project(player) and player.final_choice == 'video':
            finalize_project(player)


class VideoTaskMPLResult(Page):
    @staticmethod
    def is_displayed(player):
        return has_choice(player) and player.vt_mpl_selected

    @staticmethod
    def vars_for_template(player):
        b = C.VT_MPL_BONUSES[player.vt_mpl_row - 1]
        return dict(row=player.vt_mpl_row, video=vt_label(b, 'video'), task=vt_label(b, 'task', player),
                    chose_task=chose_task(player), bonus=f'${player.vt_mpl_bonus:.2f}',
                    has_bonus=player.vt_mpl_bonus > 0, **task_words(player))


class ExtraTaskIntro(Page):
    @staticmethod
    def is_displayed(player):
        return is_fit(player) and chose_task(player)

    @staticmethod
    def vars_for_template(player):
        return dict(max_guesses=opt.max_guesses(player), time_words=opt.time_words(opt.round_seconds(player)),
                    hidden_score=bool(player.field_maybe_none('hidden_score')), **badges.badge_vars('extra'))


class ExtraTask(Page):
    form_model = 'player'
    form_fields = ['extra_focus_lost', 'extra_copy_paste']
    template_name = 'screening/OptRound.html'

    @staticmethod
    def is_displayed(player):
        return is_fit(player) and chose_task(player)

    @staticmethod
    def get_timeout_seconds(player):
        return opt.round_seconds(player)

    @staticmethod
    def vars_for_template(player):
        player.extra_function = opt.EXTRA_FUNCTION
        return dict(heading='Second Math Task', **opt.round_vars(player, 'extra'))

    @staticmethod
    def live_method(player, data):
        return opt.round_live(player, 'extra', opt.EXTRA_FUNCTION, data)

    @staticmethod
    def error_message(player, values):
        if player.field_maybe_none('extra_final') is None:
            return 'Please make all your guesses and enter your final answer.'

    @staticmethod
    def before_next_page(player, timeout_happened):
        player.extra_function = opt.EXTRA_FUNCTION
        opt.round_finish(player, 'extra', opt.EXTRA_FUNCTION, timeout_happened)


class UpdatedCV(Page):
    @staticmethod
    def is_displayed(player):
        return is_fit(player) and chose_task(player)

    @staticmethod
    def vars_for_template(player):
        return profile_vars(player, extra=True, new=True)


class ChoiceReason(Page):
    form_model = 'player'
    form_fields = ['choice_reason']

    @staticmethod
    def is_displayed(player):
        return has_choice(player)

    @staticmethod
    def vars_for_template(player):
        return dict(chose_task=player.field_maybe_none('send_choice') == 'task', **task_words(player))


page_sequence = [
    JobPosting,
    ResumeInfo,
    VideoInstructions,
    Comprehension,
    VideoName,
    VideoA,
    VideoB,
    VideoC,
    HireBeliefs,
    HireRanking,
    ChooseVideo,
    AdditionalVideoMPL,
    DemoToggle,
    ExtraTaskOffer,
    HiddenScoreInfo,
    SendChoice,
    ProjectChoice,
    VideoTaskMPL,
    VideoTaskMPLResult,
    ExtraTaskIntro,
    ExtraTask,
    UpdatedCV,
    ProjectMore,
    ChoiceReason,
]


# Preview mode (session config preview_pages=True): only the job posting, the
# candidate profile and the three video pages, for showing to coauthors.
def _not_preview(player):
    return not player.session.config.get('preview_pages', False)


for _P in [VideoInstructions, Comprehension, VideoName, HireBeliefs]:
    _P.is_displayed = staticmethod(_not_preview)


# One-video versions ('access', 'fit'): no ranking, no send-one-video choice,
# no willingness-to-pay list. 'fit' also skips the hiring-belief page.
def _not_preview_not_one_video(player):
    return _not_preview(player) and not is_access(player) and not has_choice(player)


def _not_preview_not_fit(player):
    return _not_preview(player) and not has_choice(player)


def _video_name_shown(player):
    return _not_preview(player) and not is_project(player)   # project design: nickname from the profile


HireBeliefs.is_displayed = staticmethod(_not_preview_not_fit)
VideoName.is_displayed = staticmethod(_video_name_shown)
for _P in [HireRanking, ChooseVideo, AdditionalVideoMPL]:
    _P.is_displayed = staticmethod(_not_preview_not_one_video)

walkthrough.apply(page_sequence)
