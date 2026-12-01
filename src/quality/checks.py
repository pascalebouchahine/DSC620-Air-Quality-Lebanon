import pandas as pd

def quarantine(df, rules, source):
    reasons=pd.Series('',index=df.index,dtype='object')
    for name,mask in rules.items():
        reasons.loc[mask.fillna(True)] += name+';'
    bad=df.loc[reasons.ne('')].copy(); bad['reason']=reasons[reasons.ne('')]; bad['source']=source
    return df.loc[reasons.eq('')].copy(),bad
