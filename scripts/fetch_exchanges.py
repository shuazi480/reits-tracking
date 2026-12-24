#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据中心 REITs 每周官方数据抓取（仅用 Python 标准库）
用法: python3 scripts/fetch_exchanges.py [--days 8]
输出: snapshots/raw_YYYYMMDD.json + 与上一期快照的差异摘要（stdout）
接口均为 2026-12-24 实测可用的交易所官方数据接口，详见 README.md。
"""
import json, os, re, sys, time, glob, random, argparse, urllib.request, urllib.parse
from datetime import date, timedelta

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP_DIR = os.path.join(BASE, 'snapshots')
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'

IDC_KW = ['数据中心', '智算', '算力', '万国', '润泽', '世纪互联', '世纪泓源', '世纪乌兰',
          '中金数据', '奥飞', '中联数据', '江天', '有孚', '汇信', '光环新网', '证通', '远景']
ABS_KW = ['世纪', '万国', '中金', '泓源', '奥飞', '有孚', '中联', '汇信', '乌兰', '数据']
SZSE_KW = ['数据中心', '智算', '算力', '润泽', '万国', '世纪', '奥飞', '中联', '江天', '有孚', '汇信', '光环', '证通', '远景']

SSE_STATUS = {'0': '已申报', '1': '已受理', '2': '已反馈', '3': '已接收反馈意见', '4': '通过',
              '5': '未通过', '8': '终止', '9': '中止', '10': '已回复交易所意见', '11': '提交注册', '12': '注册生效'}


def get(url, referer, timeout=30):
    last = None
    for _ in range(2):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Referer': referer})
            return urllib.request.urlopen(req, timeout=timeout).read().decode('utf-8', 'ignore')
        except Exception as e:
            last = e
            time.sleep(2)
    raise last


def get_json(url, referer):
    return json.loads(get(url, referer))


def hit(text, kws):
    return any(k in (text or '') for k in kws)


def fetch_sse_projects():
    rows, seen = [], set()
    for page in (1, 2, 3, 4):
        u = ('https://query.sse.com.cn/commonSoaQuery.do?isPagination=true&bond_type=4&sqlId=ZQ_XMLB'
             '&pageHelp.pageSize=50&pageHelp.cacheSize=1&pageHelp.pageNo=%d&pageHelp.beginPage=%d' % (page, page))
        d = get_json(u, 'https://www.sse.com.cn/reits/home/')
        data = d.get('pageHelp', {}).get('data', [])
        if not data:
            break
        for r in data:
            key = r.get('BOND_NUM')
            if key in seen:
                continue
            seen.add(key)
            txt = r.get('AUDIT_NAME', '') + r.get('FULL_NAME', '') + r.get('PRIORITY_NAME', '')
            if hit(txt, IDC_KW):
                rows.append({
                    'bond_num': key, 'name': r.get('AUDIT_NAME'), 'originator': r.get('FULL_NAME'),
                    'plan': r.get('PRIORITY_NAME'), 'manager': r.get('WRITER_NAME'),
                    'status': SSE_STATUS.get(r.get('AUDIT_STATUS'), r.get('AUDIT_STATUS')),
                    'status_raw': r.get('AUDIT_STATUS'), 'publish_date': r.get('PUBLISH_DATE'),
                    'accept_date': r.get('ACCEPT_DATE'), 'plan_amount_yi': r.get('PLAN_ISSUE_AMOUNT'),
                    'reits_type': '扩募' if r.get('REITS_TYPE') == '1' else '首发',
                    'detail_url': 'https://www.sse.com.cn/reits/info/index_detail.shtml?audit_id=' + str(key)})
    return rows


def fetch_sse_bulletins(start, end):
    u = ('https://query.sse.com.cn/commonSoaQuery.do?sqlId=REITS_BULLETIN&isPagination=true&fundCode='
         '&startDate=%s&endDate=%s&pageHelp.pageSize=100&pageHelp.cacheSize=1&pageHelp.pageNo=1&pageHelp.beginPage=1' % (start, end))
    d = get_json(u, 'https://www.sse.com.cn/reits/home/')
    out = []
    for r in d.get('result', []):
        if hit(r.get('title', '') + r.get('fundExtAbbr', ''), IDC_KW):
            out.append({'date': r.get('sseDate'), 'code': r.get('securityCode'), 'abbr': r.get('fundExtAbbr'),
                        'title': r.get('title'), 'url': 'https://www.sse.com.cn' + r.get('url', '')})
    return out


def fetch_szse_projects():
    rows, seen = [], set()
    for biz in (21, 23):  # 21 首发, 23 扩募/新购入
        u = ('https://reits.szse.cn/api/reits/projectrends/query?pageIndex=0&pageSize=100&keywords='
             '&biztypsb=%d&bizType=2&random=%f' % (biz, random.random()))
        d = get_json(u, 'https://reits.szse.cn/projectdynamic/index.html')
        for r in d.get('data', []):
            key = r.get('prjid')
            if key in seen:
                continue
            seen.add(key)
            txt = str(r.get('cmpnm', '')) + str(r.get('primitiveInterestsor', '')) + str(r.get('specialPlanName', ''))
            if hit(txt, IDC_KW):
                rows.append({'prjid': key, 'name': r.get('cmpnm'), 'originator': r.get('primitiveInterestsor'),
                             'status': r.get('prjst'), 'update_date': r.get('updtdt'), 'accept_date': r.get('acptdt'),
                             'type': r.get('biztypsbName'), 'asset_type': r.get('issueTargetName'),
                             'plan_amount_yi': r.get('maramt'), 'plan': r.get('specialPlanName')})
    return rows


def fetch_szse_disc():
    out, seen = [], set()
    for kw in SZSE_KW:
        u = ('https://reits.szse.cn/api/reits/infodisc/query?pageIndex=0&pageSize=50&keywords=%s'
             '&disclosedStartDate=&disclosedEndDate=&catalog=&bizType=2&random=%f' % (urllib.parse.quote(kw), random.random()))
        try:
            d = get_json(u, 'https://reits.szse.cn/disclosure/index.html')
        except Exception:
            continue
        for r in d.get('data', []):
            for s in r.get('subInfoDisclosureList') or []:
                fid = s.get('dfid')
                if fid in seen:
                    continue
                seen.add(fid)
                out.append({'dfid': fid, 'date': s.get('ddt') or r.get('ddt'), 'fund': r.get('cmpnm'),
                            'title': s.get('dfnm'),
                            'url': 'https://reportdocs.static.szse.cn' + (s.get('dfpth') or '')})
        time.sleep(0.3)
    return sorted(out, key=lambda x: x.get('date') or '', reverse=True)


def fetch_sse_abs(start, end):
    out = []
    for action in ('债券上市', '债券发行'):
        u = ('https://query.sse.com.cn/commonQuery.do?isPagination=true&pageHelp.pageSize=100'
             '&sqlId=COMMON_SSEBOND_SY_YWTS_GD_CX_L_NEW&bulletinType=%s&actionType=%s'
             '&STARTDATE=%s&ENDDATE=%s&pageHelp.pageNo=1&pageHelp.beginPage=1&pageHelp.cacheSize=1'
             % (urllib.parse.quote('证券公司资产支持证券'), urllib.parse.quote(action), start, end))
        try:
            d = get_json(u, 'https://bond.sse.com.cn/disclosure/more/index.shtml')
        except Exception:
            continue
        for r in d.get('result', []):
            if hit(r.get('BOND_ABBR', ''), ABS_KW):
                out.append({'date': r.get('START_DATE'), 'code': r.get('BOND_CODE'), 'abbr': r.get('BOND_ABBR'),
                            'action': r.get('ACTION'), 'issue_value_yi': r.get('ISSUE_VALUE'),
                            'note': '关键词候选，需人工确认是否为数据中心项目',
                            'url': 'https://bond.sse.com.cn/disclosure/info/index.shtml?BONDCODE=' + str(r.get('BOND_CODE'))})
    return out


def fetch_ndrc():
    out = []
    try:
        html = get('https://www.ndrc.gov.cn/xxgk/zcfb/tz/', 'https://www.ndrc.gov.cn/')
        for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>([^<]{6,120})</a>', html):
            title = m.group(2).strip()
            if re.search(r'REITs|不动产投资信托|数据中心', title):
                href = m.group(1)
                if href.startswith('/'):
                    href = 'https://www.ndrc.gov.cn' + href
                out.append({'title': title, 'url': href})
    except Exception:
        pass
    return out


def diff(prev, cur):
    lines = []
    if not prev:
        return ['首次运行，无历史对比。']
    pm = {r['bond_num']: r for r in prev.get('sse_projects', [])}
    for r in cur.get('sse_projects', []):
        p = pm.get(r['bond_num'])
        if p and (p.get('status_raw') != r.get('status_raw') or p.get('publish_date') != r.get('publish_date')):
            lines.append('[上交所项目变化] %s: %s(%s) -> %s(%s)' % (r['name'], p.get('status'), p.get('publish_date'), r['status'], r['publish_date']))
        elif not p:
            lines.append('[上交所新项目] %s %s %s' % (r['name'], r['status'], r['publish_date']))
    sm = {r['prjid']: r for r in prev.get('szse_projects', [])}
    for r in cur.get('szse_projects', []):
        p = sm.get(r['prjid'])
        if p and (p.get('status') != r.get('status') or p.get('update_date') != r.get('update_date')):
            lines.append('[深交所项目变化] %s: %s(%s) -> %s(%s)' % (r['name'], p.get('status'), p.get('update_date'), r['status'], r['update_date']))
        elif not p:
            lines.append('[深交所新项目] %s %s %s' % (r['name'], r['status'], r['update_date']))
    pb = {b['url'] for b in prev.get('sse_bulletins', [])}
    for b in cur.get('sse_bulletins', []):
        if b['url'] not in pb:
            lines.append('[上交所新公告] %s %s %s' % (b['date'], b['code'], b['title']))
    pd = {x['dfid'] for x in prev.get('szse_disc', [])}
    for x in cur.get('szse_disc', []):
        if x['dfid'] not in pd:
            lines.append('[深交所新披露] %s %s' % (x['date'], (x['title'] or '')[:80]))
    pa = {a['code'] for a in prev.get('sse_abs', [])}
    for a in cur.get('sse_abs', []):
        if a['code'] not in pa:
            lines.append('[上交所ABS候选] %s %s(%s) %s %s亿' % (a['date'], a['abbr'], a['code'], a['action'], a['issue_value_yi']))
    return lines or ['与上期快照相比无新增变化。']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=8)
    args = ap.parse_args()
    today = date.today()
    start = (today - timedelta(days=args.days)).isoformat()
    end = today.isoformat()
    snap = {'fetched_at': today.isoformat(), 'window': [start, end], 'errors': []}
    for key, fn in [('sse_projects', fetch_sse_projects), ('sse_bulletins', lambda: fetch_sse_bulletins(start, end)),
                    ('szse_projects', fetch_szse_projects), ('szse_disc', fetch_szse_disc),
                    ('sse_abs', lambda: fetch_sse_abs(start, end)), ('ndrc', fetch_ndrc)]:
        try:
            snap[key] = fn()
            print('%s: %d 条' % (key, len(snap[key])))
        except Exception as e:
            snap[key] = []
            snap['errors'].append('%s: %s' % (key, e))
            print('%s 抓取失败: %s' % (key, e))
    os.makedirs(SNAP_DIR, exist_ok=True)
    prev_files = sorted(glob.glob(os.path.join(SNAP_DIR, 'raw_*.json')))
    prev = json.load(open(prev_files[-1])) if prev_files else None
    out_path = os.path.join(SNAP_DIR, 'raw_%s.json' % today.strftime('%Y%m%d'))
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)
    print('\n===== 与上期差异 =====')
    for line in diff(prev, snap):
        print(line)
    print('\n快照已保存: %s' % out_path)
    if snap['errors']:
        print('注意: 部分来源抓取失败，需按 README 手动补抓。')


if __name__ == '__main__':
    main()
