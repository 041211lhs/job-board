# -*- coding: utf-8 -*-
"""디스코드 알림: 매일 새 공고 / 마감 2일 전 / 금요일 누적 요약.
DISCORD_WEBHOOK 환경변수(GitHub Secrets)가 있을 때만 보낸다."""
import json, os, datetime, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(KST).date()
HOOK = os.environ.get('DISCORD_WEBHOOK', '')
SITE = os.environ.get('SITE_URL', '')

db = json.load(open(os.path.join(ROOT, 'docs', 'data', 'jobs.json'), encoding='utf-8'))
jobs = db['jobs']


def line(j):
    dl = j.get('deadline') or ''
    d = (datetime.date.fromisoformat(dl) - TODAY).days if dl else None
    dd = '상시' if d is None or d > 3650 else ('D-DAY' if d == 0 else f'D-{d}')
    if (j.get('posted') or '') > TODAY.isoformat():
        dd += f" · 아직 접수 전({j['posted'][5:].replace('-', '/')} 시작 예정, 바뀔 수 있음)"
    return f"• **{j.get('org_key') or j['org']}** {j['title'][:60]} `{'/'.join(j.get('kinds', []))}` `{','.join(j.get('regions', []))}` {dd} <{j['url']}>"


def send(title, lines):
    if not lines:
        return
    chunks, cur = [], f'**{title}**\n'
    for l in lines:
        if len(cur) + len(l) + 1 > 1900:
            chunks.append(cur); cur = ''
        cur += l + '\n'
    chunks.append(cur + (f'\n전체 보기: {SITE}' if SITE else ''))
    for c in chunks:
        req = urllib.request.Request(HOOK, data=json.dumps({'content': c}).encode(), headers={'Content-Type': 'application/json', 'User-Agent': 'job-bot'})
        urllib.request.urlopen(req, timeout=20)


def wanted(j):
    return j.get('alert')  # 기준은 collect.py의 wanted()


new = [jobs[i] for i in db.get('new_today', []) if i in jobs and wanted(jobs[i])]
new.sort(key=lambda j: (not j.get('target'), j.get('deadline') or '9999'))
INTERN = {'체험형 인턴', '채용형 인턴', '서포터즈'}


def is_intern(j):
    return j.get('target') and set(j.get('kinds', [])) & INTERN


first = [j for j in new if is_intern(j)]
rest = [j for j in new if not is_intern(j)]
send(f'🎯 관심 기관 인턴·서포터즈 새 공고 {len(first)}건 ({TODAY:%m/%d})', [line(j) for j in first])
send(f'📢 그 외 새 공고 {len(rest)}건 ({TODAY:%m/%d})', [line(j) for j in rest])

# 미리 등록됐던 공고의 접수가 시작되는 날 / 접수 기간이 바뀐 날
started = [j for j in jobs.values() if j.get('open') and is_intern(j) and j.get('posted') == TODAY.isoformat() and j.get('first_seen', '')[:10] < TODAY.isoformat()]
send(f'🎯 오늘 접수 시작 {len(started)}건', [line(j) for j in started])
moved = [j for j in jobs.values() if j.get('open') and is_intern(j) and (j.get('changed') or {}).get('on') == TODAY.isoformat()]
send(f'🔁 접수 기간 변경 {len(moved)}건', [line(j) + f" (이전 {j['changed']['from']} → {j['posted']}~{j['deadline']})" for j in moved])

# 인턴은 놓치지 않게 7일 전·당일에도 다시 알림 (2일 전은 아래 공통 알림)
for n, label in ((7, '마감 7일 전'), (0, '오늘 마감')):
    day = (TODAY + datetime.timedelta(days=n)).isoformat()
    again = [j for j in jobs.values() if j.get('open') and is_intern(j) and j.get('deadline') == day]
    send(f'🎯 인턴·서포터즈 {label} {len(again)}건', [line(j) for j in again])

# 예상 시기 시작일과 매주 월요일에, 아직 안 뜬 공고를 알려 줌
watch = json.load(open(os.path.join(ROOT, 'docs', 'data', 'watch.json'), encoding='utf-8'))
WEEK = (TODAY + datetime.timedelta(days=7)).isoformat()
due = [w for w in watch if not w.get('found') and not w.get('unknown')
       and (w['from'] == TODAY.isoformat() or (TODAY.weekday() == 0 and w['from'] <= WEEK and TODAY.isoformat() <= w['to']))]
send('🗓 곧 뜰 수 있는 인턴 (예년 기준 예상)', [f"• **{w['org']}** {w['title']} · {w['basis']} <{w['url']}>" for w in due])

soon = [j for j in jobs.values() if j.get('open') and j.get('target') and j.get('deadline') == (TODAY + datetime.timedelta(days=2)).isoformat()]
send(f'⏰ 마감 2일 전 {len(soon)}건', [line(j) for j in soon])

if TODAY.weekday() == 4:  # 금요일
    allopen = sorted([j for j in jobs.values() if j.get('open') and j.get('target')], key=lambda j: j.get('deadline') or '9999')
    week = [j for j in jobs.values() if j.get('target') and j.get('first_seen', '')[:10] >= (TODAY - datetime.timedelta(days=6)).isoformat()]
    send(f'🗂 금요일 요약 · 이번 주 새 공고 {len(week)}건 · 지금 진행 중 {len(allopen)}건 (마감 순)', [line(j) for j in allopen])
if os.environ.get('RUN_EVENT') == 'workflow_dispatch':  # 직접 실행 시 연결 확인 메시지
    allopen = sorted([j for j in jobs.values() if j.get('open') and j.get('target')], key=lambda j: j.get('deadline') or '9999')
    send(f'🔔 연결 확인 · 지금 진행 중인 관심 기관 공고 {len(allopen)}건 (마감 임박 5건)', [line(j) for j in allopen[:5]])
print('알림 완료', len(new), len(soon))
