"""Word-play Quads links: fun things about players' names (Derek, Dec 19 2026: fewer "First name Jalen", more creative).

Every link is about letters fans can check on the board, and each has a "near" set: players a fan could argue fit
(a food word hidden inside a longer name, a sound-alike, a Y that some count as a vowel). The generator keeps
near players off a board that uses the link, so there is never a fifth player who might fit.
"""
import re, unicodedata

SUFFIX = re.compile(r"\s+(Jr\.?|Sr\.?|II|III|IV|V)$", re.I)

def plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))

def parts(name):
    """First and last name tokens, accents dropped, suffix removed; tokens also split on hyphens."""
    base = plain(SUFFIX.sub("", name)).strip()
    words = base.split()
    toks = [t for w in words for t in re.split(r"[-]", w) if t]
    return words, [re.sub(r"[^a-z]", "", t.lower()) for t in toks]

FOOD = {"rice", "lamb", "bean", "beans", "berry", "cherry", "peach", "peaches", "apple", "olive", "honey", "sugar", "salt",
        "pepper", "peppers", "ham", "bacon", "butter", "cookie", "candy", "cheese", "bread", "burger", "corn", "kale", "plum",
        "lemon", "lime", "melon", "mango", "nut", "nutt", "curry", "trout", "salmon", "bass", "pike", "strawberry", "fig",
        "cream", "steak", "rib", "ribs", "tea", "bun", "pea", "grape", "turkey", "chicken", "duck", "beef",
        "waffle", "biscuit", "ginger", "mint", "basil", "nacho", "taco", "kiwi", "herring", "crab"}
FOOD_NEAR = {"oates", "pie", "coffey", "currie", "frye", "fry", "chip", "cobb", "hamm", "rhys", "lambo", "bacca", "pepe"}
ANIMAL = {"fox", "wolf", "wolfe", "bird", "lamb", "bull", "bear", "hawk", "crow", "finch", "robin", "swan", "lion", "trout",
          "salmon", "bass", "pike", "beaver", "hare", "raven", "mink", "mole", "partridge", "parrot", "peacock", "duck",
          "turkey", "chicken", "crab", "herring", "moose", "seal", "eagle", "falcon", "hawke", "wren", "drake", "colt",
          "buck", "hart", "hogg", "lyon", "lyons", "jay", "fish", "whale", "shark", "roach", "steer", "doe", "pigeon"}
ANIMAL_NEAR = {"drake", "colt", "buck", "hart", "hogg", "lyon", "lyons", "jay", "steer", "doe", "hawke", "wolfe", "beare",
               "crabbe", "cobb", "kidd", "kid", "byrd", "burd", "hawkins", "foxx", "bullock"}
COLOUR = {"brown", "green", "white", "black", "gray", "grey", "blue", "gold", "pink", "silver"}
COLOUR_NEAR = {"greene", "browne", "whyte", "golden", "rose", "red", "redd", "scarlett", "amber", "coral", "tan", "orange",
               "violet", "olive", "lavender", "grey", "gray", "blau", "weiss", "schwarz"}

JOB = {"butler", "miller", "carter", "porter", "fisher", "hunter", "turner", "cooper", "baker", "cook", "mason", "taylor", "archer",
       "shepherd", "gardner", "farmer", "fowler", "barber", "brewer", "walker", "weaver", "painter", "potter", "sawyer", "slater",
       "tanner", "thatcher", "wright", "chandler", "fletcher", "glover", "marshall", "parker", "sexton", "skinner", "smith", "spooner",
       "stewart", "tucker", "webb", "webster", "dyer", "bishop", "knight", "king", "judge", "sheriff", "fireman", "banker", "trainor",
       "driver", "dancer", "singer", "drummer", "page", "steward", "carver", "collier", "cutler", "hooper", "packer", "palmer",
       "piper", "plummer", "proctor", "ranger", "rider", "roper", "saylor", "sailor", "scribner", "squire", "teller", "trapper",
       "warden", "wheeler", "jester", "porter"}
# a plain everyday job today, that a fan would get without a dictionary
JOB_SURE = {"butler", "miller", "carter", "porter", "fisher", "hunter", "cooper", "baker", "cook", "mason", "archer", "shepherd",
            "gardner", "farmer", "barber", "brewer", "weaver", "painter", "potter", "tanner", "glover", "judge", "banker", "driver",
            "dancer", "singer", "drummer", "plummer", "sailor", "teller", "trapper", "warden", "jester"}

def has_word(toks, words, sub_min=4):
    return any(t in words for t in toks)

def hidden(toks, words, sub_min=4):
    """a word of sub_min+ letters hidden inside a longer name part (Hamilton has no ham, but Lambert has lamb)"""
    return any(w in t and w != t for t in toks for w in words if len(w) >= sub_min)

def cats_for(names, add):
    """names: {pid: full name}. add(cid, type, label, members, near=...)"""
    food, food_n, ani, ani_n, col, col_n = set(), set(), set(), set(), set(), set()
    allit, vowel, vowel_n, dbl, short, short_n = set(), set(), set(), set(), set(), set()
    job, job_n, two, two_n = set(), set(), set(), set()
    firsts = {}
    for n in names.values():
        w_, t_ = parts(n)
        if len(w_) >= 2 and t_: firsts[t_[0]] = firsts.get(t_[0], 0) + 1
    for pid, n in names.items():
        words, toks = parts(n)
        if len(words) < 2 or not toks: continue
        first, last = toks[0], toks[-1]
        if has_word(toks, FOOD - FOOD_NEAR): food.add(pid)
        if has_word(toks, FOOD | FOOD_NEAR) or hidden(toks, FOOD): food_n.add(pid)
        if has_word(toks, ANIMAL - ANIMAL_NEAR): ani.add(pid)
        if has_word(toks, ANIMAL | ANIMAL_NEAR) or hidden(toks, ANIMAL): ani_n.add(pid)
        lastw = re.sub(r"[^a-z]", "", plain(words[-1]).lower())
        if lastw in JOB_SURE: job.add(pid)
        if lastw in JOB or lastw.rstrip("s") in JOB or hidden([lastw], JOB_SURE): job_n.add(pid)
        if firsts.get(lastw, 0) >= 4 and lastw not in JOB: two.add(pid)          # James Harden? no: LeBron James, Chris Paul, Paul George
        if firsts.get(lastw, 0) >= 1 or lastw in JOB: two_n.add(pid)
        if lastw in COLOUR: col.add(pid)
        if lastw in COLOUR | COLOUR_NEAR or hidden([lastw], COLOUR): col_n.add(pid)
        # same first letter for first and last name (Kyle Korver)
        fw, lw = plain(words[0]), plain(words[-1])
        if fw[0].isalpha() and fw[0].lower() == lw[0].lower(): allit.add(pid)
        letters = re.sub(r"[^a-z]", "", " ".join(toks))
        vs = set(c for c in letters if c in "aeiou")
        if len(vs) == 1:
            (vowel_n if "y" in letters else vowel).add(pid)
            vowel_n.add(pid)
        if re.search(r"(.)\1", first) and re.search(r"(.)\1", last): dbl.add(pid)
        full = re.sub(r"[^a-z]", "", plain(" ".join(words)).lower())
        if SUFFIX.search(n): short_n.add(pid) if len(full) <= 9 else None
        elif len(full) <= 9: short.add(pid)
        if len(full) <= 10: short_n.add(pid)          # 10 letters: too close to call by eye, keep off the board
    add("wp:food", "wordplay", "Food in their name", food, near=food_n, hint="Hungry yet?")
    add("wp:animal", "wordplay", "An animal in their name", ani, near=ani_n, hint="Think zoo, farm or forest")
    add("wp:colour", "wordplay", "Last name is a colour", col, near=col_n, hint="Grab the crayons")
    add("wp:allit", "wordplay", "First and last name start with the same letter", allit, near=allit, hint="Say them out loud")
    add("wp:vowel", "wordplay", "Only one vowel in the whole name", vowel, near=vowel_n, hint="Count the A, E, I, O and U")
    add("wp:double", "wordplay", "Double letters in both names", dbl, near=dbl, hint="Look for letters that come in pairs")
    add("wp:job", "wordplay", "Last name is a job", job, near=job_n | job, hint="What do they do for a living?")
    add("wp:two", "wordplay", "Last name is also a first name", two, near=two_n | two, hint="Two first names")
    add("wp:short", "wordplay", "Full name has 9 letters or fewer", short, near=short_n, hint="Count the letters")
