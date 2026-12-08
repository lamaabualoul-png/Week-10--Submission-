"""10 inputs per task. Sentiment has labels; bug cases have keywords for a rough quality check."""

SENTIMENT = [
    ("I absolutely love this phone, the battery lasts forever.", "positive"),
    ("Terrible service, I waited an hour and nobody helped me.", "negative"),
    ("The package arrived on Tuesday.", "neutral"),
    ("Best pizza I've had in years, will come again!", "positive"),
    ("The app keeps crashing and support ignores my emails.", "negative"),
    ("The meeting is scheduled for 3 PM in room 204.", "neutral"),
    ("What a wonderful surprise, thank you so much!", "positive"),
    ("Worst purchase ever, it broke after one day.", "negative"),
    ("The store opens at nine and closes at six.", "neutral"),
    ("Gorgeous design and super fast shipping, five stars.", "positive"),
]

BUGS = [
    ("def avg(xs):\n    return sum(xs) / len(xs)\nprint(avg([]))", ["zero", "empty"]),
    ("def add(item, items=[]):\n    items.append(item)\n    return items", ["mutable", "default"]),
    ("for i in range(len(a)+1):\n    print(a[i])", ["index", "range", "off"]),
    ("def f(d):\n    return d['key']\nf({})", ["keyerror", "missing", "get"]),
    ("x = '5' + 3", ["type", "str", "int"]),
    ("i = 0\nwhile i < 10:\n    print(i)", ["increment", "infinite", "never"]),
    ("def fact(n):\n    return n * fact(n-1)", ["base", "recurs", "infinite"]),
    ("with open('f.txt') as fh:\n    pass\nprint(fh.read())", ["closed", "outside", "with"]),
    ("lst = [1,2,3]\nfor x in lst:\n    if x == 2:\n        lst.remove(x)", ["modif", "iterat", "skip"]),
    ("a = [1,2,3]\nb = a\nb.append(4)\nprint(a)  # expected [1,2,3]", ["reference", "alias", "copy"]),
]
