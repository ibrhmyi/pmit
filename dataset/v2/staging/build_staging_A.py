"""Build searcher-A staging tables from staging/src/*.jsonl.

Usage: python3 dataset/v2/staging/build_staging_A.py
Reads only dataset/v2/staging/src/*.jsonl, dataset/v2/search/{needs_page_read,screen_A,log_A}.csv and the
v1 release tables (read-only). Writes dataset/v2/staging/*_A.csv and appends missing snippet rows to
dataset/v2/search/needs_page_read.csv. Claims are copied as recorded (never edited).
Applies PROTOCOL_v2.md sections 1-10 and the 2026-12-01 amendments AM1-AM10 (searcher A only).
"""
import csv, json, os, re, sys, datetime
from collections import Counter, defaultdict
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src')
V2 = os.path.dirname(HERE)
SEARCH = os.path.join(V2, 'search')
V1 = os.path.join(os.path.dirname(V2), 'release', 'data')

VOCAB = {
    'venue_tier': {'crypto_prediction_market', 'regulated_event_contract', 'betting_exchange'},
    'conduct_type': {'insider_mnpi', 'outcome_control', 'manipulation', 'wash_or_self_trading', 'oracle_resolution',
                     'resolution_tampering', 'public_data_leak', 'unclear'},  # AM2
    'information_type': {'classified_government', 'corporate_confidential', 'outcome_control', 'leak', 'unknown'},
    'detected_by': {'platform_surveillance', 'regulator', 'onchain_analyst', 'journalist', 'self_disclosure', 'tip',
                    'market_participant', 'target', 'unknown'},  # AM3
    'dedupe': {'new_case', 'new_claim_existing_case', 'duplicate'},
}
POSITIVE = {'insider_mnpi', 'outcome_control'}
READ_VIA = {'curl', 'curl_pdf', 'curl_pdf_page_images', 'curl_wp_api', 'git_clone', 'search_result', 'page_reader',
            'v1_extractor'}  # AM6: curl_wp_api added; address_read_via uses the same list
SCREEN_DECISIONS = {'include', 'exclude', 'pending'}  # AM5
WALLET_READ_VIA = {'curl_raw': 'curl_pdf', 'pdf_page_image': 'curl_pdf_page_images', 'git_raw': 'git_clone'}
GRADES = ['E1', 'E2', 'E3', 'E4', 'E5', 'E6']
READ_STATUSES = {'read', 'read_in_v1'}
# Actor names met in sources during this sweep; none may appear outside URL fields.
ACTOR_NAMES = ['Zacharia', 'Fabian', 'Santos', 'Spagnuolo', 'Van Dyke', 'Kaptur', 'Langford', 'Healey', 'Goldstein',
               'Bautista', 'Davies', 'Yakobov', 'Makihara', 'Vaiman', 'Sirolly', 'Perez', 'Moran', 'Enriquez',
               'Midgley', 'Cloobeck', 'Buckhout', 'Topalov', 'Avram']
URL_FIELDS = {'url', 'post_url', 'source_url', 'first_flag_source', 'news_utc_source1', 'news_utc_source2'}

CASE_COLS = ['case_id', 'title', 'category', 'platform', 'family', 'case_grade', 'grades_present', 'grade_if_confirmed',
             'event_date', 'event_date_precision', 'first_claim_date', 'n_claims', 'n_sources', 'n_wallet_addresses',
             'max_amount_claimed_usd', 'amounts_disagree', 'investigation_outcome', 'status_note', 'venue',
             'venue_tier', 'conduct_type', 'is_positive_conduct', 'information_type', 'event_type', 'detected_by',
             'detection_method', 'first_trade_utc', 'last_trade_utc', 'news_utc', 'news_utc_source1',
             'news_utc_source2', 'first_flag_utc', 'first_flag_source', 'amount_usd', 'amount_type',
             'outcome_of_case', 'read_level', 'status', 'actor_event_venue_key', 'enforcement_file_id', 'charge_basis',
             'wallet_evidence', 'dedupe', 'v1_case_id', 'priority', 'row_origin']
ACTOR_COLS = ['actor_event_venue_key', 'key_origin', 'n_files', 'case_ids', 'row_origins', 'best_grade', 'grades_present',
              'status', 'venue', 'venue_tier', 'conduct_types', 'is_positive_conduct', 'event_types', 'detected_by',
              'first_trade_utc', 'last_trade_utc', 'news_utc', 'n_claims', 'n_wallet_addresses', 'wallet_evidence',
              'charge_basis', 'actor_dedupe', 'v1_case_ids']
SCREEN_EFF_COLS = ['url', 'first_query_id', 'last_query_id', 'n_rows', 'effective_decision', 'reason_code', 'case_key']
CLAIM_COLS = ['claim_id', 'case_id', 'platform', 'family', 'subject_type', 'subject', 'claim_text', 'evidence_grade',
              'stance', 'verified', 'run_number', 'amount_claimed_usd', 'n_accounts_claimed', 'event_date',
              'claim_date', 'source_class', 'source_name', 'url', 'post_url', 'accessed_date', 'extractor', 'notes',
              'right_of_reply', 'claim_timing', 'claim_day_contains_resolution', 'alleged_side_won', 'duplicate_of',
              'read_level', 'read_via', 'status', 'grade_if_confirmed', 'dedupe', 'v1_claim_id']
WALLET_COLS = ['wallet', 'address_valid_40hex', 'prefix_only', 'handle', 'case_key', 'claim_id', 'source_url',
               'address_read_via', 'market_slug', 'condition_id', 'v1_match', 'notes']
AGG_COLS = ['agg_id', 'venue', 'discloser', 'statement', 'n_stated', 'period', 'claim_date', 'url', 'read_level',
            'read_via', 'status', 'v1_case_id', 'notes']
CONTRA_COLS = ['contradiction_id', 'claim_id', 'case_id', 'field', 'claimed_value', 'observed_value', 'evidence',
               'evidence_file', 'phase', 'found_utc']
KFILE_COLS = ['file_no', 'file_type', 'effective_date_printed', 'posted_utc', 'url', 'rules', 'summary',
              'penalty_usd', 'case_key', 'decision', 'reason_code', 'notes']

problems, warnings = [], []


def load(name):
    p = os.path.join(SRC, name + '.jsonl')
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if os.path.exists(p) else []


def write(name, cols, rows):
    with open(os.path.join(HERE, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, '') for c in cols})
    print(f'{name}: {len(rows)} rows')


def num(x):
    try:
        return float(str(x).replace(',', ''))
    except ValueError:
        return None


def best(grades):
    g = [x for x in grades if x in GRADES]
    return min(g, key=GRADES.index) if g else ''


def main():
    v1_cases = {r['case_id']: r for r in csv.DictReader(open(os.path.join(V1, 'cases.csv'), encoding='utf-8'))}
    v1_wallets = [r['wallet'].lower() for r in csv.DictReader(open(os.path.join(V1, 'wallets.csv'), encoding='utf-8'))]
    v1_claim_ids = {r['claim_id'] for r in csv.DictReader(open(os.path.join(V1, 'claims.csv'), encoding='utf-8'))}

    # ---- cases: merge update rows (later non-empty values override) ----
    merged, order = {}, []
    for r in load('case'):
        cid = r['case_id']
        if cid not in merged:
            merged[cid] = {}
            order.append(cid)
        for k, v in r.items():
            if v != '' or k not in merged[cid]:
                merged[cid][k] = v if v != '' else merged[cid].get(k, '')

    claims = load('claim')
    ids = Counter(c['claim_id'] for c in claims)
    for k, n in ids.items():
        if n > 1:
            problems.append(f'claim id {k} used {n} times')
    by_case = defaultdict(list)
    for c in claims:
        by_case[c['case_id']].append(c)

    # v1 cases that received A claims but have no A case row: synthesize a link row
    for cid in by_case:
        if cid not in merged:
            if cid not in v1_cases:
                problems.append(f'claim case_id {cid} is neither an A case nor a v1 case')
                continue
            v = v1_cases[cid]
            # v1 titles may carry a person's name in parentheses; keep only the event description
            title = re.sub(r'\s*\([^)]*\)', '', v['title']).strip()
            merged[cid] = {'case_id': cid, 'title': title, 'category': v['category'], 'platform': v['platform'],
                           'family': v['family'], 'investigation_outcome': v['investigation_outcome'],
                           'v1_case_id': cid, 'row_origin': 'v1_link'}
            order.append(cid)

    wallets = load('wallet')
    n_wal, wal_kind = Counter(), defaultdict(set)
    for w in wallets:
        full = bool(re.fullmatch(r'0x[0-9a-fA-F]{40}', w['wallet'].strip().split('-')[0]))
        for k in w['case_key'].split(';'):  # a row may name several cases
            n_wal[k.strip()] += 1
            wal_kind[k.strip()].add('full' if full else 'prefix')

    case_rows = []
    for cid in order:
        r = dict(merged[cid])
        r.setdefault('row_origin', 'A')
        cl = by_case.get(cid, [])
        if not cl:
            problems.append(f'case {cid} has no claim')
        read = [c for c in cl if c['status'] in READ_STATUSES]
        r['n_claims'] = len(cl)
        r['n_sources'] = len({urlparse(c['url']).netloc.lower().removeprefix('www.') for c in cl if c['url']})
        r['grades_present'] = ';'.join(sorted({c['evidence_grade'] for c in cl if c['evidence_grade']},
                                              key=lambda g: GRADES.index(g) if g in GRADES else 9))
        r['case_grade'] = best(c['evidence_grade'] for c in read) or ('E6' if cl else '')
        r['grade_if_confirmed'] = best(c['grade_if_confirmed'] for c in cl if c['status'] not in READ_STATUSES)
        dates = sorted(c['claim_date'] for c in cl if c['claim_date'])
        r['first_claim_date'] = dates[0] if dates else ''
        amts = [num(c['amount_claimed_usd']) for c in cl]
        amts = [a for a in amts if a]
        r['max_amount_claimed_usd'] = f'{max(amts):.2f}' if amts else ''
        r['amounts_disagree'] = 'true' if amts and (max(amts) - min(amts)) > 0.1 * max(amts) else ('false' if amts else '')
        r['n_wallet_addresses'] = n_wal.get(cid, 0)
        r['wallet_evidence'] = 'full' if 'full' in wal_kind[cid] else ('prefix' if wal_kind[cid] else 'none')
        r['read_level'] = 'page' if read else ('snippet' if cl else '')
        r['status'] = 'read' if read else ('pending_page_read' if cl else '')
        if r.get('row_origin') == 'v1_link':
            d = {c['dedupe'] for c in cl}
            r['dedupe'] = 'new_claim_existing_case' if d & {'new_claim_existing_case', 'new_case'} else 'duplicate'
        elif not r.get('dedupe'):
            r['dedupe'] = 'new_case' if not r.get('v1_case_id') else (
                'duplicate' if cl and all(c['dedupe'] == 'duplicate' for c in cl) else 'new_claim_existing_case')
        if r.get('row_origin') == 'A':
            if not r.get('information_type'):
                r['information_type'] = 'unknown'
            for f, allowed in VOCAB.items():
                if r.get(f) not in allowed:
                    problems.append(f'case {cid}: {f}={r.get(f)!r} not in vocabulary')
            pos = 'true' if r.get('conduct_type') in POSITIVE else 'false'
            if r.get('is_positive_conduct') != pos:
                problems.append(f'case {cid}: is_positive_conduct={r.get("is_positive_conduct")!r} vs conduct {r.get("conduct_type")}')
        if r.get('charge_basis') and r['case_grade'] not in ('E1', 'E2', 'E3'):  # AM9
            problems.append(f'case {cid}: charge_basis set but no official document read (grade {r["case_grade"]})')
        if r.get('v1_case_id') and r['v1_case_id'] not in v1_cases:
            warnings.append(f'case {cid}: v1_case_id {r["v1_case_id"]} is not a v1 release case id (umbrella label)')
        case_rows.append(r)

    # ---- claims (copied; checks only) ----
    claim_rows = []
    for c in claims:
        o = dict(c)
        o['run_number'] = c.get('run', '')
        claim_rows.append(o)
        if c['read_level'] == 'snippet':
            if c['evidence_grade'] != 'E6' or c['status'] != 'pending_page_read':
                problems.append(f'claim {c["claim_id"]}: snippet row must be E6 and pending_page_read')
        if c['read_via'] not in READ_VIA:
            warnings.append(f'claim {c["claim_id"]}: read_via {c["read_via"]!r} outside the protocol list')
        if c['v1_claim_id'] and c['v1_claim_id'] not in v1_claim_ids:
            problems.append(f'claim {c["claim_id"]}: v1_claim_id {c["v1_claim_id"]} not in v1')

    # ---- needs_page_read: every snippet claim must have a row ----
    npath = os.path.join(SEARCH, 'needs_page_read.csv')
    nrows = list(csv.DictReader(open(npath, encoding='utf-8')))
    have = {r['claim_id'] for r in nrows if r['claim_id']} | {r['case_key'] for r in nrows if r['case_key']}
    add = [[c['claim_id'], c['case_id'], c['url'], 'read the page; confirm claim text and grade']
           for c in claims if c['status'] == 'pending_page_read' and c['claim_id'] not in have]
    add += [['', a['agg_id'], a['url'], 'read the page; confirm the stated figure, period and discloser']
            for a in load('aggregate') if a['status'] == 'pending_page_read' and a['agg_id'] not in have]
    if add:
        now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        with open(npath, 'a', newline='', encoding='utf-8') as f:
            w = csv.writer(f, lineterminator='\r\n')
            for row in add:
                w.writerow(row + ['snippet only (row added by build)', now, '', ''])
        print(f'needs_page_read.csv: +{len(add)} rows added by build')

    # ---- wallets ----
    wallet_rows = []
    for w in wallets:
        o = dict(w)
        a = w['wallet'].strip()
        full = bool(re.fullmatch(r'0x[0-9a-fA-F]{40}', a.split('-')[0]))
        o['address_valid_40hex'] = 'true' if full else 'false'
        o['prefix_only'] = 'false' if full else 'true'
        o['address_read_via'] = WALLET_READ_VIA.get(w['address_read_via'], w['address_read_via'])
        if w['address_read_via'] == 'curl_raw' and not re.search(r'(\.pdf|/download)$', w['source_url'], re.I):
            o['address_read_via'] = 'curl'  # raw HTML page read with curl, not a PDF
        if o['address_read_via'] not in READ_VIA:  # AM6
            warnings.append(f'wallet {a[:12]}: address_read_via {o["address_read_via"]!r} outside the read_via list')
        if full:
            o['v1_match'] = 'true' if a.split('-')[0].lower() in v1_wallets else 'false'
        else:
            m = re.fullmatch(r'(0x[0-9a-fA-F]+)\**([0-9a-fA-F]*)', a.replace('…', '*').replace('...', '*'))
            if m:
                pre, suf = m.group(1).lower(), m.group(2).lower()
                hits = [x for x in v1_wallets if x.startswith(pre) and x.endswith(suf)]
                o['v1_match'] = f'prefix_match:{len(set(hits))}'
            else:
                o['v1_match'] = 'not_checkable'
        wallet_rows.append(o)

    # ---- kalshi file numbers, with gaps ----
    kfiles = load('kalshi_file')
    seq = defaultdict(set)
    for k in kfiles:
        m = re.fullmatch(r'K[A-Z]*-(\d{4})-(\d{4})', k['file_no'])
        if m:
            seq[m.group(1)].add(int(m.group(2)))
    for year, nums in seq.items():
        for n in range(1, max(nums) + 1):
            if n not in nums:
                kfiles.append({'file_no': f'?-{year}-{n:04d}', 'file_type': 'gap', 'decision': 'possible_unpublished',
                               'notes': 'number missing from the sequence seen in the public bucket'})
    print('kalshi file gaps:', {y: [n for n in range(1, max(s) + 1) if n not in s] for y, s in seq.items()})

    # ---- screen decisions (AM5): effective decision = last row per URL; pending needs a needs_page_read row ----
    screen = list(csv.DictReader(open(os.path.join(SEARCH, 'screen_A.csv'), encoding='utf-8')))
    eff = {}
    for s in screen:
        if s['decision'] not in SCREEN_DECISIONS:
            problems.append(f'screen {s["url"][:60]}: decision {s["decision"]!r}')
        e = eff.setdefault(s['url'], {'url': s['url'], 'first_query_id': s['query_id'], 'n_rows': 0})
        e.update(last_query_id=s['query_id'], effective_decision=s['decision'], reason_code=s['reason_code'],
                 case_key=s['case_key'])
        e['n_rows'] += 1
    need_urls = {r['url'] for r in csv.DictReader(open(npath, encoding='utf-8'))}
    for e in eff.values():
        if e['effective_decision'] == 'pending' and e['url'] not in need_urls:
            problems.append(f'screen pending without needs_page_read row: {e["url"][:80]}')
    print('screen effective decisions:', dict(Counter(e['effective_decision'] for e in eff.values())))
    for r in csv.DictReader(open(os.path.join(SEARCH, 'log_A.csv'), encoding='utf-8')):  # AM10
        if not r.get('phase'):
            problems.append(f'log row {r["query_id"]} has no phase')

    # ---- actor-level table (AM1): one row per actor_event_venue_key ----
    groups = defaultdict(list)
    for r in case_rows:
        key = r.get('actor_event_venue_key') or ''
        groups[key or ('case:' + r['case_id'])].append(r)
    actor_rows = []
    for key, rs in groups.items():
        def uniq(f):
            return ';'.join(sorted({x.get(f, '') for x in rs if x.get(f)}))
        pos = {x.get('is_positive_conduct') for x in rs if x.get('is_positive_conduct')}
        kinds = set().union(*(wal_kind[x['case_id']] for x in rs))
        ded = {x['dedupe'] for x in rs}
        trades_first = sorted(x['first_trade_utc'] for x in rs if x.get('first_trade_utc', '')[:1].isdigit())
        trades_last = sorted(x['last_trade_utc'] for x in rs if x.get('last_trade_utc', '')[:1].isdigit())
        actor_rows.append({
            'actor_event_venue_key': key, 'key_origin': 'case_id' if key.startswith('case:') else 'key',
            'n_files': len(rs), 'case_ids': ';'.join(x['case_id'] for x in rs), 'row_origins': uniq('row_origin'),
            'best_grade': best(x['case_grade'] for x in rs if x['status'] == 'read') or best(x['case_grade'] for x in rs),
            'grades_present': ';'.join(sorted({g for x in rs for g in x['grades_present'].split(';') if g},
                                              key=lambda g: GRADES.index(g) if g in GRADES else 9)),
            'status': 'read' if any(x['status'] == 'read' for x in rs) else 'pending_page_read',
            'venue': uniq('venue'), 'venue_tier': uniq('venue_tier'), 'conduct_types': uniq('conduct_type'),
            'is_positive_conduct': pos.pop() if len(pos) == 1 else ('mixed' if pos else ''),
            'event_types': uniq('event_type'), 'detected_by': uniq('detected_by'),
            'first_trade_utc': trades_first[0] if trades_first else '',
            'last_trade_utc': trades_last[-1] if trades_last else '', 'news_utc': uniq('news_utc'),
            'n_claims': sum(int(x['n_claims']) for x in rs), 'n_wallet_addresses': sum(int(x['n_wallet_addresses']) for x in rs),
            'wallet_evidence': 'full' if 'full' in kinds else ('prefix' if kinds else 'none'),
            'charge_basis': ' || '.join(x['charge_basis'] for x in rs if x.get('charge_basis')),
            'actor_dedupe': 'new_actor' if ded == {'new_case'} else ('duplicate' if ded == {'duplicate'} else 'existing_v1_actor'),
            'v1_case_ids': uniq('v1_case_id')})
        if len(pos) > 1:
            problems.append(f'actor {key}: files disagree on is_positive_conduct')

    # ---- names check (outside URL fields) ----
    tables = {'cases': case_rows, 'claims': claim_rows, 'wallets': wallet_rows, 'aggregates': load('aggregate'),
              'contradictions': load('contradiction'), 'kalshi_files': kfiles}
    for tname, rows in tables.items():
        for r in rows:
            for k, v in r.items():
                if k in URL_FIELDS or not isinstance(v, str):
                    continue
                for n in ACTOR_NAMES:
                    if re.search(r'\b' + re.escape(n) + r'\b', v):
                        problems.append(f'{tname}: name {n!r} in field {k} ({r.get("case_id") or r.get("claim_id") or r.get("agg_id") or r.get("file_no")})')

    write('cases_A.csv', CASE_COLS, case_rows)
    write('claims_A.csv', CLAIM_COLS, claim_rows)
    write('wallets_A.csv', WALLET_COLS, wallet_rows)
    write('aggregate_disclosures_A.csv', AGG_COLS, tables['aggregates'])
    write('contradictions_A.csv', CONTRA_COLS, tables['contradictions'])
    write('kalshi_file_numbers_A.csv', KFILE_COLS, kfiles)
    write('actor_cases_A.csv', ACTOR_COLS, actor_rows)
    write('screen_effective_A.csv', SCREEN_EFF_COLS, list(eff.values()))
    for w_ in warnings:
        print('WARN', w_)
    for p in problems:
        print('PROBLEM', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
