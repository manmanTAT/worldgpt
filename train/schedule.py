"""Deterministic sample schedule. No model or CUDA imports."""
import random

def rounds(items, steps, seed, key):
    out = []
    r = 0
    while len(out) < steps:
        order = list(items)
        random.Random(f'{seed}/{key}/{r}').shuffle(order)
        out += order
        r += 1
    return out[:steps]

def schedule(names, steps, seed, clips=()):
    """Round-robin over shuffled (world, mode); every pair appears once per round.
 With clips: every 4 steps = 2 world steps, 1 text clip, 1 hand clip (all clips SELF)."""
    pairs = [(n, m) for n in names for m in ['SELF', 'CROSS']]
    if not clips:
        out = []
        r = 0
        while len(out) < steps:
            order = list(pairs)
            random.Random(seed * 1000 + r).shuffle(order)
            out += order
            r += 1
        return out[:steps]
    text = [(c['id'], 'SELF') for c in clips if c['category'] == 'text']
    hand = [(c['id'], 'SELF') for c in clips if c['category'] == 'finger']
    if not names:
        t = iter(rounds(text, steps, seed, 't'))
        h = iter(rounds(hand, steps, seed, 'h'))
        return [next(t) if i % 2 == 0 else next(h) for i in range(steps)]
    w = iter(rounds(pairs, steps, seed, 'w'))
    t = iter(rounds(text, steps, seed, 't'))
    h = iter(rounds(hand, steps, seed, 'h'))
    return [next(w) if i % 4 < 2 else next(t) if i % 4 == 2 else next(h) for i in range(steps)]

def ddp_plan(names, clips, steps, world_size, seed):
    """Each expert trains one world, one text and one finger clip per step."""
    assert names and clips and world_size == 3
    world_names=rounds(sorted(names), steps, seed, 'world_mixed')
    texts=rounds([(c['id'],'SELF') for c in clips if c['category']=='text'], steps, seed, 'text')
    fingers=rounds([(c['id'],'SELF') for c in clips if c['category']=='finger'], steps, seed, 'finger')
    out=[]
    for i in range(steps):
        mode='SELF' if i%2==0 else 'CROSS'
        out.append([(world_names[i],mode), texts[i], fingers[i]])
    return out


