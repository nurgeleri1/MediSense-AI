"""Offline, product-specific drug information. No prescribing or model inference."""
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import json
import re
from urllib.parse import urlparse
try:
    from .turkish_nlp import fold
    from .medicine_catalog import brands as csv_brands, find_brand, record_status
    from .drug_conditions import respond as condition_answer
except ImportError:
    from turkish_nlp import fold
    from medicine_catalog import brands as csv_brands, find_brand, record_status
    from drug_conditions import respond as condition_answer

HERE=Path(__file__).resolve().parent
PERSONAL='Bu ilacı kullanmanızın uygunluğuna veya dozuna burada karar veremem. Başlama, bırakma, doz ve kullanım saati için doktorunuza veya eczacınıza danışın; kullandığınız diğer ilaçları ve sağlık durumunuzu belirtin.'
UNKNOWN_INTERACTION='Kayıt bulunmaması, ilaçların birlikte kullanımının güvenli olduğu anlamına gelmez. Bu kontrol tüm ilaçları, takviyeleri ve etkileşimleri kapsamaz; doktor veya eczacınızla doğrulayın.'
PERSONAL_QUERY=re.compile(r'\b(?:kullanmali\w*|kullanayim\w*|almali\w*|alayim\w*|iceyim\w*|icmeli\w*|vereyim\w*|verilir mi|kullanabilir\w*|kullanabilir miyim|alabilir miyim|icebilir miyim|birakayim\w*|keseyim\w*|birakmali\w*|kac\w*|ne kadar|doz\w*|gunde|saatte|sabah|aksam|ac mi|tok mu|nasil kullan\w*|bana uygun\w*)\b')
INTERACTION_QUERY=re.compile(r'\b(?:etkiles\w*|birlikte|beraber|ayni anda|ayni gun|bir arada|ustune|pesine)\b')
DRUG_QUERY=re.compile(r'\b(?:ilac\w*|prospektus\w*|etken madde\w*|etkin madde\w*|yan etki\w*|etkiles\w*|doz\w*|recete\w*|antibiyotik\w*|antidepresan\w*|antihistaminik\w*)\b')
MODIFIERS={'plus','duo','hot','k','sr','odt','fort','cold','flu','zok','durules',
           'retard','emulgel','advance','infant','reditabs','es','bid','complex','c','forte'}
FORM_PATTERNS={
    'tablet':r'\b(?:tablet\w*|draje\w*)\b',
    'capsule':r'\b(?:kapsul\w*)\b',
    'liquid':r'\b(?:surup\w*|suspansiyon\w*)\b',
    'drops':r'\b(?:damla\w*)\b',
    'gel':r'\b(?:jel\w*)\b',
    'spray':r'\b(?:sprey\w*)\b',
    'suppository':r'\b(?:supozituvar\w*|suppozituvar\w*|fitil\w*)\b',
    'infusion':r'\b(?:infuzyon\w*|flakon\w*|enjeksiyon\w*)\b',
    'inhaler':r'\b(?:inhalasyon\w*|inhaler\w*)\b',
    'nebulizer':r'\b(?:nebul\w*|nebulizasyon\w*)\b',
    'powder':r'\b(?:poset\w*|sase\w*|toz)\b',
    'gargle':r'\b(?:gargara\w*)\b',
}
INGREDIENT_ALIASES={
    'parasetamol':['parasetamol','paracetamol','asetaminofen'],
    'flurbiprofen':['flurbiprofen'], 'tiyokolsikosid':['tiyokolşikosid'],
    'deksketoprofen':['deksketoprofen','dexketoprofen'],
    'naproksen':['naproksen sodyum','naproksen','naproxen'],
    'ibuprofen':['ibuprofen'], 'propifenazon':['propifenazon'], 'kafein':['kafein'],
    'amoksisilin':['amoksisilin','amoxicillin'], 'klavulanik_asit':['klavulanik asit'],
    'amoksiklav':['amoksisilin klavulanik asit','amoksisilin ve klavulanik asit','amoksisilin/klavulanik asit','amoksisilin + klavulanik asit'],
    'asetilsalisilik_asit':['asetilsalisilik asit','acetylsalicylic acid'],
    'diklofenak':['diklofenak sodyum','diklofenak'],
    'hiyosin_butilbromur':['hiyosin-n-butilbromür','hiyosin butilbromür','hiyosin n butilbromür'],
    'kalsiyum_karbonat':['kalsiyum karbonat'], 'magnezyum_karbonat':['magnezyum karbonat'],
    'sodyum_aljinat':['sodyum aljinat'], 'sodyum_bikarbonat':['sodyum bikarbonat'],
    'esomeprazol':['esomeprazol'], 'pantoprazol':['pantoprazol'],
    'lansoprazol':['lansoprazol'], 'setirizin':['setirizin dihidroklorür','setirizin','cetirizine'],
    'desloratadin':['desloratadin'], 'loratadin':['loratadin'],
    'salbutamol':['salbutamol'], 'levotiroksin':['levotiroksin sodyum','levotiroksin','levotroksin'],
    'metoprolol':['metoprolol süksinat','metoprolol'],
    'essitalopram':['essitalopram','escitalopram'],
    'siprofloksasin':['siprofloksasin','ciprofloxacin'],
    'metronidazol':['metronidazol','metronidazole'],
    'doksisiklin':['doksisiklin','doxycycline'],
    'feksofenadin':['feksofenadin','fexofenadine'],
    'budesonid':['budesonid','budesonide'],
    'montelukast':['montelukast'],
    'metformin':['metformin hidroklorür','metformin'],
    'amlodipin':['amlodipin','amlodipine'],
}
INGREDIENT_OVERVIEWS={
    'parasetamol':'Parasetamol ağrı kesici ve ateş düşürücüdür; hafif ve orta şiddette ağrı ile ateşin belirtilerini gidermede kullanılır. Başka parasetamol içeren ürünlerle birlikte kullanım doz aşımı ve karaciğer hasarı riski taşır.',
    'ibuprofen':'İbuprofen steroid olmayan iltihap giderici bir ağrı kesicidir (NSAİİ). Ağrı ve bazı iltihaplı eklem hastalıklarında kullanılır; kullanım alanları ürünün gücüne ve formuna göre değişir. Mide-bağırsak kanaması ve ülser gibi önemli riskleri vardır.',
    'asetilsalisilik_asit':'Asetilsalisilik asit bazı ürünlerde ağrı ve ateş için, bazı düşük güçlü ürünlerde ise trombositlerin kümelenmesini azaltmak amacıyla kullanılır. Bu ürünler birbirinin yerine varsayılamaz; kanama riski önemlidir.',
    'amoksiklav':'Amoksisilin ve klavulanik asit birlikte, duyarlı bakterilerin neden olduğu belirli enfeksiyonların tedavisinde kullanılan bir antibiyotik oluşturur. Penisilin alerjisi önemli bir engeldir; antibiyotik seçimini hekim yapar.'
}


def normalize(text):
    text=re.sub(r'\bmikrogram\b','mcg',fold(text))
    return re.sub(r'\s+',' ',text.replace('’',"'").replace('®','')).strip()


@lru_cache(maxsize=1)
def knowledge():
    data=json.loads((HERE/'drug_knowledge.json').read_text(encoding='utf-8'))
    for product in data['products']:
        if product['verification']!='official_documents_reviewed' or not product['sources']:
            raise ValueError('Unreviewed medicine record')
        for ref in product['sources']:
            url=urlparse(ref['url'])
            if url.scheme!='https' or url.hostname not in {'titck.gov.tr','www.titck.gov.tr'}:
                raise ValueError('Medicine source must be the regulator document')
    return data


@lru_cache(maxsize=1)
def interaction_rules():
    return json.loads((HERE/'drug_interactions.json').read_text(encoding='utf-8'))['rules']


def mentions(text):
    normalized=normalize(text)
    possible=[]
    aliases=[('brand',brand,[brand]) for brand in dict.fromkeys(list(knowledge()['families'])+csv_brands())]
    aliases += [('ingredient',key,names) for key,names in INGREDIENT_ALIASES.items()]
    for kind,key,names in aliases:
        for name in names:
            # Turkish case suffixes after an apostrophe are outside the matched name.
            suffix=r'(?:un|in|nun|nin|u|i|yu|yi|a|e|dan|den|la|le)?' if kind=='brand' else ''
            for match in re.finditer(r'(?<!\w)'+re.escape(normalize(name))+suffix+r'(?!\w)',normalized):
                possible.append(dict(kind=kind,key=key,start=match.start(),end=match.end()))
    chosen=[]
    for item in sorted(possible,key=lambda m:-(m['end']-m['start'])):
        if not any(item['start']<other['end'] and item['end']>other['start'] for other in chosen):
            chosen.append(item)
    return sorted(chosen,key=lambda m:m['start'])


def modifiers(text):
    # Hyphens delimit suffixes (Parol-K) rather than erasing them.
    return set(re.findall(r'\b[a-z]+\b',normalize(text))) & MODIFIERS


def forms(text):
    normalized=normalize(text)
    result={key for key,pattern in FORM_PATTERNS.items() if re.search(pattern,normalized)}
    if result & {'nebulizer','inhaler'}:result.discard('liquid')
    if 'powder' in result and 'liquid' in result:result.discard('powder')
    return result


def selectors(text):
    normalized=normalize(text)
    return re.findall(r'\d+(?:[.,]\d+)?',normalized), forms(text), modifiers(text)


def compatible(query,label):
    numbers,wanted_forms,wanted_modifiers=selectors(query)
    actual_numbers,actual_forms,actual_modifiers=selectors(label)
    if numbers and not set(n.replace(',','.') for n in numbers)<=set(n.replace(',','.') for n in actual_numbers):
        return False
    if wanted_forms and not wanted_forms<=actual_forms:return False
    if wanted_modifiers and wanted_modifiers!=actual_modifiers:return False
    # Specifying the ordinary product's strength must not silently select PLUS/K/DUO.
    if (numbers or wanted_forms) and not wanted_modifiers and actual_modifiers:return False
    requested_units=set(re.findall(r'\d\s*(mcg|mg|ml|g)\b',normalize(query)))
    actual_units=set(re.findall(r'\d\s*(mcg|mg|ml|g)\b',normalize(label)))
    if not requested_units<=actual_units:return False
    for qualifier in ['enterik','kontrollu','uzatilmis','mikropellet','efervesan','cigneme','film','kapli','pediatrik']:
        if qualifier in normalize(query) and qualifier not in normalize(label):return False
    return True


def identity(label):
    numbers,form,mods=selectors(label.split('(')[0])
    return tuple(n.replace(',','.') for n in numbers),tuple(sorted(form)),tuple(sorted(mods))


def resolve(mention,query):
    products=knowledge()['products']
    if mention['kind']=='brand':
        brand=mention['key']
        rows=find_brand(brand)
        if brand not in knowledge()['families']:
            return None,list(dict.fromkeys(row['brand_name']+' '+row['product_variant']
                                           for row in rows if row['product_variant'].strip()))[:5]
        possible=[r for r in knowledge()['families'][brand] if compatible(query,r['name'])]
        identities={identity(r['name']) for r in possible}
        eligible=[p for p in products if p['brand']==brand and compatible(query,p['name'])]
        if len(identities)==1 and len(eligible)==1:
            return eligible[0],[]
        return None,list(dict.fromkeys(r['name'] for r in possible))[:5]
    ingredient=mention['key']
    required={'amoksisilin','klavulanik_asit'} if ingredient=='amoksiklav' else {ingredient}
    eligible=[p for p in products if {i[0] for i in p['ingredients']}==required and compatible(query,p['name'])]
    if len(eligible)==1:return eligible[0],[]
    return None,[p['name'] for p in eligible][:5]


def emergency_reason(text,chat):
    if chat.get('drug_emergency'):return 'İlaçla ilişkili önceki acil durum bildiriminiz'
    normalized=normalize(text)
    drug_context=bool(mentions(text)) or bool(DRUG_QUERY.search(normalized)) or bool(chat.get('drug_context'))
    if not drug_context:return None
    overdose=re.search(r'\b(?:fazla|asiri|yanlislikla|yanlislik ile)\b.{0,65}\b(?:ictim|aldim|verdim|almis olabilirim|icmis olabilirim)\b|\bdoz asimi (?:yaptim|oldu)\b',normalized)
    severe=re.search(r'\b(?:dudaklarim|dilim|bogazim|yuzum)\s+(?:birden\s+)?(?:sisti|sisiyor)\b|\bkan kusuyorum\b',normalized)
    # Educational, conditional and explicitly denied events are not current reports.
    if re.search(r'\b(?:olursa|siserse|olabilir mi|nedir|ne demek)\b',normalized) and not re.search(r'\b(?:ictim|aldim|sisti|sisiyor|kusuyorum)\b',normalized):
        return None
    return 'Olası ilaç doz aşımı' if overdose else 'Ciddi ilaç reaksiyonu olabilecek bulgular' if severe else None


def public_product(product):
    return {key:product[key] for key in ['id','name','brand','form','ingredients','checked_on']}


def information(product):
    composition=', '.join(name+' '+strength for _,name,strength in product['ingredients'])
    return '\n\n'.join([
        product['name']+' — '+composition+'. Form: '+product['form']+'.',
        'Ne işe yarar? '+product['purpose'],
        'Yan etkiler: '+product['effects'],
        'Önemli uyarılar: '+product['warnings'],
        'Bu genel bilgi yalnızca adı belirtilen ürün içindir; kişisel kullanım veya doz önerisi değildir.'
    ])


def general_interaction_warnings(products):
    ids={p['id'] for p in products}
    data=json.loads((HERE/'drug_interactions.json').read_text(encoding='utf-8'))
    by_id={p['id']:p for p in products}
    texts=[];refs=[]
    for warning in data.get('general_warnings',[]):
        if warning['source_product'] not in ids:continue
        source_product=by_id[warning['source_product']]
        sources=[s for s in source_product['sources']
                 if s['id'].endswith('_'+warning['source_kind'].lower())]
        if not sources:continue
        texts.append(warning['text']);refs.extend(sources)
    return list(dict.fromkeys(texts)),refs


def general_interaction_information(items):
    """Brand-level education, never a guessed exact product or a safety verdict."""
    if len(items)!=2:return None
    parts=[];refs=[];groups=[]
    for item in items:
        found=dict(kind=item['kind'],key=item['key'])
        if found['kind']!='brand':return None
        eligible=[p for p in knowledge()['products'] if p['brand']==item['key']
                  and compatible(item['query'],p['name'])]
        if not eligible:return None
        groups.append(eligible)
        product,_=resolve(found,item['query'])
        if product:
            parts.append(product['name']+': '+product['purpose'])
            refs.extend(product['sources'])
        else:
            # Existing, independently reviewed general-purpose statements only.
            query=item['key']+' '+' '.join(sorted(modifiers(item['query'])))+' ne işe yarar?'
            # An explicitly requested unknown strength/form must be clarified.
            if re.search(r'\d',item['query']) or forms(item['query']):return None
            info=condition_answer(query,{},knowledge(),mentions(query),normalize,compatible)
            if not info or info['status']!='drug_information' or not info['sources']:return None
            parts.append(info['text'].split('\n\n',1)[0]);refs.extend(info['sources'])
    # Never hide a recorded warning behind a generic "no record" response.
    # If a possible variant has a rule, retain exact-product clarification.
    for left in groups[0]:
        for right in groups[1]:
            if any((left['id'] in r['left'] and right['id'] in r['right']) or
                   (right['id'] in r['left'] and left['id'] in r['right']) for r in interaction_rules()):
                return None
    warnings,warning_sources=general_interaction_warnings(groups[0]+groups[1])
    parts.extend(warnings);refs.extend(warning_sources)
    parts.append('Bu ilaç çifti için kayıtlı, doğrulanmış özel bir etkileşim değerlendirmem yok. '
                 'Bu, birlikte kullanmanın güvenli olduğu anlamına gelmez. '
                 'Size uygunluğunu doktorunuz veya eczacınızla görüşün; burada kullanım onayı veya doz önerisi veremem.')
    return dict(status='drug_interaction',text='\n\n'.join(dict.fromkeys(parts)),
                sources=list({s['id']:s for s in refs}.values()),medicines=[])


def interactions(products):
    parts=[p['name']+': '+p['purpose'] for p in products]
    refs=[ref for product in products for ref in product['sources']]
    by_id={p['id']:p for p in knowledge()['products']}
    for left,right in combinations(products,2):
        matched=[]
        for rule in interaction_rules():
            a,b=left['id'],right['id']
            if (a in rule['left'] and b in rule['right']) or (b in rule['left'] and a in rule['right']):
                matched.append(rule['text'])
                refs.extend(by_id[rule['source_product']]['sources'])
        label=left['name']+' + '+right['name']+': '
        parts.append(label+(' '.join(dict.fromkeys(matched)) if matched else
                           'Bu çift için bilgi tabanımda doğrulanmış etkileşim kaydı yok.'))
    warnings,warning_sources=general_interaction_warnings(products)
    parts.extend(warnings);refs.extend(warning_sources)
    parts.append(UNKNOWN_INTERACTION)
    return '\n\n'.join(parts),list({ref['id']:ref for ref in refs}.values())


def _answer(text,chat):
    """Return a drug response or None. Never mutate the symptom/triage facts."""
    normalized=normalize(text)
    found=mentions(text)
    context=chat.get('drug_context',{})
    # "/doz" in an inhaler's strength identifies a product, not a dose request.
    personal_text=re.sub(r'\d+(?:[.,]\d+)?\s*(?:mcg|mg)\s*/\s*doz\b','',normalized)
    personal=bool(PERSONAL_QUERY.search(personal_text))
    interaction=bool(INTERACTION_QUERY.search(normalized))
    referential=bool(re.search(r'\b(?:bu ilac\w*|bunun|bunu|yan etki\w*|etken madde\w*)\b',normalized))
    form_followup=False
    if not found and referential and not context.get('pending') and not context.get('last_ids') and context.get('last_brand'):
        text=context['last_brand']+' '+text
        normalized=normalize(text)
        found=mentions(text)
    # An unanswered product question still establishes a brand, not a formulation.
    if not found and referential and context.get('pending'):
        prior_names=[item['name'] for item in context['pending']]
        text=' ve '.join(prior_names)+' '+text
        normalized=normalize(text)
        found=mentions(text)
        interaction=interaction or context.get('interaction',False)
    # A form-only response can resolve one outstanding product question.
    if not found and context.get('pending') and len(context['pending'])==1 and (
            re.search(r'\d',normalized) or forms(text)) and not personal:
        prior=context['pending'][0]
        text=prior['name']+' '+text
        normalized=normalize(text)
        found=mentions(text)
        interaction=context.get('interaction',False)
        form_followup=True
    if not found and (referential or interaction) and context.get('last_ids'):
        products=[p for p in knowledge()['products'] if p['id'] in context['last_ids']]
        if personal and not interaction:return dict(status='drug_personal_advice',text=PERSONAL,sources=[],medicines=[])
        if interaction or len(products)>1:
            if len(products)<2:
                return dict(status='drug_clarification',text='Diğer ilacın da tam adını, gücünü ve formunu yazın. '+UNKNOWN_INTERACTION,sources=[],medicines=[])
            result,refs=interactions(products)
            return dict(status='drug_interaction',text=result,sources=refs,medicines=[public_product(p) for p in products])
        return dict(status='drug_information',text=information(products[0]),sources=products[0]['sources'],medicines=[public_product(products[0])])
    if not found:
        if personal and (DRUG_QUERY.search(normalized) or referential or context):
            return dict(status='drug_personal_advice',text=PERSONAL,sources=[],medicines=[])
        if DRUG_QUERY.search(normalized):
            message=('Bu ilaç veya etkileşim için doğrulanmış ürün kaydı bulamadım; bilgi uydurmayacağım. '
                     'Kutudaki tam adı, etken maddeyi, gücü ve formu yazın; doktor veya eczacınıza danışın.')
            if interaction:message+=' '+UNKNOWN_INTERACTION
            return dict(status='drug_unknown',text=message,sources=[],medicines=[])
        return None
    # Personal use requests receive no prescribing decision, even for a known brand.
    if personal and not interaction:
        return dict(status='drug_personal_advice',text=PERSONAL,sources=[],medicines=[])
    if len(found)==1 and found[0]['kind']=='ingredient' and found[0]['key'] in INGREDIENT_OVERVIEWS and not interaction:
        item=found[0]
        tail=normalized[item['end']:]
        if not re.search(r'\d',tail) and not forms(tail):
            required={'amoksisilin','klavulanik_asit'} if item['key']=='amoksiklav' else {item['key']}
            scoped=[p for p in knowledge()['products'] if {i[0] for i in p['ingredients']}==required]
            refs=list({ref['id']:ref for p in scoped for ref in p['sources']}.values())
            chat['drug_context']=dict(pending=[dict(name=INGREDIENT_ALIASES[item['key']][0],options=[])],last_ids=[],interaction=False)
            return dict(status='drug_information',text=INGREDIENT_OVERVIEWS[item['key']]+
                        '\n\nYan etkiler ve diğer uyarılar için ürünün tam adını, gücünü ve formunu yazın. '
                        'Bu açıklama etken madde hakkında genel bilgidir; belirli bir ürünün sizin için uygun olduğunu göstermez.',
                        sources=refs,medicines=[])
    resolved=([p for p in knowledge()['products'] if p['id'] in context.get('last_ids',[])]
              if form_followup else [])
    pending=[]
    interaction_items=[]
    for index,item in enumerate(found):
        end=found[index+1]['start'] if index+1<len(found) else len(normalized)
        clause=normalized[item['start']:end]
        if interaction:interaction_items.append(dict(kind=item['kind'],key=item['key'],query=clause))
        product,options=resolve(item,clause)
        if product:
            if product['id'] not in {p['id'] for p in resolved}:resolved.append(product)
        else:
            pending.append(dict(name=item['key'] if item['kind']=='brand' else
                                INGREDIENT_ALIASES[item['key']][0],options=options))
    # Clarify the participants in an interaction before any product-list output.
    # No missing ingredient, formulation or interaction is inferred here.
    if interaction and (len(found)<2 or pending):
        general=general_interaction_information(interaction_items) if len(found)==2 else None
        if general:
            chat['drug_context']=dict(pending=pending,interaction=True,last_ids=[p['id'] for p in resolved],
                                      interaction_items=interaction_items)
            return general
        if len(found)<2:
            message='Diğer ilacın adını yazar mısınız?'
            if pending:
                message+=' '+', '.join(item['name'] for item in pending)+' ürününün gücü ve formu da henüz net değil.'
        else:
            message='Birlikte kullanımı değerlendirebilmek için her iki ilacın kutudaki tam adını, gücünü ve formunu yazar mısınız?'
        message+=' '+UNKNOWN_INTERACTION
        chat['drug_context']=dict(pending=pending,interaction=True,last_ids=[p['id'] for p in resolved],
                                  interaction_items=interaction_items)
        return dict(status='drug_clarification',text=message,sources=[],medicines=[])
    if pending:
        if (len(found)==1 and found[0]['kind']=='brand' and not interaction
                and re.search(r'\bne ise yarar\b',normalized)):
            brand=found[0]['key']
            reviewed=[p for p in knowledge()['products']
                      if p['brand']==brand and compatible(text,p['name'])]
            # Intersect complete, identical reviewed statements only. One
            # reviewed tablet cannot establish a shared indication with an
            # unreviewed suspension, and ingredient/dose fields are not merged.
            statements=[]
            if len(reviewed)>1:
                sentences=[re.split(r'(?<=[.!])\s+',p['purpose'].strip()) for p in reviewed]
                statements=list(dict.fromkeys(sentence for sentence in sentences[0]
                    if sentence and all(sentence in other for other in sentences[1:])))
            refs=[]
            if statements:
                message='Doğrulanmış ürün kayıtlarının ortak kullanım bilgisi: '+' '.join(statements)
                message+=' Bu açıklama doğrulanmamış formları kapsamaz; kişisel doz veya kullanım onayı değildir.'
                refs=list({ref['id']:ref for p in reviewed for ref in p['sources']}.values())
            else:
                message='Farklı ürün formları için ortak kullanım bilgisini doğrulayamıyorum; içerik veya doz varsaymayacağım.'
            message+='\n\nKutudaki tam ürün adını, gücünü ve formunu yazar mısınız?'
            # Preserve PLUS/DUO/etc. when the next message supplies only a form.
            name=brand+(' '+' '.join(sorted(modifiers(text))) if modifiers(text) else '')
            chat['drug_context']=dict(pending=[dict(name=name,options=[])],interaction=False,last_ids=[])
            return dict(status='drug_clarification',text=message,sources=refs,medicines=[])
        names=', '.join(item['name'] for item in pending)
        options=list(dict.fromkeys(option for item in pending for option in item['options']))[:5]
        message=(names+' için tam ürün net değil veya seçilen formun tıbbi bilgisi doğrulanmış kayıtlarda yok. '
                 'Aynı marka farklı içerik, güç veya formda olabilir. Kutudaki tam adı, gücü ve formu yazar mısınız?')
        if options:message+='\nKayıtlı ürün örnekleri (kullanım önerisi değildir):\n'+'\n'.join('• '+name for name in options)
        unreviewed=any(item['kind']=='brand' and item['key'] not in knowledge()['families'] for item in found)
        if unreviewed:
            message+='\nBu marka CSV kataloğunda bulunuyor; ürüne özel güncel KÜB/KT bilgisi doğrulanmadı. Etken madde, yan etki veya kullanım önerisi uydurmayacağım; eczacınıza danışın.'
        if interaction:message+='\n'+UNKNOWN_INTERACTION
        chat['drug_context']=dict(pending=pending,interaction=interaction,last_ids=[p['id'] for p in resolved])
        return dict(status='drug_unverified' if unreviewed else 'drug_clarification',text=message,sources=[],medicines=[])
    chat['drug_context']=dict(pending=[],interaction=interaction,last_ids=[p['id'] for p in resolved])
    if interaction:chat['drug_context']['interaction_items']=interaction_items
    if interaction or len(resolved)>1:
        if len(resolved)<2:
            return dict(status='drug_clarification',text='Etkileşimi değerlendirmek için diğer ilacın da tam adını, gücünü ve formunu yazın. '+UNKNOWN_INTERACTION,sources=[],medicines=[])
        if len(resolved)>3:
            return dict(status='drug_clarification',text='Bu sınırlı bilgi tabanıyla çoklu ilaç listenizi güvenle değerlendiremem. Tüm ilaç ve takviyelerinizi eczacınıza veya doktorunuza gösterin. '+UNKNOWN_INTERACTION,sources=[],medicines=[])
        result,refs=interactions(resolved)
        return dict(status='drug_interaction',text=result,sources=refs,medicines=[public_product(p) for p in resolved])
    product=resolved[0]
    return dict(status='drug_information',text=information(product),sources=product['sources'],medicines=[public_product(product)])


def personal_context_information(chat):
    """Verified purpose only; never infer that a drug suits the new symptoms."""
    context=chat.get('drug_context',{})
    products=[p for p in knowledge()['products'] if p['id'] in context.get('last_ids',[])]
    if len(products)==1:
        product=products[0]
        return product['name']+': '+product['purpose'],product['sources']
    pending=context.get('pending',[])
    name=pending[0]['name'] if len(pending)==1 else context.get('last_brand')
    if not name:return '',[]
    query=name+' ne işe yarar?'
    found=mentions(query)
    if len(found)!=1:return '',[]
    product,_=resolve(found[0],query)
    if product:
        return product['name']+': '+product['purpose'],product['sources']
    # Only the existing sourced general-purpose record may describe an
    # unresolved brand. A fresh context prevents reusing a prior condition.
    result=condition_answer(query,{},knowledge(),found,normalize,compatible)
    if result and result['status']=='drug_information' and result['sources']:
        return result['text'],result['sources']
    return '',[]


def answer(text,chat):
    """Expose CSV provenance while keeping draft clinical fields out of replies."""
    context=chat.get('drug_context',{})
    normalized_reply=normalize(text)
    reply_mentions=mentions(text)
    # A sourced brand overview keeps a brand, but may have no pending product.
    # Accept a bare strength/form as product identification in that context.
    if (not reply_mentions and context.get('last_brand')
            and not context.get('interaction') and not context.get('pending')
            and not context.get('last_ids')
            and re.fullmatch(r'[\d\s.,/]+(?:mg|mcg|g|ml)(?:\s*/\s*\d*\s*(?:mg|mcg|g|ml))?\s+[\w\s]+', normalized_reply)
            and forms(text)):
        text=context['last_brand']+' '+text
        normalized_reply=normalize(text)
        reply_mentions=mentions(text)
    # Bare names/strengths answer the pending interaction, while explicit new
    # information/prescribing questions retain their normal independent routes.
    followup=(context.get('interaction') and not INTERACTION_QUERY.search(normalized_reply)
              and not PERSONAL_QUERY.search(normalized_reply)
              and not re.search(r'\b(?:nedir|ne ise yarar|yan etki\w*|icin|iyi gelir|hakkinda)\b',normalized_reply)
              and (len(reply_mentions)==1 or (not reply_mentions and
                   (re.search(r'\d',normalized_reply) or forms(text)))))
    if followup:
        items=[dict(item) for item in context.get('interaction_items',[])]
        if not items:
            # Also accept an interaction started before this update was loaded.
            names=[p['name'] for p in knowledge()['products'] if p['id'] in context.get('last_ids',[])]
            names += [p['name'] for p in context.get('pending',[])]
            for name in names:
                found=mentions(name)
                if len(found)==1:items.append(dict(kind=found[0]['kind'],key=found[0]['key'],query=name))
        if reply_mentions:
            item=reply_mentions[0]
            match=next((i for i,prior in enumerate(items)
                        if (prior['kind'],prior['key'])==(item['kind'],item['key'])),None)
            replacement=dict(kind=item['kind'],key=item['key'],query=text)
            if match is not None:items[match]=replacement
            elif len(items)<2:items.append(replacement)
            else:
                return dict(status='drug_clarification',
                    text='Bu ilacı önceki iki ilaçtan hangisinin yerine belirtiyorsunuz? '+UNKNOWN_INTERACTION,
                    sources=[],medicines=[],csv_records=[])
        elif len(context.get('pending',[]))==1:
            pending=context['pending'][0]
            target=mentions(pending['name'])
            if len(target)==1:
                for prior in items:
                    if (prior['kind'],prior['key'])==(target[0]['kind'],target[0]['key']):
                        prior['query']+=' '+text
        else:
            return dict(status='drug_clarification',
                text='Bu güç ve form hangi ilaca ait? İlacın tam adıyla birlikte yazar mısınız? '+UNKNOWN_INTERACTION,
                sources=[],medicines=[],csv_records=[])
        if items:text=' ve '.join(item['query'] for item in items)+' birlikte'
    explicit=[item['key'] for item in mentions(text) if item['kind']=='brand']
    previous=chat.get('drug_context',{}).get('last_brand')
    if len(explicit)==1 and previous and explicit[0]!=previous and not followup:
        # Only the medicine topic changes; symptom and safety questions live elsewhere.
        chat['drug_context']={}
    result=None
    normalized=normalize(text)
    permission_query=re.search(r'\b(?:icsem|alsam|kullansam)\s+(?:olur|uygun)\s+mu\b',normalized)
    found=mentions(text)
    if permission_query and len(found)==1 and found[0]['kind']=='brand' and not INTERACTION_QUERY.search(normalized):
        brand=found[0]['key']
        product,_=resolve(found[0],text)
        if product is None:
            reviewed=[p for p in knowledge()['products'] if p['brand']==brand]
            explanation='Bu marka için doğrulanmış etken madde bilgisi olmadan içerik varsaymayacağım.'
            refs=[]
            if reviewed:
                common=set.intersection(*({i[0] for i in p['ingredients']} for p in reviewed))
                if common:
                    names={key:name for p in reviewed for key,name,_ in p['ingredients']}
                    explanation='Doğrulanmış '+brand+' ürün kayıtlarında '+', '.join(names[key] for key in sorted(common))+' bulunuyor.'
                    if any({i[0] for i in p['ingredients']}!=common for p in reviewed):
                        explanation+=' Bazı varyantlar ek etken maddeler içeriyor.'
                    if len(common)==1:
                        overview=INGREDIENT_OVERVIEWS.get(next(iter(common)))
                        if overview:explanation+=' '+overview.split('. ',1)[0].rstrip('.')+'.'
                else:
                    explanation=brand+' ürünlerinin etken maddeleri varyanta göre değişebiliyor; ürünü varsaymayacağım.'
                refs=list({ref['id']:ref for p in reviewed for ref in p['sources']}.values())
            chat['drug_context']=dict(pending=[dict(name=brand,options=[])],last_ids=[],interaction=False)
            result=dict(status='drug_personal_advice',text=explanation+
                '\n\nÜrün ve doz netleşmeden kullanım onayı veremem; netleşse de kişisel uygunluğu doktorunuz veya eczacınız değerlendirmelidir. '
                'Kutudaki tam ürün adını, gücünü ve formunu yazar mısınız?',sources=refs,medicines=[])
        else:
            result=dict(status='drug_personal_advice',text=PERSONAL,sources=[],medicines=[])
    if result is None and not INTERACTION_QUERY.search(normalized):
        result=condition_answer(text,chat,knowledge(),found,normalize,compatible)
    if result is None:result=_answer(text,chat)
    if result is None:return None
    last_brand=explicit[-1] if explicit else previous
    if last_brand:chat.setdefault('drug_context',{})['last_brand']=last_brand
    names=explicit or ([last_brand] if last_brand else [])
    records=[record_status(brand) for brand in dict.fromkeys(names)]
    records=[row for row in records if row is not None]
    result['csv_records']=records
    if records and result['status'] not in {'drug_personal_advice','drug_interaction'}:
        if result['status']=='drug_information' and result['medicines']:
            result['text']+='\n\nMarka kataloğundaki satır, ürün için tek başına doğrulama değildir; bu ürünün bilgileri ayrıca kontrol edilmiş TİTCK belgelerine dayanır.'
        elif any('TASLAK' in status or 'DOGRULANMADI' in status for row in records for status in row['verification_statuses']):
            result['text']+='\nCSV kaydı taslak veya doğrulanmamış durumda. Eksik ürün kaynağı, yan etki ve doğrulama bilgilerini tahminle tamamlamıyorum.'
    return result
