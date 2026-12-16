"""Skill badges on the participant's CV: one per completed task.
key: (icon, label, colour class). 'extra' = the optional second math task."""

BADGES = {
    'quant': ('🧮', 'Math Skill', 'b-blue'),
    'comm': ('✍️', 'Communication Skill', 'b-green'),
    'error': ('🔍', 'Accuracy Skill', 'b-orange'),
    'extra': ('⭐', 'Math Skill II', 'b-gold'),
    # project design: one badge per completed project step
    'p_analysis': ('🔍', 'Data Analysis', 'b-orange'),
    'p_stats': ('🧮', 'Statistics', 'b-blue'),
    'p_comm': ('✍️', 'Communication', 'b-green'),
}


def badge_vars(key):
    icon, label, cls = BADGES[key]
    return dict(badge_icon=icon, badge_label=label, badge_cls=cls)
