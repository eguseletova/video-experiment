from otree.api import Bot, Submission, SubmissionMustFail, expect
from . import *


class PlayerBot(Bot):
    def play_round(self):
        if self.participant.attention_fails:
            return  # screened out in the intro
        yield Submission(JobPosting, check_html=False)
        yield Submission(ResumeInfo, check_html=False)
        yield Submission(VideoInstructions, check_html=False)
        correct = {f: c for f, _, _, c in C.COMPREHENSION}
        if is_project(self.player):
            yield from self.play_project(correct)
            return
        if is_fit(self.player):
            yield from self.play_fit(correct)
            return
        yield SubmissionMustFail(Comprehension, {**correct, 'comp_2': 1})
        yield Comprehension, correct
        expect(self.player.comp_failed_attempts, 1)
        yield VideoName, dict(video_name='Alex')
        expect('Alex', 'in', self.html)
        yield VideoA, dict(video_a_recorded=True, video_a_seconds=31.5, video_a_takes=1)
        yield VideoB, dict(video_b_recorded=True, video_b_seconds=40.0, video_b_takes=3)
        yield VideoC, dict(video_c_recorded=True, video_c_seconds=12.2, video_c_takes=2)
        expect(self.player.field_maybe_none('video_a_uploaded'), True)
        expect(self.player.video_a_file, 'in', ' '.join(__import__('os').listdir('video_uploads/pending')))
        expect(C.PROMPT_SETS[self.session.config['prompt_set']]['b'], 'in', self.html)
        yield HireBeliefs, dict(hire_belief_a=60, hire_belief_b=45, hire_belief_c=70)
        yield SubmissionMustFail(HireRanking, dict(rank_a=1, rank_b=1, rank_c=3))
        yield HireRanking, dict(rank_a=2, rank_b=3, rank_c=1)
        expect(self.player.prompt_set, self.session.config['prompt_set'])
        expect('limited time', 'in', self.html)
        yield ChooseVideo, dict(video_sent='c')
        bad = {f'mpl_{i}': (1 if i in (1, 3) else 0) for i in range(1, 12)}
        yield SubmissionMustFail(AdditionalVideoMPL, {**bad, 'mpl_extra_video': 'a'})
        yield SubmissionMustFail(AdditionalVideoMPL, {**{f'mpl_{i}': 0 for i in range(1, 12)}, 'mpl_extra_video': 'c'})
        good = {f'mpl_{i}': (1 if i <= 4 else 0) for i in range(1, 12)}
        yield AdditionalVideoMPL, {**good, 'mpl_extra_video': 'a'}
        expect(self.player.mpl_max_wtp, 0.30)

    def play_project(self, correct):
        yield SubmissionMustFail(Comprehension, {**correct, 'comp_1': 3})
        yield Comprehension, {**correct, 'comp_1': 1}
        expect(C.PROMPT_SETS['project']['a'], 'in', self.html)
        yield VideoA, dict(video_a_recorded=True, video_a_seconds=31.5, video_a_takes=1)
        work = self.participant.id_in_session % 2 == 1   # odd participants work more
        expect('answered <strong>6 of 12</strong>', 'in', self.html)
        yield ProjectChoice, dict(send_choice='task' if work else 'video')
        rows = {f'vt_mpl_{i}': ('video' if i <= 3 else 'task') for i in range(1, 10)}
        yield VideoTaskMPL, rows
        if self.player.vt_mpl_selected:
            yield Submission(VideoTaskMPLResult, check_html=False)
        if self.player.final_choice == 'task':
            # complete all 12 answers correctly in the extra time
            full = {'f_q1': '6,12,17', 'f_q2': '$30', 'f_q3': '1008', 'f_q4': '2', 'f_q5': '25', 'f_q6': '248',
                    'f_q7': '55%', 'f_q8': '5.2', 'f_q9': '0', 'f_q10': '1', 'f_q11': '1', 'f_q12': '0'}
            expect('Your earlier answers are filled in', 'in', self.html)
            yield ProjectMore, {**full, 'extra_focus_lost': 0, 'extra_copy_paste': 0}
            expect(self.player.project_score_final, 12)
            expect(self.player.project_steps_final, 'p_analysis,p_stats,p_comm')
            expect(self.player.signal_score, 3)
        else:
            expect(self.player.project_score_final, self.player.project_score_start)
        expect(self.player.signal_items != '', True)
        yield ChoiceReason, dict(choice_reason='x')

    def play_fit(self, correct):
        yield SubmissionMustFail(Comprehension, {**correct, 'comp_1': 3})
        yield Comprehension, {**correct, 'comp_1': 1}
        expect(self.player.comp_failed_attempts, 1)
        yield VideoName, dict(video_name='Alex')
        expect(C.PROMPT_SETS['fit']['a'], 'in', self.html)
        yield VideoA, dict(video_a_recorded=True, video_a_seconds=31.5, video_a_takes=1)
        expect('Math Skill II', 'in', self.html)
        for t in self.session.config['stage1_tasks']:
            expect(C.BADGES[t][1], 'in', self.html)
        if walkthrough.is_on(self.player):
            yield DemoToggle, dict(hidden_score=True)
        yield Submission(ExtraTaskOffer, check_html=False)
        if self.player.field_maybe_none('hidden_score'):
            yield Submission(HiddenScoreInfo, check_html=False)
        yield SendChoice, dict(send_choice='task')
        bad = {f'vt_mpl_{i}': ('task' if i in (2, 5) else 'video') for i in range(1, 10)}
        yield SubmissionMustFail(VideoTaskMPL, bad)
        yield VideoTaskMPL, {f'vt_mpl_{i}': ('video' if i <= 3 else 'task') for i in range(1, 10)}
        expect(self.player.vt_mpl_switch_bonus, 0.25)
        expect(self.player.final_choice, 'task' if not self.player.vt_mpl_selected
               else ('video' if self.player.vt_mpl_row <= 3 else 'task'))
        if self.player.vt_mpl_selected:
            yield Submission(VideoTaskMPLResult, check_html=False)
        if self.player.final_choice == 'video':
            expect('You chose to', 'in', self.html)
            yield ChoiceReason, dict(choice_reason='x')
            return
        yield Submission(ExtraTaskIntro, check_html=False)
        yield Submission(ExtraTask, dict(extra_focus_lost=0, extra_copy_paste=0), check_html=False)
        from otree.database import db
        db.expire_all()
        expect(self.player.extra_score, 1.0)
        expect(self.player.extra_function, opt.EXTRA_FUNCTION)
        expect('NEW!', 'in', self.html)
        yield Submission(UpdatedCV, check_html=False)
        expect('complete another math task', 'in', self.html)
        yield ChoiceReason, dict(choice_reason='More badges.')


def call_live_method(method, page_class, **kwargs):
    """Send a small fake video through the chunked upload on Video A."""
    import base64
    import asyncio
    raw_method = method

    def method(pid, payload):  # oTree 6 returns an async generator here
        async def first():
            async for r in raw_method(pid, payload):
                return r
        return asyncio.new_event_loop().run_until_complete(first())

    if page_class.__name__ == 'ExtraTask':
        n = kwargs['group'].session.config.get('opt_max_guesses', opt.MAX_GUESSES)
        for pid in [p.id_in_group for p in kwargs['group'].get_players()]:
            for i in range(n):
                expect(method(pid, dict(type='guess', guess=i * 25))[pid]['type'], 'result')
            xmax = opt.STATS[opt.EXTRA_FUNCTION]['xmax']
            expect(method(pid, dict(type='final', guess=xmax))[pid]['type'], 'final_saved')
        return
    if page_class.__name__ != 'VideoA':
        return

    for pid in [p.id_in_group for p in kwargs['group'].get_players()]:
        data = b'fake-webm-' * 50000  # ~500 KB -> 2 chunks
        letter = 'a'
        r = method(pid, dict(type='start', letter=letter, size=len(data), mime='video/webm'))
        expect(r[pid]['type'], 'ready')
        expect(method(pid, dict(type='chunk', letter=letter, offset=5, data='AAAA'))[pid]['offset'], 0)  # resync
        offset = 0
        while offset < len(data):
            part = data[offset:offset + 262144]
            r = method(pid, dict(type='chunk', letter=letter, offset=offset, data=base64.b64encode(part).decode()))
            expect(r[pid]['type'], 'ack')
            offset = r[pid]['offset']
        expect(method(pid, dict(type='done', letter=letter))[pid]['type'], 'stored')
        expect(method(pid, dict(type='chunk', letter='z', offset=0, data=''))[pid]['type'], 'error')
