"""Source-backed purpose questions, separate from prescribing and diagnosis."""
from functools import lru_cache
from pathlib import Path
import json
import re

CONDITIONS={
    'panic_attack':(r'\bpanik at(?:ak|ag)\w*\b','panik atak'),
    'panic_disorder':(r'\bpanik bozuk\w*\b','panik bozukluğu'),
    'flu':(r'\bgri[pb]\w*\b','grip'),
    'cold':(r'\b(?:soguk alginli\w*|nezle\w*)\b','soğuk algınlığı'),
    'migraine':(r'\bmigren\w*\b','migren'),
    'sinusitis':(r'\bsinuzit\w*\b','sinüzit'),
}
RELATION=re.compile(r'\b(?:icin|iyi gelir|ise yarar|yarar mi|tedavi eder|gecirir mi|icsem|alsam)\b')
DOSE=re.compile(r'\b(?:kac\w*|doz\w*|ne kadar|gunde|saatte)\b')
PURPOSE=re.compile(r'\b(?:nedir|ne ise yarar|ne icin kullanilir|hakkinda bilgi|antibiyotik mi)\b')


@lru_cache(maxsize=1)
def knowledge():
    return json.loads(Path(__file__).with_name('drug_indications.json').read_text(encoding='utf-8'))


def respond(text,chat,catalog,found,normalize,compatible):
    normalized=normalize(text)
    if DOSE.search(normalized):return None
    if re.search(r'\b(?:yapar mi|neden olur|yan etki\w*)\b',normalized):return None
    context=chat.get('drug_context',{})
    if len(found)>1:return None
    explicit=found[0]['key'] if found and found[0]['kind']=='brand' else None
    if found and not explicit:return None
    brand=explicit or context.get('last_brand')
    if not brand:return None
    conditions=[key for key,(pattern,_) in CONDITIONS.items() if re.search(pattern,normalized)]
    if len(conditions)>1:
        if explicit or RELATION.search(normalized):
            return dict(status='drug_for_condition',text=brand+' için hangi hastalığı kastettiğinizi netleştirir misiniz? Kişisel kullanım veya doz önerisi veremem.',sources=[],medicines=[])
        return None
    condition=conditions[0] if conditions else None
    relation=bool(RELATION.search(normalized)) or bool(explicit and condition)
    if not condition and PURPOSE.search(normalized) and not re.search(r'\b(?:icsem|alsam)\b',normalized):
        relation=False
    if not explicit and not relation:return None
    if not relation and not (explicit and PURPOSE.search(normalized)):return None
    # A general description must never override a requested, unverified variant.
    products=[p for p in catalog['products'] if p['brand']==brand and compatible(text,p['name'])]
    scoped=bool(re.search(r'\d',normalized)) or any(word in normalized for word in
        ['plus','duo','hot','parol-k','parol k','sr ','odt','surup','sprey','jel','ampul','enjekt','tablet','nebul'])
    if scoped and not products:return None
    if scoped and not relation:return None
    if not condition and relation and not conditions:
        # Only reuse an explicit earlier relationship, never a model candidate.
        condition=context.get('last_condition') if not explicit or explicit==context.get('last_brand') else None
    data=knowledge()
    by_id={p['id']:p for p in catalog['products']}
    def references(ids,extra=()):
        if not all(key in by_id and by_id[key]['verification']=='official_documents_reviewed' for key in ids):return []
        refs=[ref for key in ids for ref in by_id[key]['sources']]
        refs.extend(data['sources'][key] for key in extra)
        return list({ref['id']:ref for ref in refs}.values())
    general=data['general'].get(brand)
    if not relation:
        if not general:return None
        refs=references(general['products'])
        if not refs:return None
        chat.setdefault('drug_context',{}).update(last_brand=brand,last_condition=None)
        return dict(status='drug_information',text=general['text']+
            '\n\nBu genel kullanım bilgisidir; belirli bir form veya doz seçmez. Ürüne özgü yan etkiler ve güvenlik için kutudaki tam ad önemlidir. Kişisel uygunluk için doktor veya eczacınıza danışın.',sources=refs,medicines=[])
    chat.setdefault('drug_context',{}).update(last_brand=brand,last_condition=condition)
    rule=next((r for r in data['relations'] if r['brand']==brand and condition in r['conditions']),None)
    if rule:
        refs=references(rule['products'],rule['sources'])
        if refs:
            return dict(status='drug_for_condition',text=rule['text']+
                        '\n\nBu bilgi sizde bu hastalık olduğunu göstermez. İlacı sizin kullanmanızın uygunluğuna veya dozuna burada karar veremem; doktor veya eczacınıza danışın.',sources=refs,medicines=[])
    if condition or re.search(r'\bicin\b',normalized):
        return dict(status='drug_for_condition',text=brand+
            ' için sorduğunuz hastalıkla ilgili doğrulanmış kullanım bilgisi kayıtlı değil. İşe yarayacağını veya yaramayacağını varsaymayacağım. Kişisel kullanım ve doz için doktor veya eczacınıza danışın.',sources=[],medicines=[])
    if general and references(general['products']):
        return dict(status='drug_for_condition',text=general['text']+
            '\n\nHangi yakınma veya hastalık için soruyorsunuz? İlacı sizin kullanmanızın uygunluğuna veya dozuna burada karar veremem; doktor veya eczacınıza danışın.',sources=references(general['products']),medicines=[])
    return None
