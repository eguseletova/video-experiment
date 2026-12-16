from otree.api import *
import random
import walkthrough
from . import data
import badges

doc = """
Stage 1 (current design): profile details for the CV, then ONE work-sample
project (Research Assistant work on a bakery's order log: 3 steps, 12
questions, no calculator; see data.py), timed. Each completed step earns a
badge on the CV. The recruiter will see the score on a few
randomly drawn questions only (noisy signal); the participant never sees
their score. Then incentivized beliefs about own performance and an
attention check. In Stage 2 (stage2 app) they may spend extra time on the
project instead of sending their video.
"""

class C(BaseConstants):
    NAME_IN_URL = 'project'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1


class Subsession(BaseSubsession):
    pass


def project_seconds(player):
    return player.session.config.get('project_seconds', 600)


def avatar_from_label(participant):
    label = (participant.label or '').lower()
    for tag, g in (('_f', 'female'), ('_m', 'male')):
        if label.endswith(tag):
            return g
    return None


def pay_per_correct(player):
    return player.session.config.get('project_pay_per_correct', 0.10)


def pay_vars(player):
    r = pay_per_correct(player)
    return dict(pay_each=f'${r:.2f}', pay_max=f'${r * data.N_ITEMS:.2f}')


def signal_k(player):
    return player.session.config.get('signal_items', 3)


def creating_session(subsession: Subsession):
    for p in subsession.get_players():
        p.signal_items = ','.join(str(i) for i in data.draw_signal_items(signal_k(p)))
        p.participant.vars['signal_items'] = [int(i) for i in p.signal_items.split(',')]
        # belief incentive: which belief question pays, and the uniform draw u
        p.belief_pay_field = random.choice(['proj_belief_correct', 'proj_belief_rank', 'proj_belief_pct'])
        p.belief_pay_draw = round(random.random(), 6)
        p.prolific_since = random.randint(2019, 2024)


class Group(BaseGroup):
    pass


def answer_field(i):
    return models.StringField(blank=True)


class Player(BasePlayer):
    # profile details shown on the CV (non-diagnostic)
    nickname = models.StringField(label='A nickname for your profile (not your real name):', max_length=20)
    # shown on the CV; Prolific does not share the join year, so it is made up
    prolific_since = models.IntegerField()
    # CV picture: from a tag on the Prolific link (participant_label = PID_f / PID_m,
    # one Prolific study per screened sex), else 'neutral'
    avatar = models.StringField()
    hobby = models.StringField(label='What is your favorite hobby?', max_length=40)

    # comprehension check
    pc_minutes = models.IntegerField(label='How much time do you have for the project?',
                                     widget=widgets.RadioSelect)
    pc_signal = models.IntegerField(
        label='What will the recruiter see about your project?',
        choices=[[1, 'All of my answers'], [2, 'My score on a few randomly chosen questions'],
                 [3, 'Nothing about my project']],
        widget=widgets.RadioSelect)
    pc_feedback = models.IntegerField(
        label='Will you find out your score?',
        choices=[[1, 'Yes, right after the project'], [2, 'Yes, at the end of the study'], [3, 'No']],
        widget=widgets.RadioSelect)
    pc_failed_attempts = models.IntegerField(initial=0)

    # project answers (index of the chosen option) after the timed project, and the score (0-12)
    q1 = answer_field(1); q2 = answer_field(2); q3 = answer_field(3); q4 = answer_field(4); q5 = answer_field(5)
    q6 = answer_field(6); q7 = answer_field(7); q8 = answer_field(8); q9 = answer_field(9); q10 = answer_field(10)
    q11 = answer_field(11); q12 = answer_field(12)
    project_score = models.IntegerField(blank=True)
    project_answered = models.IntegerField(blank=True)
    project_bonus = models.CurrencyField(blank=True, doc='score x project_pay_per_correct (answers at the end of the 10 minutes)')
    project_steps_done = models.StringField(blank=True)
    project_timed_out = models.BooleanField(blank=True)
    project_focus_lost = models.IntegerField(blank=True)
    project_copy_paste = models.IntegerField(blank=True)
    # questions whose score the recruiter will see, e.g. "2,5,9"
    signal_items = models.StringField()

    # beliefs about own performance (incentivized, binarized scoring rule)
    proj_belief_correct = models.IntegerField(
        label='Out of the 12 questions, how many do you think you answered correctly?',
        choices=list(range(0, 13)))
    proj_belief_rank = models.IntegerField(
        label='Imagine you and 9 other randomly selected participants. Where do you think you rank on the project? '
              '(1 = best, 10 = worst)',
        choices=list(range(1, 11)))
    proj_belief_pct = models.IntegerField(
        label='What percentage of participants do you think you outperformed on the project?', min=0, max=100)
    belief_pay_field = models.StringField()
    belief_pay_draw = models.FloatField()

    attention_check_2 = models.IntegerField(
        choices=[[1, 'Strongly disagree'], [2, 'Somewhat disagree'], [3, 'Neither agree nor disagree'],
                 [4, 'Somewhat agree'], [5, 'Strongly agree']],
        widget=widgets.RadioSelect)
    attention_check_2_passed = models.BooleanField()


Q_FIELDS = [f'q{i}' for i in range(1, data.N_ITEMS + 1)]


def minutes_text(secs):
    return '1 minute' if secs == 60 else (f'{secs // 60} minutes' if secs % 60 == 0 else f'{secs} seconds')


def pc_minutes_choices(player):
    m = project_seconds(player) // 60
    return [[v, minutes_text(v * 60)] for v in sorted({5, 10, 15, m})]


def work_vars(answers, field_prefix='q'):
    """Table, steps and questions for project/ProjectWork.html, with answers filled in."""
    items = []
    for it, a in zip(data.ITEMS, answers):
        items.append(dict(n=it['n'], step=it['step'], text=it['text'], kind=it['kind'],
                          field=f'{field_prefix}{it["n"]}', value=a or '',
                          options=[dict(i=i, text=o, checked=str(i) == str(a))
                                   for i, o in enumerate(it.get('options', []))]))
    steps = []
    for s, st in enumerate(data.STEPS):
        icon, label, cls = badges.BADGES[st['key']]
        steps.append(dict(i=s, num=s + 1, title=st['title'], intro=st['intro'], badge_icon=icon,
                          badge_label=label, badge_cls=cls, n_items=len(st['items']), last=s == len(data.STEPS) - 1,
                          questions=[x for x in items if x['step'] == s]))
    return dict(rows=data.ROWS, columns=data.COLUMNS, steps=steps, n_items=data.N_ITEMS)


def record_answers(player, answers):
    pv = player.participant.vars
    pv['proj_answers'] = answers
    pv['project_steps_done'] = data.steps_done(answers)


# ---------- PAGES ----------
class ProfileSetup(Page):
    form_model = 'player'
    form_fields = ['nickname', 'hobby']

    @staticmethod
    def before_next_page(player, timeout_happened):
        if walkthrough.is_on(player):   # example profile instead of placeholder answers
            player.nickname, player.hobby = 'Sunny', 'Hiking and baking'
        pv = player.participant.vars
        pv['nickname'] = player.field_maybe_none('nickname') or 'Candidate'
        pv['prolific_since'] = player.prolific_since
        # the participant label (with the Prolific tag) is only known once they arrive
        player.avatar = (avatar_from_label(player.participant) or player.session.config.get('avatar_gender')
                         or (random.choice(['female', 'male']) if walkthrough.is_on(player) else 'neutral'))
        pv['avatar'] = player.avatar
        pv['hobby'] = player.field_maybe_none('hobby') or ''


class ProjectIntro(Page):
    @staticmethod
    def vars_for_template(player):
        return dict(minutes=minutes_text(project_seconds(player)), k=signal_k(player), n=data.N_ITEMS,
                    steps=work_vars([None] * data.N_ITEMS)['steps'], **pay_vars(player))


class ProjectComprehension(Page):
    form_model = 'player'
    form_fields = ['pc_minutes', 'pc_signal', 'pc_feedback']

    @staticmethod
    def vars_for_template(player):
        return dict(minutes=minutes_text(project_seconds(player)), k=signal_k(player), n=data.N_ITEMS,
                    steps=work_vars([None] * data.N_ITEMS)['steps'], **pay_vars(player))

    @staticmethod
    def error_message(player, values):
        right = dict(pc_minutes=project_seconds(player) // 60, pc_signal=2, pc_feedback=3)
        wrong = [f for f in right if values[f] != right[f]]
        if wrong:
            player.pc_failed_attempts += 1
            return (f'{len(wrong)} of your answers {"is" if len(wrong) == 1 else "are"} incorrect. '
                    'Please review the instructions (click "Review the instructions") and try again.')


class ProjectTask(Page):
    form_model = 'player'
    form_fields = Q_FIELDS + ['project_focus_lost', 'project_copy_paste']
    template_name = 'project/ProjectWork.html'

    @staticmethod
    def get_timeout_seconds(player):
        return project_seconds(player)

    @staticmethod
    def vars_for_template(player):
        secs = project_seconds(player)
        return dict(heading='Your Project', time_text=f'{secs // 60}:{secs % 60:02d}', extra=False,
                    ac_prefix='project', **work_vars([None] * data.N_ITEMS))

    @staticmethod
    def before_next_page(player, timeout_happened):
        answers = [player.field_maybe_none(f) for f in Q_FIELDS]
        player.project_score = data.score(answers)
        player.project_answered = data.n_answered(answers)
        player.project_bonus = player.project_score * pay_per_correct(player)
        player.project_steps_done = ','.join(data.steps_done(answers))
        player.project_timed_out = bool(timeout_happened)
        record_answers(player, answers)
        player.participant.vars['project_score'] = player.project_score


class ProjectBeliefs(Page):
    form_model = 'player'
    form_fields = ['proj_belief_correct', 'proj_belief_rank', 'proj_belief_pct']
    template_name = 'screening/Beliefs.html'

    @staticmethod
    def vars_for_template(player):
        return dict(f_correct='proj_belief_correct', f_rank='proj_belief_rank', f_pct='proj_belief_pct',
                    task='project', reader=False, optimization=False,
                    n_q=data.N_ITEMS, q_range=list(range(data.N_ITEMS + 1)))


class AttentionCheck2(Page):
    form_model = 'player'
    form_fields = ['attention_check_2']
    template_name = 'screening/AttentionCheck2.html'

    @staticmethod
    def before_next_page(player, timeout_happened):
        if walkthrough.is_on(player):
            return
        player.attention_check_2_passed = player.attention_check_2 == 2
        if not player.attention_check_2_passed:
            player.participant.attention_fails += 1


class AttentionFailed(Page):
    template_name = 'global/AttentionFailed.html'
    screen_out = True

    @staticmethod
    def is_displayed(player):
        return player.participant.attention_fails >= player.session.config['attention_fails_to_exclude']


class EndStage1(Page):
    template_name = 'screening/EndStage1.html'


page_sequence = [ProfileSetup, ProjectIntro, ProjectComprehension, ProjectTask, ProjectBeliefs,
                 AttentionCheck2, AttentionFailed, EndStage1]

walkthrough.apply(page_sequence)
