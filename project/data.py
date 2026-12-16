"""
The work-sample project: a small table of one week of bakery orders and 10
questions about it (accuracy, math, communication). No special training needed.
All answers are computed from the table below, so they always match it.

Errors planted in the table (for the accuracy questions):
- three rows whose Total is not Quantity x Price (orders 1006, 1013, 1019)
- one row with a missing Day (order 1016)
"""
import random

PRICES = {'Croissant': 3, 'Muffin': 2, 'Bagel': 2, 'Cookie': 1}
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

# (order, day, item, quantity, total as written in the table)
_RAW = [
    (1001, 'Monday', 'Croissant', 4, None), (1002, 'Monday', 'Muffin', 6, None),
    (1003, 'Tuesday', 'Bagel', 3, None), (1004, 'Tuesday', 'Cookie', 12, None),
    (1005, 'Wednesday', 'Croissant', 2, None), (1006, 'Wednesday', 'Muffin', 5, 12),
    (1007, 'Thursday', 'Cookie', 8, None), (1008, 'Thursday', 'Croissant', 6, None),
    (1009, 'Friday', 'Bagel', 4, None), (1010, 'Saturday', 'Muffin', 3, None),
    (1011, 'Friday', 'Croissant', 5, None), (1012, 'Saturday', 'Cookie', 10, None),
    (1013, 'Saturday', 'Croissant', 7, 24), (1014, 'Saturday', 'Muffin', 4, None),
    (1015, 'Saturday', 'Bagel', 6, None), (1016, '', 'Croissant', 3, None),
    (1017, 'Sunday', 'Muffin', 8, None), (1018, 'Sunday', 'Cookie', 6, None),
    (1019, 'Sunday', 'Croissant', 4, 14), (1020, 'Sunday', 'Bagel', 6, None),
]
ROWS = [dict(order=o, day=d, item=i, qty=q, price=PRICES[i],
             total=t if t is not None else q * PRICES[i]) for o, d, i, q, t in _RAW]
COLUMNS = ['Order', 'Day', 'Item', 'Quantity', 'Price ($)', 'Total ($)']

# ---------- facts computed from the table ----------
_wrong = [r for r in ROWS if r['total'] != r['qty'] * r['price']]
_missing_day = [r for r in ROWS if not r['day']]
_correct_rev = {i: sum(r['qty'] * r['price'] for r in ROWS if r['item'] == i) for i in PRICES}
_qty = {i: sum(r['qty'] for r in ROWS if r['item'] == i) for i in PRICES}
_orders_by_day = {d: sum(1 for r in ROWS if r['day'] == d) for d in DAYS}
_busiest = max(DAYS, key=_orders_by_day.get)
_weekend = sum(1 for r in ROWS if r['day'] in ('Saturday', 'Sunday'))
_top_rev_item = max(_correct_rev, key=_correct_rev.get)
_top_qty_item = max(_qty, key=_qty.get)
assert len(_wrong) == 3 and len(_missing_day) == 1
assert sorted(_orders_by_day.values())[-1] > sorted(_orders_by_day.values())[-2]  # unique busiest day
assert sorted(_correct_rev.values())[-1] > sorted(_correct_rev.values())[-2]      # unique top-revenue item
assert _top_qty_item != _top_rev_item                                              # makes question 10 non-trivial

# ---------- the 10 questions ----------
# kind: 'num' = number entered (tol = allowed difference), 'mc' = multiple choice
ITEMS = [
    dict(skill='Accuracy', kind='num', tol=0,
         text='In how many rows is the Total <strong>not</strong> equal to Quantity &times; Price?',
         answer=len(_wrong)),
    dict(skill='Accuracy', kind='num', tol=0,
         text='The total for order 1013 is wrong. What should it be (in $)?',
         answer=next(r['qty'] * r['price'] for r in ROWS if r['order'] == 1013)),
    dict(skill='Accuracy', kind='num', tol=0,
         text='One row is missing its Day. What is the order number of that row?',
         answer=_missing_day[0]['order']),
    dict(skill='Accuracy', kind='num', tol=0,
         text='How many orders were placed on Saturday?',
         answer=_orders_by_day['Saturday']),
    dict(skill='Math', kind='num', tol=0,
         text='How many croissants were sold in total during the week?',
         answer=_qty['Croissant']),
    dict(skill='Math', kind='num', tol=0,
         text='What was the total revenue of the week (in $), using the <strong>correct</strong> totals (Quantity &times; Price)?',
         answer=sum(_correct_rev.values())),
    dict(skill='Math', kind='num', tol=0.5,
         text='What percentage of all orders were weekend orders (Saturday or Sunday)? Round to a whole number.',
         answer=100 * _weekend / len(ROWS)),
    dict(skill='Math', kind='num', tol=0.05,
         text='What was the average quantity per order? Round to one decimal place.',
         answer=sum(r['qty'] for r in ROWS) / len(ROWS)),
    dict(skill='Communication', kind='mc',
         text='You are writing a one-sentence summary for the bakery owner. Which sentence is correct?',
         options=[f'{_busiest} was the busiest day, with {_orders_by_day[_busiest]} orders.',
                  f'Friday was the busiest day, with {_orders_by_day["Friday"] + 2} orders.',
                  'Every day of the week had the same number of orders.',
                  'Most orders were placed on weekdays before Wednesday.'],
         answer=0),
    dict(skill='Communication', kind='mc',
         text='A colleague wrote: <em>"We sold more ' + _top_qty_item.lower() + 's than anything else, so '
              + _top_qty_item.lower() + 's brought in the most money."</em> Which reply is correct?',
         options=['That is right, the most-sold item always brings in the most money.',
                  f'That is wrong: {_top_rev_item.lower()}s brought in the most money (${_correct_rev[_top_rev_item]}), '
                  f'because they cost more.',
                  'That is wrong: cookies brought in the most money.',
                  'We cannot tell from the table.'],
         answer=1),
]
N_ITEMS = len(ITEMS)
assert N_ITEMS == 10
for k, it in enumerate(ITEMS):
    it['n'] = k + 1


def is_correct(item, raw):
    if raw is None or str(raw).strip() == '':
        return False
    if item['kind'] == 'mc':
        try:
            return int(raw) == item['answer']
        except (TypeError, ValueError):
            return False
    try:
        x = float(str(raw).replace('$', '').replace('%', '').replace(',', '').strip())
    except ValueError:
        return False
    return abs(x - item['answer']) <= item['tol'] + 1e-9


def score(answers):
    """answers: list of 10 raw answers -> number correct."""
    return sum(is_correct(it, a) for it, a in zip(ITEMS, answers))


def draw_signal_items(k):
    """The k questions (numbers 1-10) whose score the recruiter sees."""
    return sorted(random.sample(range(1, N_ITEMS + 1), k))
