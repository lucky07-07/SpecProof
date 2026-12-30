"""Validation compatibility for the original regression fixtures."""
import re

def validate(body,schemas):
    rows=body.get('rows')
    if not isinstance(rows,list) or not 1<=len(rows)<=25:raise ValueError('Provide 1 to 25 products.')
    seen=set()
    offers=[]
    for r in rows:
        if not isinstance(r,dict):raise ValueError('Invalid product.')
        k=r.get('category')
        if not isinstance(k,str) or k not in schemas:raise ValueError('Select a supported category.')
        rid=r.get('id')
        if not isinstance(rid,str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,60}',rid) or rid in seen:raise ValueError('Supply a unique product ID per row.')
        seen.add(rid)
        title,desc=r.get('input_title'),r.get('input_description','')
        if not isinstance(title,str) or not title.strip() or len(title)>400 or not isinstance(desc,str) or len(desc)>1600:
            raise ValueError('Use a title up to 400 characters and a description up to 1,600.')
        offers.append(dict(id=rid,category=k,input_title=title.strip(),input_description=desc.strip(),fields=schemas[k]))
    return offers
