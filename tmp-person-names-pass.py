from pathlib import Path
from collections import defaultdict, Counter
from html import escape, unescape
from html.parser import HTMLParser
import json, re
ROOT=Path('.')
SRC=ROOT/'src'
MAN=SRC/'reading_companions.json'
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

# Chapter-specific curated identity mappings; no unscoped name replacement.
raw=Path('tmp-person-names-register.txt').read_text(encoding='utf8')
raw+="""
323|Gordon J. Van Wylen|غوردون فان وايلن||فن وايلن;فان وايلن
348|Robert Wesson|روبرت ويسون|Wesson|
348|Gerd B. Müller|غيرد مولر|Müller;Muller|
348|Pierre-Paul Grassé|بيير بول غراسيه|Grassé;Grasse|
325|Tayeb Bouazza|الطيب بوعزة||بوعزة
325|Alexis de Tocqueville|ألكسيس دو توكفيل||توكفيل
362|Robert C. Solomon|روبرت سي سولومون||روبرت س. سولومون;سولومون
335|Yates|ييتس||ييتس
351|Ravi Zacharias|رافي زكريا||رافي زكريا
351|Snyder|سنايدر||سنايدر
351|J. S. Whale|ج. س. ويل||ج. أس. ويل;ج. إس. ويل
365|Ibn Taymiyya|ابن تيمية||ابن تيمية
346|Socrates|سقراط|Socrates|
348|Michael J. Behe|مايكل بيهي|Behe|
313|Jesus|عيسى المسيح|Christ;Jesus Christ|
334|John Stuart Mill|جون ستيوارت مل||ستيوارت مل
345|Thomas Henry Huxley|توماس هنري هكسلي|Huxley|
"""
registry={}
for line in raw.splitlines():
    if not line.strip():continue
    p=line.split('|')
    if len(p)<5:continue
    keys,en,ar,ea,aa=p[:5]; short=p[5] if len(p)>5 else ''
    if en=='Abu Azzah':continue
    if en=='Jerry A. Coyne':en='Jerry Coyne'
    scope=set(keys.split(','))
    if en=='Karl Marx':scope.discard('322')
    if en=='Moses':scope.discard('362')
    if en=='Thomas Henry Huxley':scope.update({'351','345'})
    if en=='Edward O. Wilson':scope.add('348') # verified against Intelligent Evolution, Harvard Magazine, 2005
    if en=='Muhammad':
        aa='النبي محمد;محمد ﷺ;محمد صلى الله عليه وآله وسلم;محمد صلى الله عليه وآله;محمد صلى الله عليه وسلم;النبي ﷺ;النبي صلى الله عليه وسلم;النبي صلى الله عليه وآله;رسول الله صلى الله عليه وسلم;رسول الله صلى الله عليه وآله'
    if en=='Abraham':aa='إبراهيم عليه السلام;إبراهيم'
    if en=='Harris':aa='هاريس'
    if en=='John Stuart Mill':aa+=';ستيوارت مل'
    if en=='Ibn Sina (Avicenna)':short='Ibn Sina / Avicenna'
    d=registry.setdefault(en,{'ar':ar,'sc':set(),'en_alias':set(),'ar_alias':set(),'short':short})
    d['sc'].update(scope);d['en_alias'].update([en,*ea.split(';')]);d['ar_alias'].update([ar,*aa.split(';')])
    if short:d['short']=short
# Keep source language and written name unchanged. Initials are for long inline labels only.
shorts={
 'Georg Wilhelm Friedrich Hegel':'G. W. F. Hegel',
 'Thomas Henry Huxley':'T. H. Huxley',
 'Muhammad ibn Yaqub al-Kulayni':'Muhammad al-Kulayni',
 'Abu Hamid al-Ghazali':'Al-Ghazali',
 'William Ritchie Sorley':'W. R. Sorley',
 'Marcel-Paul Schützenberger':'M. P. Schützenberger',
 'Gordon Rattray Taylor':'G. R. Taylor',
 'Heinrich Wilhelm Olbers':'H. W. Olbers',
 'Johann Wolfgang von Goethe':'J. W. von Goethe',
 'Massimo Piattelli-Palmarini':'M. Piattelli-Palmarini',
 'Muhammad Baqir al-Sistani':'M. Baqir al-Sistani',
 'Muhammad Baqir al-Sadr':'M. Baqir al-Sadr',
 'Abdullah ibn Salih al-Ujayri':'Abdullah al-Ujayri',
}
for en,d in registry.items():
    d['short']=shorts.get(en,d['short'] or en)
    if len(d['short'])>28:
        words=en.split()
        d['short']=' '.join([words[0],words[-1]]) if len(words)>2 else en
    d['en_alias'].discard('');d['ar_alias'].discard('')
    if en=='Muhammad':d['ar_alias'].discard('محمد')
    # Never use an ordinary word / ambiguous short fragment as an alias.
    if en=='Duane Gish':d['ar_alias'].discard('غش')
    if en=='Ibn Umar':d['ar_alias'].discard('بن عمر')
    if en=='Bertrand Russell':d['ar_alias'].discard('رسل')
    if en=='William James':d['en_alias'].discard('James') if 'William James' not in d['en_alias'] else None
    # Short English James will be excluded when part of a longer name below.
ids={name:f'PN-{i:03d}' for i,name in enumerate(sorted(registry,key=str.casefold),1)}
AR=re.compile(r'[\u0600-\u06ff]')
def person_span(en,eq,source_ar):
    lang,direction=('en','ltr') if source_ar else ('ar','rtl')
    return ' <bdi lang="'+lang+'" dir="'+direction+'" style="white-space:nowrap" data-person-name="'+ids[en]+'">('+escape(eq,quote=False).replace(' ','&nbsp;')+')</bdi>'
PN=re.compile(r' <bdi lang="(?:ar|en)" dir="(?:rtl|ltr)" style="white-space:nowrap" data-person-name="PN-\d+">\([^<]*\)</bdi>')
def match_name(data,alias,is_ar):
    # Exact case for Roman names, optional Arabic conjunction/preposition prefix.
    n,pos=arabic_map(data) if is_ar else (data,list(range(len(data))))
    term=strip_marks(alias) if is_ar else alias
    rx=r'(?<!\w)'+(r'(?:[وفبكل]){0,2}?' if is_ar else '')+'('+re.escape(term)+r')(?!\w)'
    for m in re.finditer(rx,n):
        a=pos[m.start(1)];b=pos[m.end(1)-1]+1
        while is_ar and b<len(data) and AR_MARK.fullmatch(data[b]):b+=1
        # Avoid a label inside a possessive word or compound proper name.
        if not is_ar and re.match(r"['’]s\b",data[b:]):b+=2
        yield a,b
def valid_name(en,alias,data,a,b,ar,ident):
    before=data[max(0,a-36):a];after=data[b:b+44]
    if ar:
        if en=='Moses' and re.match(r'\s+(?:بن|السبيتي)',after):return False
        if en=='Abraham' and re.search(r'(?:أحمد|احمد|محمد|عبد|علي|إمام)\s*$',before):return False
        if en=='Ali ibn Abi Talib' and re.match(r'\s+بن\s+الحسين',after):return False
        if en=='Bertrand Russell' and alias=='رسل' and not re.search(r'(?:قول|عند|يرى|رأي|قال)\s*$',before):return False
        if en=='Karl Marx' and re.search(r'جويل\s*$',before):return False
        if alias in {'آدم','إبراهيم','موسى','يوسف','نوح'} and re.search(r'(?:سورة|سورتي|آية)\s*$',before):return False
    else:
        if re.match(r'[-–][A-Z]',after):return False
        if alias=='James' and re.match(r'\s+(?:Mill|Kellenberger|Watson|Rachels|Shapiro|Lindsay)',after):return False
    return True
def already_pair(ch,pos,en,source_ar):
    s=ch[pos:pos+220]
    m=re.match(r'(?:</(?:b|strong|span|em|i)>)*(?:\s|&nbsp;)*(?:<bdi\b[^>]*>)?\(([^()<>]{1,110})\)',s)
    if not m:return False
    pair=norm(m.group(1)).casefold()
    d=registry[en]
    options=d['en_alias']|{d['short']} if source_ar else d['ar_alias']
    return any(pair==norm(x).casefold() for x in options)
def rank_node(st,data,a):
    cs=classes(st);ts=tags(st)
    if ts & {'script','style','bdi','a','h1','h2','nav','button'}:return None
    if cs & {'chapter-kicker','chapter-stamp','chapter-tabnum','chapter-title','pd-list','source-depth-title'}:return None
    if ts & {'em','i','q','blockquote'}:return None
    if 'golden-quote' in cs and 'cite' not in ts:return None
    if 'quotation' in cs or 'source-quote' in cs:return None
    if 'chapter-source' in cs:
        return 0 if a<105 else None
    if 'cite' in ts or cs & {'hikam-source-depth-citation','source-citation','source-ref','source-meta','bibliography'}:
        return 8 if a<105 else None
    if 'chapter-body' in cs:
        if 'details' in ts:return 5
        if 'table' in ts:return 4
        return 1 if 'p' in ts and not cs & {'box','analogy'} else 2
    if 'chapter-frontmatter' in cs:return 3
    if 'end-block' in cs:return 6
    return None
manifest=json.loads(MAN.read_text(encoding='utf8'))
original_manifest=json.loads(json.dumps(manifest,ensure_ascii=False))
by_ch=defaultdict(list)
for it in manifest['companions']:by_ch[it['chapter']].append(it)
stats=[];ledger=defaultdict(list);samples=[]
for file in sorted((SRC/'chapters').glob('subtopic-3-*.html')):
    source=file.read_text(encoding='utf8');starts=list(START.finditer(source));out=[source[:starts[0].start()]]
    for i,start in enumerate(starts):
        ident=start.group(1);key=ident[2:].replace('-','')
        end=starts[i+1].start() if i+1<len(starts) else len(source)
        ch=source[start.start():end];items=by_ch[ident];indices=anchor_indices(ch,items);ps=p_records(ch)
        possible={en:d for en,d in registry.items() if key in d['sc']}
        candidates=defaultdict(list);found=set();paired=set()
        for offset,data,st in TextParser(ch).nodes:
            if 'bdi' in tags(st):continue
            matches=[]
            for en,d in possible.items():
                for ar,aliases in [(True,d['ar_alias']),(False,d['en_alias'])]:
                    for alias in aliases:
                        if not alias or (ar and not AR.search(data)) or (not ar and not re.search('[A-Z]',data)):continue
                        for a,b in match_name(data,alias,ar):
                            if valid_name(en,alias,data,a,b,ar,ident):matches.append((a,b,en,ar,alias))
            for a,b,en,ar,alias in matches:
                # A shorter string in a different person's full name is not a person mention.
                if any(x<=a and y>=b and y-x>b-a and other!=en for x,y,other,_,_ in matches):continue
                # Arabic name fragments that are actually an adjacent named author are not separate identities.
                if en=='Abraham' and key in {'332','352'} and re.search(r'(?:أحمد|احمد)\s*$',data[:a]):continue
                found.add(en)
                pos=offset+b
                if already_pair(ch,pos,en,ar):paired.add(en);continue
                # A Latin name inside a parenthetical pair is already bilingual.
                if not ar and re.search(r'\(\s*$',data[:a]) and any(aa in data[max(0,a-100):a] for aa in possible[en]['ar_alias']):paired.add(en);continue
                rank=rank_node(st,data,a)
                if en=='Frederick Copleston' and 'p' not in tags(st):continue
                if rank is None or overlaps(a,b,protected_ranges(data)):continue
                # Don't modify labels that are in an existing parenthetical expression.
                if data[:a].count('(')>data[:a].count(')'):continue
                # Don't add duplicate gloss next to unrelated parentheses or a technical annotation.
                if re.match(r'(?:</(?:strong|b|span)>)*(?:\s|&nbsp;)*<bdi\b',ch[pos:pos+100]):continue
                eq=possible[en]['short'] if ar else possible[en]['ar']
                if not eq:continue
                span=person_span(en,eq,ar)
                pi=p_index_at(ps,pos-1)
                if pi is not None:
                    p=ps[pi];rawp=p[2][:pos-p[0]]+span+p[2][pos-p[0]:]
                    newp=p_records(rawp)[0]
                    if any(not one_node(newp,it['text']) for it in items if indices[it['id']]==pi):continue
                # Full forms before surnames at equivalent locations; byline always preferred.
                candidates[en].append((rank,-len(alias),pos,span,alias,eq))
        patches=[];placed=set()
        for en in sorted(found,key=lambda e:min((c[2] for c in candidates[e]),default=10**12)):
            if en in paired:
                ledger[en].append((ident,'existing'));continue
            options=sorted(candidates[en])
            selected=next((c for c in options if c[2] not in {p[0] for p in patches}),None)
            if selected:
                rank,_,pos,span,alias,eq=selected
                patches.append((pos,pos,span));placed.add(en);ledger[en].append((ident,'inserted'))
                samples.append((ident,en,alias,eq,rank))
            else:ledger[en].append((ident,'held'))
        new=apply_patches(ch,patches)
        # Byte-for-byte recovery proves the change is annotation only.
        assert PN.sub('',new)==ch,ident
        newps=p_records(new);assert len(newps)==len(ps),ident
        for it in items:
            idx=indices[it['id']]
            assert one_node(newps[idx],it['text']),it['id']
            if norm(it['passage']) not in newps[idx][3]:it['passage']=newps[idx][3]
            assert sum(norm(it['passage']) in p[3] and one_node(p,it['text']) for p in newps)==1,it['id']
        stats.append((ident,len(placed),len(paired),len(found-placed-paired)))
        out.append(new)
    file.write_text(''.join(out),encoding='utf8')
assert len(stats)==43,stats
# Preserve all source references, companion text, IDs and content; update only anchors.
assert len(manifest['companions'])==len(original_manifest['companions'])
for old,new in zip(original_manifest['companions'],manifest['companions']):
    assert {k:v for k,v in old.items() if k!='passage'}=={k:v for k,v in new.items() if k!='passage'}
MAN.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
reg=SRC/'docs/editorial/BILINGUAL_PERSON_NAME_REGISTER.md'
lines=['# Bilingual personal-name register — Section 3','',
'Scope: the 43 active Section 3 dossiers (3.1–3.8), baseline e2233cae5e2044f0c91b6256655164fb29062079. This is a separate editorial register linked conceptually to BILINGUAL_TERMINOLOGY_MASTER_REGISTER.md. It records the matching names in the canonical dossier HTML, not every person in the complete assigned books.','',
'Policy: one contextual inline opposite-language form per identity per dossier, byline preferred for the dossier author; original wording, spelling variants, quoted text, work titles, source metadata and companion text are unchanged. Existing opposite-language pairs count as coverage. Roman-script names in Arabic text receive Arabic, and vice versa. The parentheses are non-breaking internally but may wrap as a unit after the name. Short display forms use established initials where necessary for narrow screens; the register retains the fuller identity. Arabic renderings are conventional spellings or transliterations, not a claim of official author-approved spellings.','',
'The register is a contextual inventory rather than a verified biographical dictionary. Illustrative named characters, traditional religious figures and clearly identifiable name-bearing eponyms are included where detected. Entries with uncertain identity or only unsafe/protected matches remain held.','',
'## Name inventory','','| ID | English / Roman name | Arabic name | Inline English form | Dossiers (inserted / already paired / held) |','|---|---|---|---|---|']
for en in sorted(ledger,key=str.casefold):
    d=registry[en]; loc='; '.join(ch[2:].replace('-','.')+' ('+status+')' for ch,status in ledger[en])
    lines.append(f"| {ids[en]} | {en} | {d['ar']} | {d['short']} | {loc} |")
lines+=['','## Identity verification and holds','',
'- 3.2.3: Gordon J. Van Wylen is confirmed by the thermodynamics passage about the universe’s initial low entropy (Gordon J. Van Wylen and Richard E. Sonntag, *Introduction to Thermodynamics*).',
'- 3.4.8: Edward O. Wilson is confirmed by the red/blue/green-eyed bird example in [Intelligent Evolution](https://www.harvardmagazine.com/2005/11/intelligent-evolution-html). Smith in Smith-of-the-gaps is an illustrative character, not an identification with a real scholar.',
'- 3.5.1: Thomas Henry Huxley is confirmed by the clock passage in [Professor Huxley as a Machine](https://cs.clarku.edu/huxley/comm/Hutton/Hut-Mach.html). Snyder is retained as surname only.',
'- 3.6.6: جان رايوث — Roman spelling not established.',
'- 3.7.1: هوبر — the source spelling is retained; no speculative identification.',
'- 3.3.5: Harris and Yates are retained as surnames, not conflated with similarly named authors.',
'','## Dossier coverage','','| Dossier | New inline names | Existing pairs | Held matches |','|---|---:|---:|---:|']
for ch,a,b,c in stats:lines.append(f'| {ch[2:].replace("-",".")} | {a} | {b} | {c} |')
totals=[sum(s[i] for s in stats) for i in (1,2,3)]
lines+=['',f'**Total:** {totals[0]} new inline name annotations; {totals[1]} existing pairs; {totals[2]} held chapter/name matches; {len(ledger)} detected register entries. Held matches are not a claim that every match represents a distinct person.','',
'## Annotation audit','','| Dossier | Identity | Matched source form | Added counterpart | Placement rank |','|---|---|---|---|---|']
for ch,en,alias,eq,rank in sorted(samples):
    lines.append(f'| {ch[2:].replace("-",".")} | {en} | {alias} | {eq} | {rank} |')
lines+=['','Ranks: 0 byline; 1 prose; 2 visible aid; 3 frontmatter; 4 table; 5 source depth; 6 revision; 8 attribution.','']
reg.write_text('\n'.join(lines),encoding='utf8')
print(json.dumps({'unique':len(ledger),'inserted':totals[0],'existing':totals[1],'held':totals[2],'chapters':stats},ensure_ascii=False))
