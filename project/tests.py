from otree.api import Bot, Submission, SubmissionMustFail, expect
from . import *


class PlayerBot(Bot):
    def play_round(self):
        if self.participant.attention_fails:
            return  # screened out in the intro
        yield ProfileSetup, dict(nickname='Sunny', location='Ohio', prolific_since=2021, hobby='Hiking')
        expect(self.participant.vars['nickname'], 'Sunny')
        yield Submission(ProjectIntro, check_html=False)
        right = dict(pc_minutes=project_seconds(self.player) // 60, pc_signal=2, pc_feedback=3)
        yield SubmissionMustFail(ProjectComprehension, {**right, 'pc_feedback': 1})
        yield ProjectComprehension, right
        expect(self.player.pc_failed_attempts, 1)
        expect('Riverside Bakery', 'in', self.html)
        # 6 right (1-6), 7-8 wrong, 9-10 left blank
        answers = {'q1': '3', 'q2': '$21', 'q3': '1016', 'q4': '5', 'q5': '31', 'q6': '219', 'q7': '50', 'q8': '6.1'}
        yield ProjectTask, {**answers, 'project_focus_lost': 0, 'project_copy_paste': 0}
        expect(self.player.project_score, 6)
        expect(len(self.player.signal_items.split(',')), self.session.config['signal_items'])
        yield ProjectBeliefs, dict(proj_belief_correct=7, proj_belief_pct=60)
        yield AttentionCheck2, dict(attention_check_2=2)
        yield Submission(EndStage1, check_html=False)
