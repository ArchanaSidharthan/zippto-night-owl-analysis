#!/usr/bin/env python3
"""Reproducible Zippto Night Owl analysis. Uses only Python's standard library."""
import csv, json, math, os
from collections import Counter, defaultdict
from datetime import datetime, timedelta, date

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(ROOT, 'outputs')
os.makedirs(OUT, exist_ok=True)
LAUNCH = datetime(2026, 9, 28)
CITY_MAP = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
            'mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram',
            'hyderabad':'Hyderabad','hyd':'Hyderabad'}

def read_csv(name):
    with open(os.path.join(DATA, name), encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def parse_ist(raw):
    s = raw.strip()
    if s.endswith('Z'):
        dt = datetime.fromisoformat(s[:-1]) + timedelta(hours=5, minutes=30)
        return dt, True
    return datetime.fromisoformat(s), False

def fnum(x): return float(x) if x not in ('', None) else 0.0
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def sd(xs):
    m=mean(xs)
    return math.sqrt(sum((x-m)**2 for x in xs)/(len(xs)-1)) if len(xs)>1 else 0.0
def ci_diff(a,b):
    d=mean(a)-mean(b); se=math.sqrt(sd(a)**2/len(a)+sd(b)**2/len(b)) if a and b else 0
    return {'difference':d,'ci95_low':d-1.96*se,'ci95_high':d+1.96*se,'se':se}
def proportion_ci(k,n):
    p=k/n if n else 0; se=math.sqrt(p*(1-p)/n) if n else 0
    return (p, max(0,p-1.96*se), min(1,p+1.96*se))
def pct(x): return 100*x

raw=read_csv('orders.csv')
raw_n=len(raw)
parsed=[]; utc_count=0
for r in raw:
    dt,isutc=parse_ist(r['created_at']); utc_count+=isutc
    rr=dict(r); rr['_dt']=dt; rr['_city']=CITY_MAP[r['city'].strip().lower()]
    parsed.append(rr)

# Normalize timestamps before identifying duplicate identity/status rows.
seen=set(); dedup=[]; duplicate_rows=0
for r in parsed:
    key=(r['order_id'],r['status'])
    if key in seen:
        duplicate_rows+=1
        continue
    seen.add(key); dedup.append(r)
test_n=sum(r['is_test'].strip().lower()=='true' for r in dedup)
delivered=[r for r in dedup if r['status']=='DELIVERED' and r['is_test'].strip().lower()!='true']
refunds=defaultdict(float)
for r in dedup:
    if r['status']=='REFUNDED' and r['is_test'].strip().lower()!='true':
        # Refund records carry the original order id with a '-R' suffix.
        refunds[r['order_id'][:-2] if r['order_id'].endswith('-R') else r['order_id']]+=abs(fnum(r['gmv']))

stores=read_csv('stores.csv'); night_stores={r['store_id']:r['_city'] if '_city' in r else CITY_MAP[r['city'].strip().lower()] for r in stores if r['night_enabled'].lower()=='true'}
cost=json.load(open(os.path.join(DATA,'cost_sheet.json'),encoding='utf-8'))
rider={int(r['hour']):float(r['rider_cost_per_order']) for r in read_csv('cost_rider_by_hour.csv')}
assign=read_csv('experiment_assignment.csv')
group={r['customer_id']:r['experiment_group'] for r in assign}

for r in delivered:
    dt=r['_dt']; r['_night']=dt.hour<4; r['_since']=dt>=LAUNCH
    r['_gmv']=fnum(r['gmv']); r['_discount']=fnum(r['discount']); r['_fee']=fnum(r['delivery_fee'])
    r['_refund']=refunds.get(r['order_id'],0.0)
    r['_netrev']=.22*(r['_gmv']-r['_discount'])+r['_fee']
    r['_rider']=rider[dt.hour]; r['_pack']=cost['packaging_cost_per_order']
    r['_ontime']=fnum(r['delivered_minutes'])<=fnum(r['promised_minutes'])
    r['_margin_pre_fixed']=r['_netrev']-r['_rider']-r['_pack']

since=[r for r in delivered if r['_since']]
night=[r for r in since if r['_night']]; day=[r for r in since if not r['_night']]

# Assign every launch-to-last-observed calendar night cost to the night P&L,
# including enabled stores with zero orders on a given night.
last=max(r['_dt'].date() for r in since)
days=(last-date(2026,9,28)).days+1
fixed_total=len(night_stores)*days*cost['night_store_cost_per_store_per_night_inr']
occupied=Counter((r['store_id'],r['_dt'].date()) for r in night)
occupied_enabled=Counter((r['store_id'],r['_dt'].date()) for r in night if r['store_id'] in night_stores)
fixed_by_city=defaultdict(float)
for sid,city in night_stores.items(): fixed_by_city[city]+=days*cost['night_store_cost_per_store_per_night_inr']
night_margin=sum(r['_margin_pre_fixed'] for r in night)-fixed_total
day_margin=sum(r['_margin_pre_fixed'] for r in day)

def sumv(rows,k): return sum(r[k] for r in rows)
city_gmv=defaultdict(float); city_ref=defaultdict(float)
for r in since: city_gmv[r['_city']]+=r['_gmv']; city_ref[r['_city']]+=r['_refund']
city_rows=sorted([(c,city_gmv[c]-city_ref[c],city_gmv[c],city_ref[c]) for c in city_gmv],key=lambda x:-x[1])
city_night=defaultdict(list)
for r in night: city_night[r['_city']].append(r)
city_margin_rows=[]
for c,rows in city_night.items():
    cm=sumv(rows,'_margin_pre_fixed')-fixed_by_city[c]
    city_margin_rows.append((c,cm/len(rows),len(rows),cm))
city_margin_rows.sort(key=lambda x:x[1])

night_customers=defaultdict(int)
for r in night: night_customers[r['customer_id']]+=1
repeat=sum(n>=2 for n in night_customers.values())/len(night_customers) if night_customers else 0

refund_rate_n=sumv(night,'_refund')/sumv(night,'_gmv') if night else 0
refund_rate_d=sumv(day,'_refund')/sumv(day,'_gmv') if day else 0

# User-level randomized experiment. Denominator is every assigned customer;
# outcomes are measured from launch onward. Zero-order users remain zeros.
users={r['customer_id']:{'group':r['experiment_group'],'orders':0,'night':0,'gmv':0.0,'discount':0.0,'margin':0.0,'converted':0} for r in assign}
for r in since:
    u=users.get(r['customer_id'])
    if u is None: continue
    u['orders']+=1; u['gmv']+=r['_gmv']; u['discount']+=r['_discount']
    u['converted']=1
    if r['_night']:
        u['night']+=1
        u['margin']+=r['_margin_pre_fixed']-(cost['night_store_cost_per_store_per_night_inr']/occupied_enabled[(r['store_id'],r['_dt'].date())] if r['store_id'] in night_stores and occupied_enabled[(r['store_id'],r['_dt'].date())] else 0)
groups={g:[u for u in users.values() if u['group']==g] for g in ('free_delivery','control')}
exp={}
for g,us in groups.items():
    night_users=[u for u in us if u['night']]
    norders=sum(u['night'] for u in us)
    ngmv=sum(r['_gmv'] for r in night if group.get(r['customer_id'])==g)
    exp[g]={'assigned_users':len(us),'night_converted_users':sum(u['night']>0 for u in us),
            'night_conversion':sum(u['night']>0 for u in us)/len(us),'night_orders':sum(u['night'] for u in us),
            'night_orders_per_assigned_user':norders/len(us),
            'orders_per_assigned_user':sum(u['orders'] for u in us)/len(us),
            'night_aov':ngmv/max(1,norders),
            'margin_per_assigned_user':sum(u['margin'] for u in us)/len(us),
            'night_users':len(night_users)}
for metric in ('night','orders','margin'):
    a=[u[metric] for u in groups['free_delivery']]; b=[u[metric] for u in groups['control']]
    exp.setdefault('effects',{})[metric+'_user_level']=ci_diff(a,b)
exp['effects']['night_order_lift_pct']=(exp['free_delivery']['night_orders_per_assigned_user']/exp['control']['night_orders_per_assigned_user']-1)*100 if exp['control']['night_orders_per_assigned_user'] else 0
exp['effects']['night_conversion_difference_pp']=(exp['free_delivery']['night_conversion']-exp['control']['night_conversion'])*100
exp['effects']['margin_difference_inr_per_assigned_user']=exp['free_delivery']['margin_per_assigned_user']-exp['control']['margin_per_assigned_user']
exp['effects']['night_conversion_user_level']=ci_diff([int(u['night']>0) for u in groups['free_delivery']],[int(u['night']>0) for u in groups['control']])
buyer_gmv=defaultdict(float)
for r in night: buyer_gmv[r['customer_id']]+=r['_gmv']
exp['effects']['night_aov_buyer_level']=ci_diff([buyer_gmv[u_id]/u['night'] for u_id,u in users.items() if u['group']=='free_delivery' and u['night']],
                                                  [buyer_gmv[u_id]/u['night'] for u_id,u in users.items() if u['group']=='control' and u['night']])

# Pre-launch balance audit on assigned users and launch-period mix.
pre_by_user=defaultdict(lambda:{'orders':0,'gmv':0.0})
city_by_user=defaultdict(Counter)
for r in delivered:
    if r['_dt']<LAUNCH and r['customer_id'] in users:
        pre_by_user[r['customer_id']]['orders']+=1; pre_by_user[r['customer_id']]['gmv']+=r['_gmv']
        city_by_user[r['customer_id']][r['_city']]+=1
balance={}
for g in ('free_delivery','control'):
    us=groups[g]
    balance[g]={'assigned_users':len(us),'prelaunch_order_rate':sum(pre_by_user[u]['orders']>0 for u in [x['customer_id'] for x in assign if x['experiment_group']==g])/len(us),
                'prelaunch_orders_per_assigned_user':mean([pre_by_user[u]['orders'] for u in [x['customer_id'] for x in assign if x['experiment_group']==g]]),
                'prelaunch_gmv_per_assigned_user':mean([pre_by_user[u]['gmv'] for u in [x['customer_id'] for x in assign if x['experiment_group']==g]])}
balance['prelaunch_order_count_difference_ci95']=ci_diff([pre_by_user[u]['orders'] for u in [x['customer_id'] for x in assign if x['experiment_group']=='free_delivery']],
                                                           [pre_by_user[u]['orders'] for u in [x['customer_id'] for x in assign if x['experiment_group']=='control']])

# Weekly treatment effects to reveal novelty/decay (user-level per assigned users).
weekly=[]
for i in range(8):
    start=LAUNCH+timedelta(days=7*i); end=start+timedelta(days=7)
    win=[r for r in since if start<=r['_dt']<end and r['_night']]
    a=sum(1 for r in win if group.get(r['customer_id'])=='free_delivery')/len(groups['free_delivery'])
    b=sum(1 for r in win if group.get(r['customer_id'])=='control')/len(groups['control'])
    weekly.append({'week':i+1,'start_ist':start.date().isoformat(),'free_night_orders_per_assigned':a,'control_night_orders_per_assigned':b,'lift_pct':(a/b-1)*100 if b else None})

quality={'raw_rows':raw_n,'utc_timestamp_rows':utc_count,'ist_timestamp_rows':raw_n-utc_count,
         'duplicate_rows_removed':duplicate_rows,'rows_after_dedup':len(dedup),'test_rows_removed_after_dedup':test_n,
         'delivered_clean_orders':len(delivered),'refund_rows_retained':sum(r['status']=='REFUNDED' for r in dedup),
         'cancelled_rows_excluded':sum(r['status']=='CANCELLED' for r in dedup),
         'city_spellings_normalized':dict(Counter(r['city'] for r in raw)),
         'date_last_observed_ist':last.isoformat(),'launch_nights_in_cost_window':days,
         'night_enabled_stores':len(night_stores),'store_nights_costed':len(night_stores)*days,
         'empty_store_nights':len(night_stores)*days-len(occupied_enabled)}
answers={
 'q1_delivered_clean_all_weeks':len(delivered),
 'q2_net_gmv_by_city_since_launch':[{'rank':i+1,'city':c,'net_gmv_inr':v,'gmv_inr':g,'refunds_inr':rf} for i,(c,v,g,rf) in enumerate(city_rows)],
 'q3_night_share_pct':100*len(night)/len(since),
 'q4_aov_gmv_inr':{'night':sumv(night,'_gmv')/len(night),'day':sumv(day,'_gmv')/len(day)},
 'q5_on_time_pct':{'night':100*mean([int(r['_ontime']) for r in night]),'day':100*mean([int(r['_ontime']) for r in day])},
 'q6_margin_per_order_inr':{'night':night_margin/len(night),'day':day_margin/len(day),'night_total_after_fixed':night_margin,'night_variable_margin_total':sumv(night,'_margin_pre_fixed'),'night_fixed_cost_total':fixed_total},
 'q7_worst_city_night_margin_per_order':{'city':city_margin_rows[0][0],'inr_per_order':city_margin_rows[0][1]},
 'q8_night_repeat_rate_pct':100*repeat,
 'q9_refund_rate_pct':{'night':100*refund_rate_n,'day':100*refund_rate_d},
 'q10_duplicate_rows_removed':duplicate_rows,
 'q11_raw_utc_timestamp_rows':utc_count,
 'q12_experiment':exp,
 'city_night_margin': [{'city':c,'margin_per_night_order_inr':m,'night_orders':n,'total_margin_after_fixed':t} for c,m,n,t in city_margin_rows],
 'weekly_experiment':weekly,
 'randomization_balance':balance,
 'unit_economics_hourly':[],'quality':quality}
for h in range(24):
    rows=[r for r in delivered if r['_since'] and r['_dt'].hour==h]
    if rows:
        night_h=h<4
        fixed=(fixed_total if night_h else 0)
        # Hour-band contribution total distributes fixed cost over all night orders.
        fixed_alloc=(fixed_total/len(night) if night_h and night else 0)
        answers['unit_economics_hourly'].append({'hour':h,'band':'night' if night_h else ('day' if h<22 else 'late_evening'),'orders':len(rows),
           'avg_gmv_inr':mean([r['_gmv'] for r in rows]),'avg_net_revenue_inr':mean([r['_netrev'] for r in rows]),
           'avg_rider_inr':mean([r['_rider'] for r in rows]),'packaging_inr':7.0,
           'fixed_store_allocation_inr_per_order':fixed_alloc if night_h else 0,
           'margin_per_order_inr':mean([r['_margin_pre_fixed'] for r in rows])-(fixed_alloc if night_h else 0)})

# Small, privacy-safe bucket table powers the standalone filterable dashboard.
dashboard=[]
for r in since:
    r['_week']=min(8,(r['_dt']-LAUNCH).days//7+1)
    r['_group']=group.get(r['customer_id'],'Not assigned')
    r['_band']='Night' if r['_night'] else 'Day'
    fixed_alloc=(cost['night_store_cost_per_store_per_night_inr']/occupied_enabled[(r['store_id'],r['_dt'].date())]
                 if r['_night'] and r['store_id'] in night_stores and occupied_enabled[(r['store_id'],r['_dt'].date())] else 0.0)
    r['_margin']=r['_margin_pre_fixed']-fixed_alloc
dimensions=[('city',['All']+sorted({r['_city'] for r in since})),('band',['All','Night','Day']),('week',['All']+list(range(1,9))),('group',['All','free_delivery','control','Not assigned'])]
for city in dimensions[0][1]:
  for band in dimensions[1][1]:
   for week in dimensions[2][1]:
    for grp in dimensions[3][1]:
     rows=[r for r in since if (city=='All' or r['_city']==city) and (band=='All' or r['_band']==band) and (week=='All' or r['_week']==week) and (grp=='All' or r['_group']==grp)]
     cust=Counter(r['customer_id'] for r in rows)
     gmv=sum(r['_gmv'] for r in rows); refunds=sum(r['_refund'] for r in rows)
     dashboard.append({'city':city,'band':band,'week':week,'group':grp,'orders':len(rows),'gmv':gmv,'refunds':refunds,
       'net_gmv':gmv-refunds,'aov':gmv/len(rows) if rows else 0,'margin':sum(r['_margin'] for r in rows),
       'margin_per_order':mean([r['_margin'] for r in rows]),'on_time_pct':100*mean([int(r['_ontime']) for r in rows]),
       'customers':len(cust),'repeat_rate_pct':100*sum(n>=2 for n in cust.values())/len(cust) if cust else 0})
answers['dashboard_buckets']=dashboard

with open(os.path.join(OUT,'answers.json'),'w',encoding='utf-8') as f: json.dump(answers,f,indent=2)
with open(os.path.join(OUT,'answers.csv'),'w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['question','answer','query_or_method'])
    methods=[
      'COUNT(*) from cleaned, non-test DELIVERED after one row per (order_id,status).',
      'SUM(delivered GMV) - linked REFUNDED GMV by canonical city since launch; descending.',
      'COUNT(night delivered since launch) / COUNT(all delivered since launch).',
      'AVG(GMV) by IST hour band since launch.',
      'AVG(delivered_minutes <= promised_minutes) by IST hour band.',
      'SUM(0.22*(GMV-discount)+delivery_fee-rider-packaging-fixed store cost) / orders; fixed cost includes all enabled store-nights.',
      'City night variable margin minus city night-enabled store costs, divided by night orders; ascending.',
      'Customers with 2+ cleaned night orders / customers with 1+ night orders.',
      'Linked refunded GMV / delivered GMV by IST hour band.',
      'Rows dropped after normalized (order_id,status) uniqueness check.',
      'COUNT(created_at ending Z) in raw input; those timestamps shifted +05:30.',
      'Night order count / all assigned users, ITT; lift=(treatment/control)-1.' ]
    vals=[str(answers['q1_delivered_clean_all_weeks']),json.dumps(answers['q2_net_gmv_by_city_since_launch']),f"{answers['q3_night_share_pct']:.4f}%",json.dumps(answers['q4_aov_gmv_inr']),json.dumps(answers['q5_on_time_pct']),json.dumps(answers['q6_margin_per_order_inr']),json.dumps(answers['q7_worst_city_night_margin_per_order']),f"{answers['q8_night_repeat_rate_pct']:.4f}%",json.dumps(answers['q9_refund_rate_pct']),str(duplicate_rows),str(utc_count),json.dumps(exp)]
    for i,(v,m) in enumerate(zip(vals,methods),1): w.writerow([i,v,m])
print(json.dumps({'quality':quality,'answers':{k:v for k,v in answers.items() if k.startswith('q')},'weekly_experiment':weekly},indent=2))
