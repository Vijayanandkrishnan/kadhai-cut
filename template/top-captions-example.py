#!/usr/bin/env python3
"""Example (copy, then change words, times and pictures): a 23 s series intro: Proof Desk style in the Glow Tech look (kc-tech), captions above the head.
Speaker sits right of centre, head top about y 870; graphics live in the band above the captions (y 240-700) and the
left wall column (x 60-420, y 900-1300). Writes storyboard.json and plan.json beside this file."""
import json
from pathlib import Path

HERE = Path(__file__).parent
DUR = 23.067
ov = []


def add(piece, start, end, props, sound=None, behind=None):
    o = {'piece': piece, 'start': round(start, 3), 'end': round(end, 3), 'props': props}
    if sound: o['sound'] = sound
    if behind: o['behind'] = behind
    ov.append(o)


A0 = '/projects/PROJECT/assets/'
# hook: Business-la naan neraya thappu senjirukken
add('overlays/tag', 0.0, 4.8, {'index': '01', 'text': 'DAY', 'x': 72, 'y': 260})
add('overlays/ghost-stack', 0.15, 1.7, {'word': 'THAPPU', 'y': 520, 'size': 105, 'gap': 1.2}, sound='impact')
# sila decisions: success / loss (the money-split idea, kept to two words)
add('overlays/slot-word', 1.7, 3.36, {'word': 'SUCCESS', 'sub': 'SILA DECISIONS', 'y': 500, 'size': 84})
add('overlays/emoji-pop', 1.85, 3.3, {'image': A0 + 'emoji-chart-increasing.png', 'x': 200, 'y': 1150, 'size': 230, 'tilt': -8}, sound='pop')
add('overlays/emoji-pop', 3.5, 4.8, {'image': A0 + 'emoji-chart-decreasing.png', 'x': 200, 'y': 1150, 'size': 230, 'tilt': 8, 'jitter': 4})
add('overlays/slot-word', 3.36, 4.82, {'word': 'LOSS', 'sub': 'SILA DECISIONS', 'y': 500, 'size': 90}, sound='whoosh')
# lessons for you
add('overlays/rule-caption', 4.82, 6.4, {'caption': 'ELLAME UNGALUKKU', 'sub': 'EVERY LESSON, SHARED', 'index': '02', 'y': 560, 'x0': 72, 'x1': 1008})
# who I am
add('overlays/credit', 6.4, 7.6, {'role': 'FOUNDER', 'name': 'YOUR NAME', 'x': 72, 'y': 560})
A = '/projects/PROJECT/assets/'
def sticker(name, start, end, rot, enter='left', sound='pop'):
    add('overlays/sticker-pop', start, end, {'src': A + name + '-baked.png', 'baked': True, 'pad': 94, 'x': 235, 'y': 1130, 'w': 330, 'h': 300,
        'enter': enter, 'dur': .45, 'rot': rot, 'float': 6}, sound=sound)
sticker('laptop', 7.65, 8.88, -4)
sticker('mic', 8.88, 10.75, 3, 'slap')
sticker('box', 10.75, 12.06, -3, 'slap')
add('overlays/list', 7.55, 12.0, {'items': ['DIGITAL MARKETING', 'PODCAST STUDIO', 'E-COMMERCE'], 'x': 72, 'y': 250, 'step': 1.4, 'size': 54, 'numbered': True})
# not theory
add('overlays/ghost-stack', 12.06, 14.0, {'word': 'NO THEORY', 'y': 500, 'size': 88, 'gap': 1.2}, sound='impact')
# daily lesson + application
add('overlays/emoji-pop', 14.2, 16.4, {'image': A0 + 'emoji-calendar.png', 'x': 200, 'y': 1150, 'size': 230, 'tilt': -6}, sound='pop')
add('overlays/slot-word', 14.0, 16.48, {'word': 'DAILY LESSON', 'sub': '+ APPLICATION', 'y': 500, 'size': 76})
# real experiment, real results
sticker('flask', 16.48, 18.48, 4)
add('overlays/slot-word', 16.48, 18.48, {'word': 'REAL EXPERIMENT', 'sub': 'NOT THEORY', 'y': 380, 'size': 66})
add('overlays/slot-word', 17.4, 18.48, {'word': 'REAL RESULTS', 'sub': 'EVERY DAY', 'y': 560, 'size': 66}, sound='pop')
# business owner: follow
add('overlays/tag', 18.48, 21.4, {'index': '03', 'text': 'BUSINESS OWNERS', 'x': 72, 'y': 270})
add('overlays/fx-tap', 19.3, 21.48, {'label': 'FOLLOW', 'done': 'FOLLOWING', 'y': 520})
# ask: easy to say, I'll do it
add('overlays/big-word', 21.48, DUR, {'word': 'WATCH ME', 'y': 580, 'size': 140, 'width': 760}, behind='person')

storyboard = {
    'title': 'Series intro: mistakes, real experiments',
    'theme': 'kc-tech',
    'plan': 'plan.json',
    'footage': {'file': 'assets/take.mp4', 'uncut': True, 'duration': DUR},
    'captions': 'coal-tab',
    'captionPlacement': 'fixed',
    'captionsOnGraphics': True,
    'layouts': [{'at': 0, 'to': 'full', 'ramp': 0}],
    'zooms': [{'start': 21.48, 'end': DUR, 'scale': 1.03, 'rampIn': 0.4, 'rampOut': 0}],
    'effects': [],
    'overlays': ov,
    'transitions': [],
    'sections': [
        {'id': 'hook', 'title': 'Hook: mistakes, success, loss', 'start': 0, 'end': 6.4, 'job': 'hook'},
        {'id': 'who', 'title': 'Who: the speaker and three businesses', 'start': 6.4, 'end': 12.06, 'job': 'setup'},
        {'id': 'promise', 'title': 'Promise: daily lesson, real experiment, real results', 'start': 12.06, 'end': 18.48, 'job': 'story'},
        {'id': 'ask', 'title': 'Ask: follow, watch me', 'start': 18.48, 'end': DUR, 'job': 'ask'},
    ],
    'autoSounds': True,
}
plan = {'beats': [
    {'at': 0, 'said': 'Business-la naan neraya thappu senjirukken', 'idea': 'hook: confession of mistakes', 'visual': 'DAY 01 tag and THAPPU stacked', 'kind': 'text', 'piece': 'overlays/ghost-stack'},
    {'at': 1.7, 'said': 'Sila decisions enakku success', 'idea': 'some decisions won', 'visual': 'rising chart emoji', 'kind': 'object', 'piece': 'overlays/emoji-pop'},
    {'at': 3.36, 'said': 'Sila decisions enakku loss', 'idea': 'some decisions lost', 'visual': 'falling chart emoji, shaking', 'kind': 'object', 'piece': 'overlays/emoji-pop'},
    {'at': 4.82, 'said': 'ellame ungalukku useful', 'idea': 'lessons shared', 'visual': 'glowing rule caption', 'kind': 'text', 'piece': 'overlays/rule-caption'},
    {'at': 6.4, 'said': 'Naan <name>', 'idea': 'who I am', 'visual': 'founder credit', 'kind': 'talk', 'piece': 'overlays/credit'},
    {'at': 7.65, 'said': 'Digital Marketing Agency', 'idea': 'business one', 'visual': 'laptop sticker, list item 1', 'kind': 'object', 'piece': 'overlays/sticker-pop'},
    {'at': 8.88, 'said': 'Podcast Studio', 'idea': 'business two', 'visual': 'studio mic sticker, list item 2', 'kind': 'object', 'piece': 'overlays/sticker-pop'},
    {'at': 10.75, 'said': 'E-Commerce business', 'idea': 'business three', 'visual': 'parcel box sticker, list item 3', 'kind': 'object', 'piece': 'overlays/sticker-pop'},
    {'at': 12.06, 'said': 'verum theory kidaiyaadhu', 'idea': 'not theory', 'visual': 'NO THEORY stacked', 'kind': 'text', 'piece': 'overlays/ghost-stack'},
    {'at': 14.0, 'said': 'daily oru business lesson', 'idea': 'series format', 'visual': 'calendar emoji', 'kind': 'object', 'piece': 'overlays/emoji-pop'},
    {'at': 16.48, 'said': 'real experiment, real results', 'idea': 'proof promise', 'visual': 'lab flask sticker and two pills', 'kind': 'object', 'piece': 'overlays/sticker-pop'},
    {'at': 18.48, 'said': 'business owner-a irundhaa', 'idea': 'who it is for', 'visual': 'BUSINESS OWNERS tag', 'kind': 'talk', 'piece': 'overlays/tag'},
    {'at': 19.3, 'said': 'follow pannunga', 'idea': 'ask', 'visual': 'follow button tapped', 'kind': 'demo', 'piece': 'overlays/fx-tap'},
    {'at': 21.48, 'said': 'naan senju kaatren', 'idea': 'close', 'visual': 'WATCH ME behind the head', 'kind': 'text', 'piece': 'overlays/big-word'},
]}
json.dump(storyboard, open(HERE / 'storyboard.json', 'w'), indent=1)
json.dump(plan, open(HERE / 'plan.json', 'w'), indent=1)
print(len(ov), 'overlays')
