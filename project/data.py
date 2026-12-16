"""
The work-sample project: a research team studies a small bakery; the participant
(as a Research Assistant) checks and summarizes one week of the bakery's orders.
Three steps (each earns a completion badge on the CV), 12 questions in total.
Numbers are small so everything can be done without a calculator.
All answers are computed from the table below, so they always match it.

Problems planted in the order log (for step 1):
- three rows whose Total is not Quantity x Price (orders 1006, 1012, 1016)
- one order entered twice (order 1008)
- one row with a missing Item (order 1015; its price shows it is a croissant)
"""
import random

PRICES = {'Cookie': 1, 'Muffin': 2, 'Croissant': 3, 'Sandwich': 5}   # all different: price identifies the item
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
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

# The log as shown (21 rows). 'idx' (1-21) identifies a row, e.g. for the flags in question 1.
_log = []
for o, d, i, q, t in _ORDERS:
    _log.append(dict(order=o, day=d, item='' if o == MISSING_ITEM else i, qty=q, price=PRICES[i],
                     total=t if t is not None else q * PRICES[i]))
    if o == 1012:
        _log.append(dict(next(r for r in _log if r['order'] == DUPLICATE)))
ROWS = [dict(r, idx=k + 1) for k, r in enumerate(_log)]
COLUMNS = ['Order', 'Day', 'Item', 'Quantity', 'Price ($)', 'Total ($)']

# ---------- facts computed from the (cleaned) data ----------
WRONG_ROWS = [r['idx'] for r in ROWS if r['total'] != r['qty'] * r['price']]
_wrong_orders = sorted({r['order'] for r in ROWS if r['idx'] in WRONG_ROWS})
_qty = {i: sum(r['qty'] for r in ORDERS if r['item'] == i) for i in PRICES}
_rev = {i: sum(r['total'] for r in ORDERS if r['item'] == i) for i in PRICES}
_by_day = {d: sum(1 for r in ORDERS if r['day'] == d) for d in DAYS}
_busiest = max(DAYS, key=_by_day.get)
_second = sorted(DAYS, key=_by_day.get)[-2]
_weekend_pct = 100 * sum(1 for r in ORDERS if r['day'] in WEEKEND) // len(ORDERS)
_total_qty = sum(r['qty'] for r in ORDERS)
_rev_rank = sorted(PRICES, key=_rev.get, reverse=True)
_top_qty = max(_qty, key=_qty.get)

assert len(WRONG_ROWS) == 3 and len(ROWS) == 21 and len(ORDERS) == 20
assert sorted(_by_day.values())[-1] > sorted(_by_day.values())[-2]            # unique busiest day
assert len(set(_rev.values())) == 4 and _top_qty != _rev_rank[0]             # clear revenue ranking; q10 non-trivial
assert (100 * sum(1 for r in ORDERS if r['day'] in WEEKEND)) % len(ORDERS) == 0  # whole-number percentage
assert _total_qty % 2 == 0                                                   # average has exactly one decimal


def _lc(item):
    return item.lower() + ('es' if item.endswith('ch') else 's')


# ---------- the steps and their 12 questions ----------
# kind: 'flags' = rows ticked in the table, 'num' = number typed (tol = allowed difference),
#       'mc' = multiple choice (answer = index of the correct option)
STEPS = [
    dict(key='p_analysis', title='Check the data',
         intro='Dr. Lee\'s team received the bakery\'s order log. Before anyone can analyze it, '
               'the data needs to be checked for mistakes.'),
    dict(key='p_stats', title='Summary statistics',
         intro='The team now needs a few numbers for the report. Use the <strong>cleaned</strong> data: '
               'count the order that was entered twice only once, use the correct totals '
               '(Quantity &times; Price), and include the row with the missing item.'),
    dict(key='p_comm', title='Report to Dr. Lee',
         intro='Dr. Lee is writing up the findings and asks you to check a few statements.'),
]

ITEMS = [
    # ----- step 1: Data Analysis -----
    dict(step=0, kind='flags',
         text='In the table, tick every row where the Total is <strong>not</strong> equal to '
              'Quantity &times; Price.',
         answer=WRONG_ROWS),
    dict(step=0, kind='num', tol=0,
         text='What should the correct Total for order 1016 be (in $)?',
         answer=next(r['total'] for r in ORDERS if r['order'] == 1016)),
    dict(step=0, kind='num', tol=0,
         text='One order was entered twice. What is its order number?',
         answer=DUPLICATE),
    dict(step=0, kind='mc',
         text=f'The Item is missing for order {MISSING_ITEM}. Which item was it?',
         options=list(PRICES),
         answer=list(PRICES).index(next(r['item'] for r in ORDERS if r['order'] == MISSING_ITEM))),
    # ----- step 2: Statistics -----
    dict(step=1, kind='num', tol=0,
         text='How many croissants were sold during the week?',
         answer=_qty['Croissant']),
    dict(step=1, kind='num', tol=0,
         text='What was the bakery\'s total revenue for the week (in $)?',
         answer=sum(_rev.values())),
    dict(step=1, kind='num', tol=0.5,
         text='What percentage of the orders were placed on the weekend (Saturday or Sunday)?',
         answer=_weekend_pct),
    dict(step=1, kind='num', tol=0.05,
         text='What was the average quantity per order? Give one decimal place.',
         answer=_total_qty / len(ORDERS)),
    # ----- step 3: Communication -----
    dict(step=2, kind='mc',
         text='Which sentence about the week is correct?',
         options=[f'{_busiest} was the busiest day, with {_by_day[_busiest]} orders.',
                  f'{_second} was the busiest day, with {_by_day[_busiest]} orders.',
                  f'{_busiest} was the busiest day, with {_by_day[_busiest] + 1} orders.',
                  'Every day of the week had about the same number of orders.'],
         answer=0),
    dict(step=2, kind='mc',
         text=f'A teammate wrote: <em>"We sold more {_lc(_top_qty)} than anything else, so {_lc(_top_qty)} '
              f'brought in the most money."</em> Which reply is correct?',
         options=['That is right: the item that sells the most always brings in the most money.',
                  f'That is wrong: we sold the most {_lc(_top_qty)}, but {_lc(_rev_rank[0])} brought in the '
                  f'most money (${_rev[_rev_rank[0]]}) because they cost more.',
                  f'That is wrong: {_lc(_rev_rank[1])} brought in the most money.',
                  'We cannot tell from this data.'],
         answer=1),
    dict(step=2, kind='mc',
         text='Which statement can the team support with this data?',
         options=['Customers order more on weekends because they have more free time.',
                  f'Weekend orders made up {_weekend_pct}% of this week\'s orders.',
                  'The bakery gets more orders on weekends in every week of the year.',
                  f'{_lc(_rev_rank[0]).capitalize()} are the customers\' favorite item.'],
         answer=1),
    dict(step=2, kind='mc',
         text='Which note to Dr. Lee correctly describes how you cleaned the data?',
         options=[f'I removed 1 duplicate order, corrected {len(WRONG_ROWS)} wrong totals and filled in 1 missing item.',
                  f'I removed 2 duplicate orders and corrected {len(WRONG_ROWS)} wrong totals.',
                  f'I removed 1 duplicate order, corrected {len(WRONG_ROWS) - 1} wrong totals and filled in 1 missing item.',
                  'The data had no problems, so I did not change anything.'],
         answer=0),
]
N_ITEMS = len(ITEMS)
assert N_ITEMS == 12
for k, it in enumerate(ITEMS):
    it['n'] = k + 1
for s, st in enumerate(STEPS):
    st['items'] = [it['n'] for it in ITEMS if it['step'] == s]


def parse_flags(raw):
    try:
        return sorted({int(x) for x in str(raw or '').split(',') if x.strip()})
    except ValueError:
        return []


def _number(raw):
    try:
        return float(str(raw).replace('$', '').replace('%', '').replace(',', '').strip())
    except ValueError:
        return None


def is_answered(item, raw):
    """Counts towards completing a step (any real attempt, right or wrong)."""
    if raw is None or str(raw).strip() == '':
        return False
    if item['kind'] == 'flags':
        return bool(parse_flags(raw))
    if item['kind'] == 'num':
        return _number(raw) is not None
    return True


def is_correct(item, raw):
    if not is_answered(item, raw):
        return False
    if item['kind'] == 'flags':
        return parse_flags(raw) == sorted(item['answer'])
    if item['kind'] == 'mc':
        try:
            return int(raw) == item['answer']
        except (TypeError, ValueError):
            return False
    return abs(_number(raw) - item['answer']) <= item['tol'] + 1e-9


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
