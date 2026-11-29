from hashlib import sha256
import json
from .messages import LOW, MID, HIGH, DONE, PART, ZERO, OFF, EXTRA, BETTER, WORSE, SAME

# Version the cache so old saved exam jokes do not hide the new bank.
VERSION = 'humor-v13-tr2'

def stable_key(*values):
    return int(sha256(str(values).encode()).hexdigest()[:7], 16)

def lang(language):
    return 'tr' if str(language).startswith('tr') else 'en'

def pick(pool, key, language):
    entries = pool[lang(language)]
    return entries[key % len(entries)]

# Short, independently authored follow-ups keep risk messages varied.
FOLLOW = {
    'tr': ('', ' Sıradaki görevle başla.', ' Planı kontrol et.', ' Küçük adımlar da sayılır.', ' Uykuyu ihmal etme.'),
    'en': ('', ' Start with the next task.', ' Check the plan.', ' Small steps count.', ' Protect your sleep.'),
}

def joke(score, key, language='en'):
    language = lang(language)
    pool = LOW if score <= 30 else MID if score <= 60 else HIGH
    return pick(pool, key, language) + FOLLOW[language][(key // len(pool[language])) % len(FOLLOW[language])]

def message_for(user, exam, result, language='en'):
    from .models import HumorMessage
    language = lang(language)
    key = sha256(json.dumps([VERSION, exam.pk, result], sort_keys=True).encode()).hexdigest()
    existing = HumorMessage.objects.filter(user=user, context_key=key, language=language).first()
    if existing:
        return existing.text
    recent = set(HumorMessage.objects.filter(user=user, language=language).order_by('-created_at').values_list('text', flat=True)[:20])
    seed = stable_key(user.pk, exam.pk, key)
    pool = LOW if result['score'] <= 30 else MID if result['score'] <= 60 else HIGH
    for offset in range(len(pool[language])):
        text = joke(result['score'], seed + offset, language)
        base = pick(pool, seed + offset, language)
        if not any(base in previous for previous in recent):
            break
    whole, fraction = divmod(result['remaining'], 100)
    if language == 'tr':
        work = (f"{whole} tam not ve bir notun %{fraction}'i" if whole and fraction else
                f"bir notun %{fraction}'i" if fraction else f"{whole} not")
        context = f"{exam.course.name}: {result['days']} gün kaldı. Kalan çalışma: {work}."
    else:
        context = f"{exam.course.name}: {result['days']} days, {result['remaining']/100:g} notes worth of work left."
    obj, _ = HumorMessage.objects.get_or_create(user=user, context_key=key, language=language, defaults={'text': context + ' ' + text})
    return obj.text

def progress_message(user, day, actual, goal, language='en'):
    language = lang(language)
    if not goal and not actual:
        pool, prefix = OFF, ''
    elif actual > (goal or 0):
        pool = EXTRA
        prefix = ('Hedefi aştın! ' if language == 'tr' else 'Goal exceeded! ') if goal else ('Hedef olmadan da çalıştın! ' if language == 'tr' else 'You studied without a target! ')
    elif actual == goal:
        pool, prefix = DONE, ''
    elif actual == 0:
        pool = ZERO
        prefix = 'Slaytların seni özledi. ' if language == 'tr' else ''
    else:
        pool, prefix = PART, ''
    return prefix + pick(pool, stable_key(user.pk, str(day), actual, goal), language)

def daily_message(user, day, actual, goal, language='en'):
    return progress_message(user, day, actual, goal, language)

def scenario_message(rows, comparison, language):
    deltas = [r['delta'] for r in rows if r['delta'] is not None]
    if any(d > 0 for d in deltas) or comparison[1] > comparison[0]:
        pool = WORSE
    elif any(d < 0 for d in deltas) or comparison[1] < comparison[0]:
        pool = BETTER
    else:
        pool = SAME
    return pick(pool, stable_key(deltas, comparison), language)
