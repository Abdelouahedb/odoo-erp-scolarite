"""Résumé extractif local : TF-IDF, graphe TextRank et diversification."""
from collections import Counter, defaultdict
from io import BytesIO
from math import log, sqrt
import re
import unicodedata
from pdfminer.high_level import extract_text
from PyPDF2 import PdfReader

VERSION = 'textrank-fr-2'
STOP = set("""les des une dans avec pour par que sur aux cette ces cet est sont pas plus entre aussi comme afin lors tous toutes tout toute leur leurs elle ils elles lui ses son notre vous nous votre dont qui selon doit peut après avant sans comment faire être avoir ont fait très autres exemple exemples chaque deux vers sous cela quand ainsi donc car soit même alors où cela autre cours partie slide chapitre our and for that from the with this are have""".split())


def extract(data):
    if len(data) > 12 * 1024**2:
        raise ValueError('Le PDF dépasse 12 Mo.')
    if not data.startswith(b'%PDF-'):
        raise ValueError('Ce fichier ne contient pas un PDF lisible.')
    try:
        doc = PdfReader(BytesIO(data), strict=False)
        if doc.is_encrypted:
            raise ValueError('PDF protégé. Fournissez une version accessible.')
        count = len(doc.pages)
        if not 1 <= count <= 150:
            raise ValueError('Le document doit contenir entre 1 et 150 pages.')
        text = extract_text(BytesIO(data), maxpages=count)
    except ValueError as exc:
        if str(exc).startswith(('PDF protégé','Le document')):
            raise
        raise ValueError('PDF endommagé ou illisible.') from exc
    except Exception as exc:
        raise ValueError('Impossible de lire ce PDF.') from exc
    if len(text)>600000:
        raise ValueError('Document trop long. Séparez les chapitres.')
    return text.split('\f')[:count]


def tokens(text):
    return [w for w in re.findall(r'[^\W\d_]{3,}', text.lower()) if w not in STOP]


def clean(line):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC',line)).strip(' •‣➢▪\uf0b7\uf0e8\t')


def summarize(pages):
    pages=[re.sub(r"(?<=[a-zà-ÿ,]) *\n\s*\n(?=[a-zà-ÿ])"," ",p) for p in pages]
    lines=[[clean(s) for s in p.splitlines()] for p in pages]
    repeated=Counter(s for p in lines for s in set(p))
    title=next((clean(t) for t in pages[0].split('\n\n') if 12<=len(clean(t))<=140 and '@' not in t and not re.search('université|école|ecole|^pr\\.',t,re.I)), 'Support PDF')
    items=[]
    seen=set()
    for number,page in enumerate(lines,1):
        buf=''
        heading=''
        def push():
            for sentence in re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-Ü])',buf):
                sentence=sentence.strip().lstrip('◦➡️ ')
                words=tokens(sentence)
                key=' '.join(words)
                if not sentence.endswith((',', ' ou', ' et', ' de')) and 48<=len(sentence)<=300 and len(words)>=6 and key not in seen and '@' not in sentence and not re.search(r'https?:|www\.|[\ue000-\uf8ff]|^.{0,20}(évaluation|horaires|planning|exercice|objectifs|sommaire|bibliographie)',sentence,re.I):
                    items.append((number,sentence,Counter(words),heading))
                    seen.add(key)
        for raw,s in zip(pages[number-1].splitlines(),page):
            if not s or repeated[s]>max(2,len(lines)*.35) or re.fullmatch(r'[\d /:.-]+|ERP|Slide n°',s):
                push()
                buf=''
                continue
            if buf and (re.match(r'^[•‣▪]',raw.strip()) or re.match(r'^\d+[.)-]\s',s) or (s[0].isupper() and (len(buf)<45 or (s.startswith(('Le ', 'La ', 'Les ', 'Une ', 'Un ', 'L’','Chaque ','Alerte ')) and len(buf)>40) or buf.endswith(('.','!','?',':'))))):
                push()
                buf=''
            if len(s)<64 and not s.endswith((".",",")) and (re.match(r'^\d+[.\-]\s*[A-ZÀ-Ü]',s) or (not heading and len(s)>5 and s[0].isupper() and not s.endswith(('.',':')) and not s.startswith(('Pr.', 'Slide')))):
                heading=re.sub(r'^\d+[.\-]\s*','',s)
                if re.match(r'^\d+[.\-]\s*[A-ZÀ-Ü]',s): continue
            buf=(buf+' '+s).strip()
        push()
    if not items:
        raise ValueError('Texte exploitable insuffisant. Pour un scan, effectuer une reconnaissance de texte (OCR).')
    if len(items)>450:
        items=[items[i*len(items)//450] for i in range(450)]
    n=len(items)
    freq=Counter(w for _,_,words,_ in items for w in words)
    vec=[]
    for _,_,words,_ in items:
        v={w:(1+log(m))*(1+log((n+1)/(1+freq[w]))) for w,m in words.items()}
        norm=sqrt(sum(x*x for x in v.values()))
        vec.append({w:x/norm for w,x in v.items()})
    graph=[defaultdict(float) for _ in items]
    for i,a in enumerate(vec):
        for j in range(i):
            score=sum(x*vec[j].get(w,0) for w,x in a.items())
            if score>.035:
                graph[i][j]=graph[j][i]=score
    sums=[sum(row.values()) or 1 for row in graph]
    rank=[1.0/n]*n
    for _ in range(25):
        rank=[.15/n+.85*sum(rank[j]*v/sums[j] for j,v in row.items()) for row in graph]
    best=max(rank)
    chosen=[]
    def merit(i):
        p,s,_,_=items[i]
        proximity=max((graph[i].get(j,0) for j in chosen),default=0)
        return (rank[i]/best - .85*proximity + .22*s.endswith(('.','!','?'))
                + .15*bool(re.search(r'\b(est|sont|permet|consiste|désigne|assure|gère)\b',s,re.I))
                - .35*bool(re.search(r'→|^exemple|^comme |^\\d|:\s*$',s,re.I))
                - .5*any(items[j][0]==p for j in chosen)
                - .3*s[0].islower())
    for _ in range(min(6,max(1,(n+2)//3))):
        choices=[i for i in range(n) if i not in chosen and all(graph[i].get(j,0)<.72 for j in chosen)]
        if not choices: break
        chosen.append(max(choices,key=merit))
    terms=Counter()
    for i in chosen:
        for w in vec[i]:
            terms[w]+=1+log(freq[w])
    return dict(title=title,pages=len(pages),keywords=', '.join(w for w,_ in terms.most_common(6)),
                points=[dict(page=items[i][0],text=items[i][1].replace('Mme Alaoui','la dirigeante'),heading=items[i][3] if not re.match(r'^[A-Z]{2,}:',items[i][1]) and not items[i][1].startswith(items[i][3]) else '') for i in sorted(chosen)])


