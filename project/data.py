"""
The work-sample project: a research team studies a small bakery; the participant
(as a Research Assistant) checks and summarizes one week of the bakery's orders.
Three steps (each earns a completion badge on the CV), 12 multiple-choice
questions in total. The questions are independent of each other (no answer
depends on another one) and of similar difficulty: each needs one look-up or
one small calculation in the table. Numbers are small (no calculator needed).
Correct answers are computed from the table below, so they always match it.

Problems planted in the order log (used by step 1):
- rows whose Total is not Quantity x Price (orders 1006, 1012, 1016)
- one order entered twice (order 1008)
- one row with a missing Item (order 1015; its price shows it is a croissant)
"""
import random

PRICES = {'Cookie': 1, 'Muffin': 2, 'Croissant': 3, 'Sandwich': 5}   # all different: price identifies the item
WEEKEND = ('Saturday', 'Sunday')

# The 20 real orders: (order, day, item, quantity, total as written in the log or None if correct)
_ORDERS = [
    (1001, 'Monday', 'Croissant', 4, None), (1002, 'Monday', 'Muffin', 6, None),
    (1003, 'Tuesday', 'Sandwich', 2, None), (1004, 'Tuesday', 'Cookie', 12, None),
    (1005, 'Wednesday', 'Croissant', 2, None), (1006, 'Wednesday', 'Muffin', 5, 12),
    (1007, 'Thursday', 'Cookie', 8, None), (1008, 'Thursday', 'Sandwich', 3, None),
    (1009, 'Friday', 'Croissant', 5, None), (1010, 'Saturday', 'Muffin', 3, None),
    (1011, 'Saturday', 'Cookie', 10, None), (1012, 'Saturday', 'Croissant', 7, 24),
    (1013, 'Saturday', 'Sandwich', 4, None), (1014, 'Saturday', 'Muffin', 4, None),
    (1015, 'Saturday', 'Croissant', 3, None), (1016, 'Sunday', 'Sandwich', 6, 25),
    (1017, 'Sunday', 'Muffin', 8, None), (1018, 'Sunday', 'Cookie', 6, None),
    (1019, 'Sunday', 'Croissant', 4, None), (1020, 'Sunday', 'Sandwich', 2, None),
]
DUPLICATE = 1008          # appears a second time in the log, after order 1012
MISSING_ITEM = 1015       # Item left blank in the log

ORDERS = [dict(order=o, day=d, item=i, qty=q, price=PRICES[i], total=q * PRICES[i]) for o, d, i, q, _ in _ORDERS]

# The log as shown (21 rows)
_log = []
for o, d, i, q, t in _ORDERS:
    _log.append(dict(order=o, day=d, item='' if o == MISSING_ITEM else i, qty=q, price=PRICES[i],
                     total=t if t is not None else q * PRICES[i]))
    if o == 1012:
        _log.append(dict(next(r for r in _log if r['order'] == DUPLICATE)))
ROWS = _log
COLUMNS = ['Order', 'Day', 'Item', 'Quantity', 'Price ($)', 'Total ($)']


def _row(order):
    return next(r for r in ORDERS if r['order'] == order)


# ---------- facts for the questions (each from a part of the table with no planted problem
# unless the question is about that problem) ----------
_wrong = {r['order'] for r in ROWS if r['total'] != r['qty'] * r['price']}
_weekend_muffins = sum(r['qty'] for r in ORDERS if r['item'] == 'Muffin' and r['day'] in WEEKEND)
_sunday = [r['qty'] for r in ORDERS if r['day'] == 'Sunday']
_cookies = [r['qty'] for r in ORDERS if r['item'] == 'Cookie']
_first5 = sum(r['total'] for r in ROWS[:5])
_by_day = {}
for r in ROWS:
    _by_day[r['day']] = _by_day.get(r['day'], 0) + 1
_tuesday = [r for r in ORDERS if r['day'] == 'Tuesday']

assert _wrong == {1006, 1012, 1016} and len(ROWS) == 21
assert all(r['total'] == r['qty'] * r['price'] for r in ROWS[:5])           # q8 uses clean rows
assert all(r['order'] not in _wrong for r in ORDERS if r['day'] == 'Tuesday')  # q12 uses clean rows
assert max(_by_day, key=_by_day.get) == 'Saturday' and _by_day['Saturday'] == 6

# ---------- the steps and their 12 questions (all multiple choice; answer = index of the correct option) ----------
STEPS = [
    dict(key='p_analysis', title='Check the data',
         intro='Dr. Lee\'s team received the bakery\'s order log. Before anyone can analyze it, '
               'the data needs to be checked for mistakes.'),
    dict(key='p_stats', title='Summary statistics',
         intro='The team needs a few numbers for its report.'),
    dict(key='p_comm', title='Report to Dr. Lee',
         intro='Dr. Lee is writing up the findings and asks you to check a few statements.'),
]

ITEMS = [
    # ----- step 1: Data Analysis -----
    dict(step=0, text='The Total for order 1006 is wrong. What should it be?',
         options=['$7', f'${_row(1006)["total"]}', '$12', '$14'], answer=1),
    dict(step=0, text='Which of these orders has a Total that is <strong>not</strong> equal to Quantity &times; Price?',
         options=['1004', '1017', '1012', '1019'], answer=2),
    dict(step=0, text='One order was entered twice. Which one?',
         options=['1003', str(DUPLICATE), '1013', '1018'], answer=1),
    dict(step=0, text=f'The Item is missing for order {MISSING_ITEM}. Which item was it?',
         options=list(PRICES), answer=list(PRICES).index(_row(MISSING_ITEM)['item'])),
    # ----- step 2: Statistics -----
    dict(step=1, text='How many muffins were sold on the weekend (Saturday and Sunday)?',
         options=['7', '12', str(_weekend_muffins), '18'], answer=2),
    dict(step=1, text='What was the average quantity of the Sunday orders?',
         options=['4.8', f'{sum(_sunday) / len(_sunday):.1f}', '5.6', '6.5'], answer=1),
    dict(step=1, text='What share of the cookie orders had a quantity of 10 or more?',
         options=['25%', f'{round(100 * sum(q >= 10 for q in _cookies) / len(_cookies))}%', '75%', '100%'], answer=1),
    dict(step=1, text='What is the combined Total of the first five orders (1001 to 1005)?',
         options=['$46', '$48', f'${_first5}', '$58'], answer=2),
    # ----- step 3: Communication -----
    dict(step=2, text='Which sentence about the week is correct?',
         options=[f'Saturday was the busiest day, with {_by_day["Saturday"]} orders.',
                  f'Sunday was the busiest day, with {_by_day["Saturday"]} orders.',
                  f'Saturday was the busiest day, with {_by_day["Saturday"] + 1} orders.',
                  'Every day of the week had about the same number of orders.'],
         answer=0),
    dict(step=2, text='A teammate wrote: <em>"We sold more cookies than anything else, so cookies brought in '
                      'the most money."</em> Which reply is correct?',
         options=['That is right: the item that sells the most always brings in the most money.',
                  'That is wrong: croissants were sold more often than cookies.',
                  'We cannot tell from this data.',
                  'That is wrong: we sold the most cookies, but sandwiches brought in more money because they cost more.'],
         answer=3),
    dict(step=2, text='Which statement can the team support with this data?',
         options=['Customers order more on weekends because they have more free time.',
                  'The bakery gets more orders on weekends in every week of the year.',
                  'This week, more orders were placed on Saturday than on Monday and Tuesday combined.',
                  'Sandwiches are the customers\' favorite item.'],
         answer=2),
    dict(step=2, text='Which sentence correctly describes Tuesday?',
         options=['Tuesday had 3 orders, for $22 in total.',
                  f'Tuesday had 2 orders: {_tuesday[0]["qty"]} sandwiches and {_tuesday[1]["qty"]} cookies, '
                  f'for ${sum(r["total"] for r in _tuesday)} in total.',
                  'Tuesday had 2 orders: 2 croissants and 12 cookies, for $18 in total.',
                  'Tuesday had 2 orders: 2 sandwiches and 12 cookies, for $24 in total.'],
         answer=1),
]
N_ITEMS = len(ITEMS)
assert N_ITEMS == 12
assert _by_day['Saturday'] > _by_day['Monday'] + _by_day['Tuesday']          # q11
for k, it in enumerate(ITEMS):
    it['n'] = k + 1
    it['kind'] = 'mc'
    assert len(set(it['options'])) == 4
for s, st in enumerate(STEPS):
    st['items'] = [it['n'] for it in ITEMS if it['step'] == s]


def is_answered(item, raw):
    """Counts towards completing a step (any choice, right or wrong)."""
    return raw is not None and str(raw).strip() != ''


def is_correct(item, raw):
    try:
        return int(raw) == item['answer']
    except (TypeError, ValueError):
        return False


def score(answers):
    """answers: list of the raw answers (in question order) -> number correct."""
    return sum(is_correct(it, a) for it, a in zip(ITEMS, answers))


def n_answered(answers):
    return sum(is_answered(it, a) for it, a in zip(ITEMS, answers))


def steps_done(answers):
    """Badge keys of the steps in which every question was answered."""
    return [st['key'] for st in STEPS
            if all(is_answered(ITEMS[n - 1], answers[n - 1]) for n in st['items'])]


def draw_signal_items(k):
    """The k questions (numbers 1-12) whose score the recruiter sees."""
    return sorted(random.sample(range(1, N_ITEMS + 1), k))
