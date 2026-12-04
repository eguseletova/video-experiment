from otree.api import Bot, Submission, expect
from . import *


class PlayerBot(Bot):
    def play_round(self):
        yield Consent, dict(consent_age=1, consent_understand=1, consent_participate=1)
        yield StudyInfo, dict(q5_requirements=1)
        yield AVCheck, dict(av_test_confirm='yes')
        yield Submission(Introduction, check_html=False)
        yield ProlificID, dict(prolific_id='TESTPID')
        # bot 2 fails attention check 1 -> screened out (AttentionFailed page, then stops)
        fail = self.player.id_in_group == 2
        yield AttentionCheck1, dict(attention_check_1=1 if fail else 5)
        expect(self.player.attention_check_1_passed, not fail)
        if fail:
            expect('not been paying attention', 'in', self.html)
            expect('0.30', 'in', self.html)
