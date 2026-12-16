from otree.api import cu, Bot, Submission, SubmissionMustFail, expect
from . import *


class PlayerBot(Bot):
    def play_round(self):
        if self.participant.attention_fails:
            return  # screened out in the intro
        yield ProfileSetup, dict(nickname='Sunny', hobby='Hiking')
        expect(self.participant.vars['nickname'], 'Sunny')
        yield Submission(ProjectIntro, check_html=False)
        right = dict(pc_minutes=project_seconds(self.player) // 60, pc_signal=2, pc_feedback=3)
        yield SubmissionMustFail(ProjectComprehension, {**right, 'pc_feedback': 1})
        yield ProjectComprehension, right
        expect(self.player.pc_failed_attempts, 1)
        expect('Riverside Bakery', 'in', self.html)
        # step 1 complete (all right), step 2: two right, 7-8 left blank, step 3 blank
        answers = {'q1': '6,12,17', 'q2': '30', 'q3': '1008', 'q4': '2', 'q5': '25', 'q6': '$248'}
        yield ProjectTask, {**answers, 'project_focus_lost': 0, 'project_copy_paste': 0}
        expect(self.player.project_score, 6)
        expect(self.player.project_answered, 6)
        expect(self.player.project_bonus, cu(0.6))
        expect(self.player.project_steps_done, 'p_analysis')
        expect(len(self.player.signal_items.split(',')), self.session.config['signal_items'])
        yield ProjectBeliefs, dict(proj_belief_correct=7, proj_belief_pct=60)
        yield AttentionCheck2, dict(attention_check_2=2)
        yield Submission(EndStage1, check_html=False)
