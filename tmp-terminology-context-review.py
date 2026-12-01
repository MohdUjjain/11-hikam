#!/usr/bin/env python3
"""Second-pass context audit: remove broad matches and competing equivalents."""
from pathlib import Path
from collections import Counter, defaultdict
import re, json
# Reuse the exact parser and anchoring helpers, without executing the first pass.
exec(Path('tmp-terminology-pass.py').read_text().split("manifest=json.loads(MAN.read_text(encoding='utf8'))")[0])
manifest=json.loads(MAN.read_text(encoding='utf8'))
items=defaultdict(list)
for it in manifest['companions']:items[it['chapter']].append(it)
baseline='c41afc43a8485f282f7148b24c9dc2bfe7bb3304'
import subprocess
# Canonicalize the equivalents, not the author's source phrasing.
canon={
 'التصور الكوني':'الرؤية الكونية','الرؤية للعالم':'الرؤية الكونية',
 'الإلحادِ':'الإلحاد','الانتقاء الطبيعي':'الانتخاب الطبيعي',
 'الأصل المشترك':'الانحدار من أصل مشترك',
 'المعلومات الوراثية':'المعلومات الجينية','الانجراف الجيني':'الانحراف الوراثي',
 'necessary being':'necessary existent',
}
# The original contextual review showed these broad matches were not the
# technical noun intended by the register, or interrupted a longer term.
remove={
 'ch3-1-4':{'materialism','causality'},
 'ch3-1-5':{'evolution'},
 'ch3-2-1':{'conception'},
 'ch3-2-2':{'materialism'},
 'ch3-2-5':{'monotheism','materialism','reductionism'},
 'ch3-2-7':{'materialism','coming into existence'},
 'ch3-3-5':{'materialism'},
 'ch3-4-3':{'physicalism','Darwinism'},
 'ch3-4-4':{'التطور'},
 'ch3-4-7':{'تخثر الدم'},
 'ch3-4-9':{'الناسخ الذاتي','الصدفة'},
 'ch3-6-2':{'messengership'},
 'ch3-6-5':{'messengership'},
 'ch3-7-1':{'materialism','determinism'},
 'ch3-7-2':{'materialism'},
 'ch3-7-3':{'materialism','physicalism'},
 'ch3-8-2':{'materialism'},
 'ch3-8-3':{'worldview'},
}
specific={
 'ch3-2-2':{'objectivity':'moral objectivity','subjectivity':'moral subjectivity'},
 'ch3-7-3':{'mass transmission':'conclusive mass transmission'},
}
# Target only actual phrases in the inspected main prose and definition blocks.
# For phrases with a definite article/prefix, keep the source expression intact.
add={
 'ch3-1-1':[('atheism','الإلحاد')],
 'ch3-1-2':[('necessary independence','الاستقلال الضروري'),('necessarily exists independently','وجود مستقل بالضرورة')],
 'ch3-1-3':[('ontological and causal proofs','البراهين الأنطولوجية والسببية')],
 'ch3-2-1':[('النزوع الديني','religious disposition'),('«الإحساس الإلهي»','sense of divinity')],
 'ch3-2-2':[('العدمية','moral nihilism'),('الإلزام الأخلاقي','moral obligation'),('الإلزام','moral obligation'),('المادية','materialism','لوازم المادية'),('إطلاق حكمها','absoluteness of the judgment')],
 'ch3-2-3':[('الثوابت','physical constants','الثوابت هي المقادير'),('الحالة الأولى','initial state'),('الضرورة','necessity')],
 'ch3-2-4':[('الكوني أو الكوزمولوجي','cosmological argument'),('المحرّك الأول','first mover'),('دليلا الحدوث والإمكان','arguments from origination and contingency')],
 'ch3-2-5':[('المادية الاختزالية','reductive materialism')],
 'ch3-3-3':[('الحلول','indwelling'),('التنزيه','divine transcendence')],
 'ch3-4-4':[('Mere evolution','مجرد التطور'),('blood clotting','تخثر الدم')],
 'ch3-4-5':[('evolution','التطور','test of evolution')],
 'ch3-4-7':[('blood clotting','تخثر الدم')],
 'ch3-4-9':[('replicator-first','الناسخ الذاتي أولًا'),('chance','الصدفة','chance and necessity')],
 'ch3-5-1':[('مشكلة الخير','problem of good')],
 'ch3-5-3':[('الشرور الأخلاقية','moral evils')],
 'ch3-5-4':[('النظام الأحسن','optimal order')],
 'ch3-6-2':[('الاصطفاء','divine election','الاصطفاء: اختيار الله')],
 'ch3-6-3':[('التكافل','social solidarity'),('الواجبات','duties')],
 'ch3-6-4':[('خوارق العادة','extraordinary events')],
 'ch3-6-5':[('التواتر','mass transmission')],
 'ch3-6-6':[('ختم النبوة','finality of prophethood')],
 'ch3-7-1':[('الجبر','determinism')],
}
# Small, source-context-normalized synonyms. These are authored prose only.
more_repl={
 'ch3-3-4':[('الدليل الكوسمولوجي','الدليل الكوني'),('الدليل الكوزمولوجي','الدليل الكوني')],
 'ch3-4-2':[('المعلومات الوراثية','المعلومات الجينية'),('السجل الحفري','السجل الأحفوري')],
 'ch3-4-3':[('الاصطفاء الطبيعي','الانتخاب الطبيعي')],
 'ch3-5-4':[('الشر الطبيعي والخلقي','الشر الطبيعي والأخلاقي')],
}
audit=[];new_local=[]
def update_cues(old,new,ch):
    oldp=p_records(old);newp=p_records(new)
    assert len(oldp)==len(newp),ch
    changed=0
    for it in items[ch]:
        idxs=[i for i,p in enumerate(oldp) if norm(it['passage']) in p[3] and one_node(p,it['text'])]
        assert len(idxs)==1,(ch,it['id'],len(idxs))
        idx=idxs[0];p=newp[idx];prior=dict(it)
        if not one_node(p,it['text']):
            txt=it['text']
            for a,b in more_repl.get(ch,[]):txt=txt.replace(a,b)
            assert one_node(p,txt),it['id']
            it['text']=txt
        if norm(it['passage']) not in p[3]:it['passage']=p[3]
        assert sum(norm(it['passage']) in pp[3] and one_node(pp,it['text']) for pp in newp)==1,it['id']
        changed+=prior!=it
    return changed

def insert(ch,ident,ar,phrase,eq,context=None):
    existing=equivalents(ch,ar)
    if eq.casefold() in existing:return ch,False
    ps=p_records(ch);inds=anchor_indices(ch,items[ident]);choices=[]
    for offset,data,st in TextParser(ch).nodes:
        cs=classes(st);ts=tags(st)
        if protected(st) or 'bdi' in ts or 'details' in ts or 'table' in ts:continue
        if 'chapter-body' not in cs or 'end-block' in cs:continue
        if 'p' not in ts:continue
        for a,b in span_matches(data,phrase,ar):
            if context and strip_marks(context).casefold() not in strip_marks(data).casefold():continue
            if overlaps(a,b,protected_ranges(data)) and not (phrase.startswith('«') and phrase.endswith('»')):continue
            pos=offset+b
            if re.match(r'(?:</(?:strong|b|span)>)*(?:\s|&nbsp;)*(?:<bdi\b|\([\w\u0600-\u06ff])',ch[pos:pos+110]):continue
            pi=p_index_at(ps,pos-1)
            if pi is None:continue
            p=ps[pi];patched=p[2][:pos-p[0]]+bdi(eq,ar)+p[2][pos-p[0]:]
            newp=p_records(patched)[0]
            anchor=[it for it in items[ident] if inds[it['id']]==pi]
            if any(not one_node(newp,it['text']) for it in anchor):continue
            choices.append((0 if 'box' not in cs else 1, sum(norm(it['passage']) not in newp[3] for it in anchor),pos))
    if not choices:return ch,False
    pos=min(choices)[2]
    new=ch[:pos]+bdi(eq,ar)+ch[pos:]
    update_cues(ch,new,ident)
    return new,True

for file in sorted((SRC/'chapters').glob('subtopic-3-*.html')):
    source=file.read_text(encoding='utf8');starts=list(START.finditer(source));out=[source[:starts[0].start()]]
    base=subprocess.check_output(['git','show',baseline+':'+str(file.relative_to(ROOT))],text=True)
    bst=list(START.finditer(base));base_counts={}
    for i,m in enumerate(bst):
        base_counts[m.group(1)]=len(ANN.findall(base[m.start():bst[i+1].start() if i+1<len(bst) else len(base)]))
    for i,m in enumerate(starts):
        ident=m.group(1);old=source[m.start():starts[i+1].start() if i+1<len(starts) else len(source)]
        ar='rtl' in m.group(0) or 'lang="ar"' in m.group(0)
        seen=set();dropped=[];standardized=[];extra=[];normalizations=0
        def fix(match):
            s=match.group();v=norm(re.search(r'>\(([^<]+)\)</bdi>',s).group(1))
            if v in remove.get(ident,set()):
                dropped.append(v);return ''
            target=specific.get(ident,{}).get(v,canon.get(v,v))
            if target.casefold() in seen:
                dropped.append(v+' (duplicate)');return ''
            seen.add(target.casefold())
            if target!=v:
                standardized.append(v+' → '+target);return bdi(target,ar)
            return s
        ch=ANN.sub(fix,old)
        ps=[]
        for offset,data,st in TextParser(ch).nodes:
            if protected(st) or 'bdi' in tags(st):continue
            if not ('chapter-body' in classes(st) or 'end-block' in classes(st) or 'chapter-frontmatter' in classes(st)):continue
            new=data
            for a,b in more_repl.get(ident,[]):
                for mm in reversed(list(re.finditer(re.escape(a),new))):
                    if not overlaps(mm.start(),mm.end(),protected_ranges(new)):
                        new=new[:mm.start()]+b+new[mm.end():];normalizations+=1
            if new!=data:ps.append((offset,offset+len(data),new))
        ch=apply_patches(ch,ps)
        changed=update_cues(old,ch,ident)
        for term,eq,*ctx in add.get(ident,[]):
            ch,ok=insert(ch,ident,ar,term,eq,ctx[0] if ctx else None)
            if ok:
                extra.append(term+' → '+eq)
                new_local.append((ident,term,eq))
        assert re.findall(r'<(?:section|h[1-6]|table|tr|td|th|details|summary|p|div|ol|ul|li)\b[^>]*>',old)==re.findall(r'<(?:section|h[1-6]|table|tr|td|th|details|summary|p|div|ol|ul|li)\b[^>]*>',ch),ident
        final=len(ANN.findall(ch));assert final>0,ident
        audit.append({'id':ident,'prior':base_counts[ident],'final':final,'removed':dropped,'canonicalized':standardized,'additional':extra,'additional_normalizations':normalizations,'reanchored':changed})
        out.append(ch)
    file.write_text(''.join(out),encoding='utf8')
MAN.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
# Update the single register rather than creating a parallel vocabulary list.
reg=REG.read_text(encoding='utf8').replace('Version 0.3','Version 0.4',1)
reg+='\n\n### Context-review refinements\n\nOpposite-language aliases were reconciled to the preferred entries rather than presenting competing translations. In particular: worldview = الرؤية الكونية; natural selection = الانتخاب الطبيعي; common descent = الانحدار من أصل مشترك; genetic information = المعلومات الجينية; necessary existent = واجب الوجود. Adjectival material/physical expressions are not annotated as philosophical materialism/physicalism; الرسالة is not glossed as messengership when it denotes the message itself. Longer technical expressions are kept whole. The following additional local contextual equivalents are used in the final review.\n\n| Dossier | Source expression | Inline equivalent |\n|---|---|---|\n'
for ident,term,eq in new_local:reg+='| '+ident[2:].replace('-','.')+' | '+term+' | '+eq+' |\n'
REG.write_text(reg,encoding='utf8')
report=REPORT.read_text(encoding='utf8').split('## Targeted release checks')[0].rstrip()
report+='\n\n## Second-pass contextual review and final counts\n\nThe earlier inventory records the first run, not the final release. The second review removes ambiguous or redundant annotations, reconciles the preferred equivalents, and supplies additional core expressions only at verified matching passages. Source text changes remain limited to same-sense authored terms; exact quotations and bibliographic titles remain protected.\n\n| Dossier | Prior | Final | Net added |\n|---|---:|---:|---:|\n'
for x in audit:report+='| '+x['id'][2:].replace('-','.')+' | '+str(x['prior'])+' | '+str(x['final'])+' | '+str(x['final']-x['prior'])+' |\n'
report+='\n'
report+='Final total: '+str(sum(x['final'] for x in audit))+' directional inline spans in '+str(len(audit))+' dossiers; net '+str(sum(x['final']-x['prior'] for x in audit))+' added to the baseline. Second review removed '+str(sum(len(x['removed']) for x in audit))+' incorrect or redundant spans, reconciled '+str(sum(len(x['canonicalized']) for x in audit))+' aliases, added '+str(sum(len(x['additional']) for x in audit))+' contextual equivalents, and made '+str(sum(x['additional_normalizations'] for x in audit))+' additional authored same-sense normalizations.\n\n'
for x in audit:
    if x['removed'] or x['canonicalized'] or x['additional'] or x['additional_normalizations']:
        report+='### '+x['id'][2:].replace('-','.')+'\n\n'
        for key,label in [('removed','Removed'),('canonicalized','Standardized'),('additional','Added')]:
            if x[key]:report+='- '+label+': '+'; '.join(x[key])+'.\n'
        if x['additional_normalizations']:report+='- Additional authored normalizations: '+str(x['additional_normalizations'])+'.\n'
        report+='\n'
REPORT.write_text(report,encoding='utf8')
print(json.dumps({'final':sum(x['final'] for x in audit),'added':sum(x['final']-x['prior'] for x in audit),'removed':sum(len(x['removed']) for x in audit),'canonicalized':sum(len(x['canonicalized']) for x in audit),'extra':sum(len(x['additional']) for x in audit),'normalizations':sum(x['additional_normalizations'] for x in audit),'details':audit},ensure_ascii=False))
