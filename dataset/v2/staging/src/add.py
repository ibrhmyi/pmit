"""Append validated rows to the searcher-A working files.

Usage:  python3 add.py <table>  < rows.json   (one JSON object, or a JSON list)
Tables: case, claim, wallet, aggregate, contradiction, kalshi_file  -> staging/src/<table>.jsonl
        log, screen, needs, intake                                  -> search/*_A.csv / search/*.csv
"""
import csv, json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.dirname(os.path.dirname(HERE))
SEARCH = os.path.join(V2, 'search')

SCHEMA = {
    'case': ['case_id', 'title', 'category', 'platform', 'family', 'event_date', 'event_date_precision',
             'investigation_outcome', 'status_note', 'venue', 'venue_tier', 'conduct_type', 'is_positive_conduct',
             'information_type', 'event_type', 'detected_by', 'detection_method', 'first_trade_utc', 'last_trade_utc',
             'news_utc', 'news_utc_source1', 'news_utc_source2', 'first_flag_utc', 'first_flag_source', 'amount_usd',
             'amount_type', 'outcome_of_case', 'actor_event_venue_key', 'enforcement_file_id', 'dedupe', 'v1_case_id',
             'priority', 'charge_basis'],
    'claim': ['claim_id', 'case_id', 'platform', 'family', 'subject_type', 'subject', 'claim_text', 'evidence_grade',
              'stance', 'amount_claimed_usd', 'n_accounts_claimed', 'event_date', 'claim_date', 'source_class',
              'source_name', 'url', 'post_url', 'accessed_date', 'extractor', 'notes', 'run', 'verified', 'read_level',
              'read_via', 'status', 'grade_if_confirmed', 'dedupe', 'v1_claim_id', 'duplicate_of'],
    'wallet': ['wallet', 'handle', 'case_key', 'claim_id', 'source_url', 'address_read_via', 'market_slug',
               'condition_id', 'notes'],
    'aggregate': ['agg_id', 'venue', 'discloser', 'statement', 'n_stated', 'period', 'claim_date', 'url', 'read_level',
                  'read_via', 'status', 'v1_case_id', 'notes'],
    'contradiction': ['contradiction_id', 'claim_id', 'case_id', 'field', 'claimed_value', 'observed_value', 'evidence',
                      'evidence_file', 'phase', 'found_utc'],
    'kalshi_file': ['file_no', 'file_type', 'effective_date_printed', 'posted_utc', 'url', 'rules', 'summary',
                    'penalty_usd', 'case_key', 'decision', 'reason_code', 'notes'],
}
CSVS = {
    'log': (os.path.join(SEARCH, 'log_A.csv'),
            ['utc', 'query_id', 'source', 'query', 'n_hits', 'n_screened', 'n_included', 'n_excluded', 'notes', 'phase']),
    'screen': (os.path.join(SEARCH, 'screen_A.csv'), ['url', 'query_id', 'decision', 'reason_code', 'case_key']),
    'needs': (os.path.join(SEARCH, 'needs_page_read.csv'),
              ['claim_id', 'case_key', 'url', 'what_to_check', 'block_reason', 'added_utc',
               'followup1_result', 'followup1_utc']),
    'intake': (os.path.join(SEARCH, 'intake_after_freeze.csv'),
               ['first_seen_utc', 'url', 'claim_date', 'summary', 'query_id']),
}


def main():
    table = sys.argv[1]
    data = json.load(sys.stdin)
    rows = data if isinstance(data, list) else [data]
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    if table in SCHEMA:
        cols = SCHEMA[table]
        path = os.path.join(HERE, table + '.jsonl')
        with open(path, 'a', encoding='utf-8') as f:
            for r in rows:
                bad = set(r) - set(cols)
                if bad:
                    sys.exit(f'unknown keys {bad}')
                f.write(json.dumps({c: r.get(c, '') for c in cols}, ensure_ascii=False) + '\n')
    else:
        path, cols = CSVS[table]
        with open(path, 'a', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=cols)
            for r in rows:
                bad = set(r) - set(cols)
                if bad:
                    sys.exit(f'unknown keys {bad}')
                if table == 'log' and not r.get('utc'):
                    r['utc'] = now
                if table in ('needs',) and not r.get('added_utc'):
                    r['added_utc'] = now
                w.writerow({c: r.get(c, '') for c in cols})
    print(f'{table}: +{len(rows)}')


if __name__ == '__main__':
    main()
