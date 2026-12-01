#!/usr/bin/env python3
"""One-time scoped Section 3 terminology migration; no HTML reserialization."""
from pathlib import Path
from html import unescape, escape
from html.parser import HTMLParser
from collections import Counter, defaultdict
import json, re

ROOT=Path.cwd()
SRC=ROOT/'src'
REG=SRC/'docs/editorial/BILINGUAL_TERMINOLOGY_MASTER_REGISTER.md'
MAN=SRC/'reading_companions.json'
REPORT=SRC/'docs/editorial/SECTION_3_BILINGUAL_TERMINOLOGY_PASS_2026_12_01.md'
plan={}
for l in (ROOT/'tmp-terminology-plan.txt').read_text().splitlines():
    ch,*ids=l.split()
    plan['ch'+ch.replace('.','-')]=ids
reg=REG.read_text(encoding='utf8')
rows={}
for l in reg.splitlines():
    if re.match(r'^\| (REL|EPI|MET|BIO|EVL|REV|ETH|SCI|GEN)-\d+ \|',l):
        k,en,ar,variants,evidence,status=[x.strip() for x in l.split('|')[1:-1]]
        rows[k]=(en,ar,status)
# These two English equivalents distinguish the Arabic concept from the related
# technical disposition and retain the original Latin name as a register alias.
rows['MET-044']=('innate nature','الفطرة','P')
rows['MET-046']=('sense of divinity','الإحساس الإلهي','S')

# Surface forms are paired, not bare string synonyms. Use only in the explicitly
# selected chapters; plural renderings follow the number of the source form.
aliases={
 'REL-002':[('atheism','الإلحاد'),('atheism','الإلحادِ')],
 'REL-003':[('atheists','الملحدون'),('atheists','الملحدين'),('atheist','ملحد')],
 'REL-005':[('agnostics','اللاأدريون'),('agnostic','لاأدري')],
 'REL-008':[('deists','الربوبيون'),('deists','الربوبيين'),('deist','ربوبي')],
 'REL-010':[('monotheisms','مذاهب التوحيد'),('monotheistic','توحيدي')],
 'REL-021':[('worldviews','الرؤى الكونية'),('worldview','الرؤية للعالم'),('worldview','التصور الكوني')],
 'REL-037':[('mythos','الميثوس')],
 'EPI-005':[('self-evident principles','المبادئ الأولية')],
 'EPI-007':[('epistemic presuppositions','القبليات المعرفية'),('epistemic presuppositions','الافتراضات المسبقة')],
 'EPI-008':[('objectivity','موضوعية')],
 'EPI-021':[('mass transmission','التواتر القطعي')],
 'EPI-033':[('epistemology','الإبستيمولوجيا')],
 'EPI-034':[('empirical evidence','الدليل العلمي التجريبي')],
 'EPI-035':[('rational demonstration','الدليل العقلي البرهاني')],
 'MET-012':[('necessary being','واجب الوجود'),('necessary being','الواجب الوجود'),('necessary existent','الواجب')],
 'MET-013':[('contingent being','ممكن الوجود')],
 'MET-015':[('necessary independence','الاستقلال الضروري')],
 'MET-018':[('contingency','الإمكان الوجودي'),('contingent existence','الوجود الممكن')],
 'MET-020':[('modality','الجهة المنطقية')],
 'MET-022':[('causality','العلية'),('causality','العليّة')],
 'MET-025':[('first cause','السبب الأول')],
 'MET-029':[('eternity of the world','أزلية العالم')],
 'MET-036':[('cosmological argument','الدليل الكوسمولوجي'),('cosmological argument','الدليل الكوزمولوجي'),('cosmological argument','البرهان الكوني')],
 'MET-037':[('argument from temporal origination','برهان الحدوث')],
 'MET-039':[('fine-tuning argument','دليل الضبط الدقيق')],
 'MET-042':[('ontological proof','البرهان الأنطولوجي'),('ontological proofs','البراهين الأنطولوجية')],
 'MET-045':[('innate disposition','النزوع الفطري')],
 'MET-046':[('sense of divinity','الحس الإلهي'),('sensus divinitatis','الإحساس الإلهي')],
 'MET-047':[('divine providence','العناية الإلهية')],
 'BIO-002':[('Darwinian theory','النظرية الداروينية')],
 'BIO-003':[('neo-Darwinian theory','النظرية الداروينية الحديثة')],
 'BIO-004':[('natural selection','الانتخاب الطبيعي'),('natural selection','الانتقاء الطبيعي')],
 'BIO-005':[('random mutations','الطفرات العشوائية')],
 'BIO-006':[('common descent','الانحدار من أصل مشترك'),('common descent','الأصل المشترك')],
 'BIO-007':[('common ancestors','الأسلاف المشتركة')],
 'BIO-009':[('descent with modification','الانحدار مع التغير')],
 'BIO-013':[('fossil record','السجل الحفري')],
 'BIO-014':[('intermediate forms','الأشكال الانتقالية'),('transitional forms','الحلقات الانتقالية')],
 'BIO-017':[('genetic information','المعلومات الوراثية')],
 'BIO-018':[('gene pool','المخزون الجيني')],
 'BIO-019':[('genetic drift','الانجراف الجيني')],
 'BIO-025':[('physical necessity','الضرورة الفيزيائية')],
 'BIO-029':[('molecular machines','الآلات الجزيئية')],
 'BIO-030':[('bacterial flagella','الأسواط البكتيرية'),('flagellum','السوط البكتيري')],
 'BIO-031':[('cilia','الأهداب')],
 'BIO-032':[('clotting','تخثر الدم')],
 'BIO-033':[('pseudogenes','الجينات الكاذبة')],
 'BIO-034':[('vestigial structures','البنى الأثرية')],
 'BIO-036':[('cosmological constants','الثوابت الفيزيائية')],
 'EVL-002':[('moral evil','الشر الأخلاقي'),('moral evils','الشرور الأخلاقية')],
 'EVL-003':[('natural evils','الشرور الطبيعية')],
 'EVL-005':[('theodicy','ثيوديسيا')],
 'EVL-007':[('logical problem of evil','المشكلة المنطقية')],
 'EVL-008':[('evidential problem of evil','المشكلة البرهانية'),('evidential problem of evil','المشكلة الاستدلالية')],
 'EVL-009':[('probabilistic problem of evil','المشكلة الاحتمالية')],
 'EVL-019':[('free will','الإرادة الحرة')],
 'EVL-024':[('divine decree and determination','القضاء والقدر')],
 'REV-002':[('prophethood','النبوة')],
 'REV-004':[('miracles','المعجزات')],
 'REV-006':[('extraordinary events','خوارق العادة'),('extraordinary event','الأمر الخارق للعادة')],
 'REV-007':[('saintly miracles','الكرامات')],
 'REV-013':[('reliability of testimony','وثوق الشهادة')],
 'REV-015':[('causal principle','مبدأ العلية')],
 'ETH-001':[('moral objectivity','موضوعية الأخلاق'),('moral objectivity','موضوعية القيم الأخلاقية')],
 'ETH-002':[('moral subjectivity','ذاتية الأخلاق')],
 'ETH-004':[('moral absolutism','إطلاقية الأخلاق'),('moral absolutism','الإطلاق الأخلاقي')],
 'ETH-005':[('moral nihilism','العدمية الأخلاقية')],
 'ETH-007':[('moral obligation','مبدأ الإلزام الأخلاقي'),('moral obligation','الإلزام الخلقي')],
 'ETH-008':[('moral goodness and badness','الحسن والقبح')],
 'ETH-009':[('moral responsibility','المسؤولية الأخلاقية')],
 'ETH-013':[('utilitarianism','النفعية'),('utilitarianism','المذهب النفعي')],
 'SCI-003':[('conflict between science and religion','تعارض العلم والدين'),('conflict between science and religion','التعارض بين الدين والعلم')],
 'SCI-005':[('mutual support','التعاضد')],
}
# Local technical expressions: source-defined in the assigned chapter, with
# concise direct equivalents. Do not equate neighboring concepts (e.g. logos).
extras={
 'ch3-1-1':[('natural and moral evil','الشر الطبيعي والشر الأخلاقي'),('scientific determinism','الحتمية العلمية')],
 'ch3-1-2':[('categorial systems','الأنظمة المقولية'),('systematic philosophy','الفلسفة النسقية'),('logical possibility','الإمكان المنطقي'),('logical necessity','الضرورة المنطقية'),('contingent proposition','القضية الممكنة'),('probabilistic laws','القوانين الاحتمالية')],
 'ch3-1-3':[('special creation','الخلق الخاص'),('secondary causes','العلل الثانوية'),('Euthyphro dilemma','معضلة أوثيفرون'),('modal reasoning','الاستدلال الموجهي')],
 'ch3-1-4':[('hierarchical causality','العلية الطولية'),('religious instinct','الغريزة الدينية'),('class antagonism','التناقض الطبقي')],
 'ch3-1-5':[('Oedipus complex','عقدة أوديب'),('social determinism','الجبرية الاجتماعية'),('biological evolution','التطور البيولوجي'),('ancestor worship','عبادة الأسلاف')],
 'ch3-2-1':[('argument from innate disposition','برهان النزوع الفطري')],
 'ch3-2-2':[('moral argument','البرهان الأخلاقي'),('moral nihilism','العدمية الأخلاقية'),('epistemology','الإبستيمولوجيا')],
 'ch3-2-4':[('temporal origination','الحدوث الزماني'),('voluntary agent','الفاعل المختار')],
 'ch3-2-7':[('essential origination','الحدوث الذاتي')],
 'ch3-2-8':[('practical reason','العقل العملي')],
 'ch3-3-2':[('argument from design','برهان النظم'),('argument from temporal origination','برهان الحدوث'),('scientific explanation','التفسير العلمي')],
 'ch3-3-4':[('scientism','العلموية'),('God of the gaps','إله الفجوات')],
 'ch3-3-6':[('dogmatic conviction','القناعة الدوغمائية'),('scientific exposition','العرض العلمي')],
 'ch3-3-7':[('transcendentalization','إضفاء الطابع المتعالي'),('binary opposition','التقابل الثنائي')],
 'ch3-3-8':[('cumulative selection','الانتخاب التراكمي'),('stored target','الهدف المخزن')],
 'ch3-4-4':[('black box','الصندوق الأسود'),('phototransduction','التحويل الضوئي'),('biochemical cascade','سلسلة التفاعلات الكيميائية الحيوية'),('sequence comparison','مقارنة التسلسلات')],
 'ch3-4-5':[('biochemistry','الكيمياء الحيوية'),('microevolution','التطور الصغروي'),('macroevolution','التطور الكبروي'),('phototransduction','التحويل الضوئي'),('metabolism','الأيض'),('black box','الصندوق الأسود')],
 'ch3-4-6':[('argument from imperfection','الاستدلال من عدم الكمال'),('inference to the best explanation','الاستدلال إلى أفضل تفسير')],
 'ch3-4-7':[('direct route','المسار المباشر'),('type III secretion system','نظام الإفراز من النوع الثالث'),('positive design argument','الحجة الإيجابية على التصميم')],
 'ch3-4-8':[('microevolution','التطور الصغروي'),('macroevolution','التطور الكبروي'),('stasis','الثبات التطوري')],
 'ch3-4-9':[('chirality','الكيرالية'),('autocatalysis','التحفيز الذاتي'),('protein sequence','تسلسل البروتين'),('metabolism first','الأيض أولًا')],
 'ch3-5-1':[('reification fallacy','مغالطة التشييء')],
 'ch3-5-3':[('moral evils','الشرور الأخلاقية')],
 'ch3-5-4':[('evil in itself','الشر بالذات'),('incidental evil','الشر بالعرض')],
 'ch3-6-2':[('infallibility','العصمة'),('afterlife','المعاد')],
 'ch3-6-3':[('obligatory almsgiving','الزكاة'),('social solidarity','التكافل الاجتماعي'),('economic justice','العدالة الاقتصادية'),('rights and duties','الحقوق والواجبات')],
 'ch3-6-4':[('infallibility','العصمة')],
 'ch3-6-5':[('absolute perfection','الكمال المطلق')],
 'ch3-6-6':[('legislative prophethood','النبوة التشريعية'),('infallibility','العصمة'),('abrogation','النسخ')],
 'ch3-7-1':[('materialistic determinism','الجبرية المادية')],
 'ch3-7-3':[('moral criterion','معيار الحسن والقبح')],
 'ch3-8-2':[('conflict','التعارض'),('independence','التمايز')],
 'ch3-8-3':[('epistemic presuppositions','القبليات المعرفية'),('monotheistic worldview','الرؤية الكونية التوحيدية')],
}
# Exact user-approved same-sense variants; first cause only in the
# reviewed cosmological context. No global replacement of العلية / السببية.
base_replacements=[
 ('الانتقاء الطبيعي','الانتخاب الطبيعي'),
 ('الشر الخلقي','الشر الأخلاقي'),
 ('الشرور الخلقية','الشرور الأخلاقية'),
 ('الإرادة الحرة','حرية الإرادة'),
 ('الإلزام الخلقي','الإلزام الأخلاقي'),
 ('أغلوطة','مغالطة'),('اغلوطة','مغالطة'),
 ('أغلوطت','مغالطت'),('اغلوطت','مغالطت'),
 ('أغاليط','مغالطات'),('اغاليط','مغالطات'),
]
# NBSP + bidi isolation for pre-existing literal foreign parentheses in prose.
existing_pairs={'Sadism','Pantheism','Lemurs','G.K. Chesterton','WHO','homeless','Maintenance program','Evolutionary Naturalism','Fideism','Witten','Arthur Leonard Schawlow','Henry Margeneau','Andrei Linde'}
AR_MARK=re.compile(r'[\u064b-\u065f\u0670\u06d6-\u06ed]')
QUOTE=re.compile(r'«[\s\S]*?»|“[\s\S]*?”|(?<!\w)‘[\s\S]*?’(?!\w)|"[^"\n]+"')
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
START=re.compile(r'<section\b[^>]*\bid="(ch3-\d+-\d+)"[^>]*>')
ANN=re.compile(r'&nbsp;<bdi lang="(?:ar|en)" dir="(?:rtl|ltr)" style="white-space:nowrap">\([^<]+\)</bdi>')
def norm(s): return ' '.join(unescape(s).split())
def plain(s): return norm(re.sub(r'<[^>]+>','',s))
def strip_marks(s): return AR_MARK.sub('',s)
def arabic_map(s):
    pos=[]; chars=[]
    for i,c in enumerate(s):
        if not AR_MARK.fullmatch(c):
            pos.append(i);chars.append(c)
    return ''.join(chars),pos
def bounds(s,ar):
    return r'(?<!\w)'+(r'(?:[وفبكل]){0,2}' if ar else '')+re.escape(strip_marks(s) if ar else s)+r'(?!\w)'
def span_matches(data,term,ar):
    normdata,positions=arabic_map(data) if ar else (data,list(range(len(data))))
    for m in re.finditer(bounds(term,ar),normdata,0 if ar else re.I):
        start=positions[m.start()];end=positions[m.end()-1]+1
        while ar and end<len(data) and AR_MARK.fullmatch(data[end]):end+=1
        yield start,end
def protected_ranges(data):
    return [(m.start(),m.end()) for m in QUOTE.finditer(data)]
def overlaps(a,b,ranges): return any(a<y and b>x for x,y in ranges)
def repl_pairs(ch): return base_replacements+([('السبب الأول','العلة الأولى')] if ch in ('ch3-3-3','ch3-3-4','ch3-4-3') else [])
def normalize_text(s,ch,counts=None):
    for old,new in repl_pairs(ch):
        n,positions=arabic_map(s)
        # Fallacy stems can take definite articles, attached prepositions and
        # inflections; other replacements require the complete lexical phrase.
        if old.startswith(('أغ','اغ')):
            pat=re.escape(old)+r'(?![\u0621-\u064a])' if old.endswith(('ة','ت')) else re.escape(old)
            # A final construct suffix (e.g. أغلوطته) retains its suffix.
            if old.endswith('ت'):pat=re.escape(old)
        else:pat=r'(?<![\u0621-\u064a])(?:[وفبكل]){0,2}'+re.escape(old)+r'(?![\u0621-\u064a])'
        patches=[]
        for m in re.finditer(pat,n):
            a=m.start();b=m.end()
            if not old.startswith(('أغ','اغ')):a=b-len(old)
            start=positions[a];end=positions[b-1]+1
            while end<len(s) and AR_MARK.fullmatch(s[end]):end+=1
            if overlaps(start,end,protected_ranges(s)):continue
            patches.append((start,end,new))
        for a,b,v in reversed(patches):s=s[:a]+v+s[b:]
        if patches and counts is not None: counts[old+' → '+new]+=len(patches)
    return s

class TextParser(HTMLParser):
    def __init__(self,html):
        super().__init__(convert_charrefs=False)
        self.html=html; self.stack=[]; self.nodes=[]
        self.lines=[0]+[m.end() for m in re.finditer('\n',html)]
        self.feed(html)
    def pos(self):
        line,col=self.getpos();return self.lines[line-1]+col
    def handle_starttag(self,tag,attrs):
        if tag not in VOID:self.stack.append((tag,dict(attrs),self.pos()))
    def handle_startendtag(self,tag,attrs):pass
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                del self.stack[i:];break
    def handle_data(self,data):
        if data:self.nodes.append((self.pos(),data,tuple(self.stack)))

def classes(st):return {c for _,a,_ in st for c in a.get('class','').split()}
def tags(st):return {t for t,_,_ in st}
def protected(st):
    cs=classes(st);ts=tags(st)
    return bool(ts & {'blockquote','q','cite','script','style','a','em','i','h1'} or
      cs & {'golden-quote','hikam-source-depth-citation','source-citation','source-ref','chapter-kicker','chapter-title','chapter-source','chapter-stamp','chapter-tabnum','source-meta','bibliography','quotation','source-quote'} or
      any('citation' in c or c.startswith('bibliographic') for c in cs))
def apply_patches(s,ps):
    for a,b,v in sorted(ps,reverse=True):s=s[:a]+v+s[b:]
    return s
def p_records(s):
    # Match the repository's paragraph anchoring contract. Depth paragraphs are
    # not cue targets, but retain their indexes in a stable parallel list.
    return [(m.start(),m.end(),m.group(0),plain(m.group(1)),[unescape(x) for x in re.split(r'<[^>]+>',m.group(1))]) for m in re.finditer(r'<p(?:\s[^>]*)?>([\s\S]*?)</p>',s)]
def one_node(p,phrase):
    hits=[x for x in p[4] if phrase in x]
    return len(hits)==1 and hits[0].count(phrase)==1
def bdi(eq,ar):
    lang,dir=('en','ltr') if ar else ('ar','rtl')
    return '&nbsp;<bdi lang="'+lang+'" dir="'+dir+'" style="white-space:nowrap">('+escape(eq,quote=False).replace(' ','&nbsp;')+')</bdi>'
def equivalents(s,ar):
    lang='en' if ar else 'ar'
    return {norm(m.group(1)).casefold() for m in re.finditer(r'<bdi\b[^>]*\blang="'+lang+r'"[^>]*>\(([^<]+)\)</bdi>',s)}
def p_index_at(ps,pos):
    for i,p in enumerate(ps):
        if p[0]<=pos<p[1]:return i
    return None
def anchor_indices(ch,items):
    ps=p_records(ch); ans={}
    for item in items:
        hits=[i for i,p in enumerate(ps) if norm(item['passage']) in p[3] and one_node(p,item['text'])]
        if len(hits)!=1:
            raise AssertionError(f'Baseline cue paragraph {item["id"]}: {len(hits)}')
        ans[item['id']]=hits[0]
    return ans
def annotate(ch,ident,ar,items,indices,pairs):
    used=[];skipped=[]
    for tid,en,ar_term in pairs:
        eq=en if ar else ar_term
        if not eq or len(eq)>52:
            skipped.append((tid,'length/empty'));continue
        if norm(eq).casefold() in equivalents(ch,ar):continue
        # For English plural alias, Arabic counterpart must carry the right number.
        source=ar_term if ar else en
        ps=p_records(ch)
        choices=[]
        for offset,data,st in TextParser(ch).nodes:
            cs=classes(st);ts=tags(st)
            if protected(st) or 'bdi' in ts or 'details' in ts or 'table' in ts:continue
            if 'chapter-body' not in cs or 'end-block' in cs:continue
            if 'p' not in ts:continue
            # Favor the first meaningful ordinary paragraph; then definition and
            # other visible prose aids. Avoid dense lists, tables, and captions.
            rank=0 if 'box' not in cs and 'analogy' not in cs and 'section-objective' not in cs else 1 if 'definition' in cs else 2
            if 'golden-quote' in cs:continue
            for a,b in span_matches(data,source,ar):
                if overlaps(a,b,protected_ranges(data)):continue
                pos=offset+b
                # Don't annotate substrings already followed by an explicit gloss.
                after=ch[pos:pos+110]
                if re.match(r'(?:</(?:strong|b|span)>)*(?:\s|&nbsp;)*(?:<bdi\b|\([\w\u0600-\u06ff])',after):continue
                # Avoid breaking a longer lexical phrase selected for this chapter.
                # Longest phrases are tried first; skip a shorter overlapping
                # annotation if an existing bilingual expression follows it.
                pi=p_index_at(ps,pos-1)
                if pi is None:continue
                p=ps[pi]; new_raw=p[2][:pos-p[0]]+bdi(eq,ar)+p[2][pos-p[0]:]
                new_parts=p_records(new_raw)[0]
                anchors=[it for it in items if indices[it['id']]==pi]
                if any(not one_node(new_parts,it['text']) for it in anchors):continue
                # Exact current passage is preferred. If every meaningful
                # occurrence is in a cue paragraph, re-anchor just that passage.
                affected=sum(norm(it['passage']) not in new_parts[3] for it in anchors)
                choices.append((rank,affected,pos,pi))
        if not choices:
            skipped.append((tid,'no safe main-prose occurrence'));continue
        # First ordinary occurrence, except if a later occurrence avoids
        # changing an exact companion passage. Insertion only, no prose rewrite.
        _,_,pos,pi=min(choices,key=lambda x:(x[0],x[1],x[2]))
        ch=ch[:pos]+bdi(eq,ar)+ch[pos:]
        used.append((tid,source,eq))
    return ch,used,skipped

manifest=json.loads(MAN.read_text(encoding='utf8'))
items_by_ch=defaultdict(list)
for item in manifest['companions']:items_by_ch[item['chapter']].append(item)
stats=[];total_replacements=Counter();all_local=[]
for file in sorted((SRC/'chapters').glob('subtopic-3-*.html')):
    source=file.read_text(encoding='utf8')
    starts=list(START.finditer(source)); out=[source[:starts[0].start()]]
    for i,start in enumerate(starts):
        ident=start.group(1);end=starts[i+1].start() if i+1<len(starts) else len(source)
        old=source[start.start():end];ar='rtl' in start.group(0) or 'lang="ar"' in start.group(0)
        items=items_by_ch[ident];indices=anchor_indices(old,items)
        before=len(ANN.findall(old));counts=Counter();patches=[]
        for offset,data,st in TextParser(old).nodes:
            if protected(st):continue
            if not ('chapter-body' in classes(st) or 'end-block' in classes(st) or 'chapter-frontmatter' in classes(st)):continue
            # Quoted spans inside text and bibliographic/citation elements are
            # protected; variant normalization is allowed in authored teaching,
            # source-depth paraphrase, roadmap and revision text.
            new=normalize_text(data,ident,counts) if ar else data
            if new!=data:patches.append((offset,offset+len(data),new))
        ch=apply_patches(old,patches)
        # Fix the single earlier conflation of fitrah and innate disposition.
        if ident=='ch3-1-4':
            ch=ch.replace('الفطرة&nbsp;<bdi lang="en" dir="ltr" style="white-space:nowrap">(innate&nbsp;disposition)</bdi>','الفطرة'+bdi('innate nature',True))
        # Normalize existing authored foreign-parentheses without translating
        # or silently resolving disputed source pairings.
        if ar:
            ps=[]
            for offset,data,st in TextParser(ch).nodes:
                if protected(st) or 'bdi' in tags(st) or 'details' in tags(st):continue
                if 'chapter-body' not in classes(st):continue
                for m in re.finditer(r' +\(([^()]+)\)',data):
                    if m.group(1) in existing_pairs and not overlaps(m.start(),m.end(),protected_ranges(data)):
                        ps.append((offset+m.start(),offset+m.end(),bdi(m.group(1),True)))
            ch=apply_patches(ch,ps)
        # Re-anchor substitutions only where original text no longer exists.
        oldps=p_records(old); ps=p_records(ch)
        assert len(oldps)==len(ps),ident
        fields=('passage','text','title','explanation','simple','why_here','remember','added_value')
        changed_records=0
        for item in items:
            original=dict(item); idx=indices[item['id']]
            if ar:
                for key in fields:
                    if isinstance(item.get(key),str):item[key]=normalize_text(item[key],ident)
            if not one_node(ps[idx],item['text']):
                if one_node(ps[idx],original['text']):item['text']=original['text']
                else:raise AssertionError('Substitution split cue '+item['id'])
            if norm(item['passage']) not in ps[idx][3]:item['passage']=ps[idx][3]
            changed_records+=item!=original
        # One chosen contextual equivalent per concept per dossier; try the
        # longest source expressions first so a phrase is not split apart.
        pairs=[]
        for tid in plan[ident]:
            en,ar_term,status=rows[tid]
            assert status!='H',tid
            pairs.append((tid,en,ar_term))
            pairs.extend((tid,x,y) for x,y in aliases.get(tid,[]))
        pairs.extend(('local',x,y) for x,y in extras.get(ident,[]))
        # Avoid duplicate aliases of the same rendered expression while
        # retaining grammatical variants when one surface form is absent.
        pairs=sorted(set(pairs),key=lambda x:(-len(x[2] if ar else x[1]),x[0],x[1],x[2]))
        ch,used,skipped=annotate(ch,ident,ar,items,indices,pairs)
        ps=p_records(ch);assert len(ps)==len(oldps),ident
        for item in items:
            idx=indices[item['id']]
            if norm(item['passage']) not in ps[idx][3]:
                item['passage']=ps[idx][3];changed_records+=1
            assert one_node(ps[idx],item['text']),item['id']
            assert sum(norm(item['passage']) in p[3] and one_node(p,item['text']) for p in ps)==1,item['id']
        # Check structure (only new inline bdi tags can be introduced).
        assert re.findall(r'<(?:section|h[1-6]|table|tr|td|th|details|summary|p|div|ol|ul|li)\b[^>]*>',old)==re.findall(r'<(?:section|h[1-6]|table|tr|td|th|details|summary|p|div|ol|ul|li)\b[^>]*>',ch),ident
        assert len(ANN.findall(ch))>=before,ident
        after=len(ANN.findall(ch))
        total_replacements.update(counts)
        all_local.extend((ident,term,eq) for tid,term,eq in used if tid=='local')
        stats.append({'id':ident,'lang':'ar' if ar else 'en','before':before,'after':after,'added':after-before,'used':used,'skipped':skipped,'normalizations':dict(counts),'cue_field_updates':changed_records})
        out.append(ch)
    file.write_text(''.join(out),encoding='utf8')
assert len(stats)==43 and set(x['id'] for x in stats)==set(plan),len(stats)
assert all(x['after']>0 for x in stats),[x['id'] for x in stats if not x['after']]
MAN.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
# Maintain the same editorial register. New local expressions are separately
# identified as direct equivalents of definitions/phrases in the named dossier,
# not falsely claimed to be bilingual quotations from the primary source.
reg=reg.replace('Version 0.2','Version 0.3',1)
reg=reg.replace('| MET-044 | fitrah | الفطرة |','| MET-044 | innate nature | الفطرة |')
reg=reg.replace('| MET-046 | sensus divinitatis | الإحساس الإلهي |','| MET-046 | sense of divinity | الإحساس الإلهي |')
reg+='\n\n## Section 3 implementation note (1 December 2026)\n\n'
reg+='The contextual pass uses preferred expressions at meaningful occurrences in 43 active dossiers. Grammatical variants (including plural forms) retain their number. Fitrah is rendered as **innate nature**, distinguished from the **innate disposition** (النزوع الفطري); sense of divinity is the English expression for the source’s Latin *sensus divinitatis*. Previously documented H entries remain unresolved and are not newly asserted. Existing source-attested parentheses are directionally isolated without reinterpretation. Local direct equivalents below are contextual renderings of the named dossier expressions, not claims of explicit primary-source bilingual attestation.\n\n'
reg+='| Dossier | Source expression | Inline equivalent |\n|---|---|---|\n'
for ch,term,eq in sorted(set(all_local)):reg+='| '+ch[2:].replace('-','.')+' | '+term+' | '+eq+' |\n'
REG.write_text(reg,encoding='utf8')
report=['# Section 3 — bilingual terminology implementation','', 'Baseline: c41afc43a8485f282f7148b24c9dc2bfe7bb3304. Scope: 43 active dossiers, 3.1–3.8. Source quotations, bibliography, markup architecture and chapter boundaries are protected. No new study aids or philosophical content.','', 'Counts include the 58 previous annotations and existing opposite-language parentheses isolated in this pass. Normalizations count chapter HTML text occurrences only; companion field changes are separately counted. An unplaced candidate is not automatically a missing term: it may be absent, already glossed, quoted, nested in another phrase, or lack a safe cue-compatible position.','', '| Dossier | Previous | Added | Total | Authored normalizations | Companion field updates* |','|---|---:|---:|---:|---:|---:|']
for x in stats:
    report.append('| '+x['id'][2:].replace('-','.')+' | '+str(x['before'])+' | '+str(x['added'])+' | '+str(x['after'])+' | '+str(sum(x['normalizations'].values()))+' | '+str(x['cue_field_updates'])+' |')
report += ['', '*Update operations; a record may be updated more than once. The 526 companion IDs and source metadata are retained.', '', '## Contextual term inventory']
for x in stats:
    report+=['','### '+x['id'][2:].replace('-','.')]
    report+=['- '+term+' → '+eq+' ('+tid+')' for tid,term,eq in x['used']]
    if x['normalizations']:report+=['- Normalized '+k+': '+str(v) for k,v in sorted(x['normalizations'].items())]
    if x['skipped']:report+=['- Candidate review: '+str(len(x['skipped']))+' surface-form attempts not placed (see scope note).']
report+=['','## Totals','',f'Active dossiers: {len(stats)}. Prior inline spans: {sum(x["before"] for x in stats)}. New inline spans: {sum(x["added"] for x in stats)}. Total inline spans: {sum(x["after"] for x in stats)}. Authored terminology normalizations: {sum(total_replacements.values())}.','', 'This is a scoped contextual implementation, not an assertion that every provisional register entry has been source-verified or every possible technical phrase exhaustively annotated.']
REPORT.write_text('\n'.join(report)+'\n',encoding='utf8')
print(json.dumps({'dossiers':len(stats),'prior':sum(x['before'] for x in stats),'added':sum(x['added'] for x in stats),'total':sum(x['after'] for x in stats),'normalizations':dict(total_replacements),'per_dossier':[(x['id'],x['added'],x['after']) for x in stats]},ensure_ascii=False))
