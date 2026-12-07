"""Write the 494-market Study (a) primary sample (paper branch devin/pmit-paper) to study_a_494.csv.

Run from a devin/pmit-paper checkout with release v2.0.0 data in dataset/release/data.
"""
import sys; sys.argv=['x']
sys.path.insert(0,'research/study_a')
import run_study_a as s
cap={}
orig=s.estimate
class Done(Exception): pass
def est(data, field, *a, **k):
    if field=='drift_24h' and 'x' not in cap:
        e=data.dropna(subset=[field]); cap['x']=e; raise Done
    return orig(data, field, *a, **k)
s.estimate=est
markets, links, minutes = s.inputs()
scalar, hourly = s.measurements(minutes)
try: s.select(markets, scalar, hourly, links)
except Done: pass
e=cap['x']; print(len(e), e.condition_id.nunique())
print(e.t_news_precise_precision.value_counts(), e.t_news_market_method.value_counts())
e[['case_id','condition_id','benchmark_group_id','t_news_market_method','t_news_precise_precision']].to_csv('study_a_494.csv',index=False)
