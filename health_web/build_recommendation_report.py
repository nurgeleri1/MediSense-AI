"""Report conservative advice scope separately from the 102 symptom records."""
import json
from pathlib import Path
try:
    from .health_recommendations import knowledge, recommend
    from .medical_information import knowledge as legacy
    from .condition_catalog import catalog
    from .symptom_compatibility import knowledge as compatibility, canonical
    from .mapping_102 import NHS_KEYS
    from .app import create_app
except ImportError:
    from health_recommendations import knowledge, recommend
    from medical_information import knowledge as legacy
    from condition_catalog import catalog
    from symptom_compatibility import knowledge as compatibility, canonical
    from mapping_102 import NHS_KEYS
    from app import create_app

HERE=Path(__file__).resolve().parent

def main():
    data=knowledge();old=legacy();records=catalog()['conditions']
    conditions={r['disease']:r for r in compatibility()['rules']}
    inventory=[]
    for record in records:
        disease=record['disease'];own=[r for r in data['rules'] if disease in r['conditions']]
        care=[r for r in own if r['category'] in ('care','avoid')]
        existing=old['conditions'].get(NHS_KEYS.get(disease,disease),{})
        if care:status='new_conditional_or_symptom_care'
        elif existing.get('care'):status='existing_nhs_care'
        elif own or existing.get('doctor'):status='referral_only'
        else:status='no_verified_disease_specific_care'
        inventory.append(dict(disease=disease,display_name=record['display_name'],status=status,
            rule_ids=[r['id'] for r in own],sources=list({data['sources'][r['source']]['url'] for r in own}),
            note=record.get('scope_note') or 'Tanı varsayılmadan yalnız bildirilen belirtilere uygun kurallar seçilir.'))
    counts={s:sum(r['status']==s for r in inventory) for s in sorted({r['status'] for r in inventory})}
    (HERE/'health_recommendations_coverage.json').write_text(json.dumps(dict(
        checked_on='2026-10-19',inventory_reviewed=102,counts=counts,conditions=inventory,
        meaning='Inventory review and advice scope, not clinical validation or 102 self-care protocols'),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    examples={
      'throat_fever_fatigue':['Boğazım ağrıyor, ateşim var, halsizim.','Evet, öksürüyorum.','Öksürüğüm yok'],
      'headache_nausea':['Başım ağrıyor ve midem bulanıyor.','Emin değilim'],
      'abdominal_diarrhoea':['Karnım ağrıyor ve ishalim.','Emin değilim'],
      'eye':['Gözlerim kızarıyor ve kaşınıyor.','Evet, gözlerim sulanıyor.','Hayır, iki gözümde de aynı anda başladı.'],
      'cough_runny':['Öksürüyorum ve burnum akıyor.','Sıvı kısıtlamam var.'],
      'dizziness':['Başım dönüyor.','Başım dönmüyor, başım ağrıyor.'],
      'urinary':['İdrar yaparken yanıyor.','Ateşim var.'],
      'emergency':['Göğsüm ağrıyor ve nefesim daralıyor.'],
    }
    conversations=[]
    for name,inputs in examples.items():
        client=create_app().test_client();csrf=client.get('/api/bootstrap').json['csrf_token'];turns=[]
        for text in inputs:
            response=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':csrf})
            assert response.status_code==200,response.json
            value=response.json;msg=value['message']
            if msg['status'] in ('emergency','safety_clarification'):
                assert not any(msg['recommendations'][k] for k in ('care','avoid','doctor','warnings'))
            turns.append(dict(input=text,message=msg,observations=value['chat']['observations']))
        conversations.append(dict(scenario=name,turns=turns))
    (HERE/'migration_reports/advice_conversations.json').write_text(json.dumps(dict(
        purpose='Software behavior demonstrations, not clinical accuracy evidence',scenarios=conversations),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    validation=json.loads((HERE/'migration_reports/validation_102.json').read_text(encoding='utf-8'))
    lines=['# MediSense AI — Sohbete göre güncellenen sağlık tavsiyeleri', '',
      'Tarih: 19 Ekim 2026.', '',
      '## Sonuç ve sınırlar', '',
      f"102 hastalık kaydının mevcut açıklama/belirti/kapsam envanteri incelendi. **{len(data['rules'])} yeni kural**, **{len(data['sources'])} NHS kaynak sayfası** kullanıldı. Mevcut 9 NHS bakım kuralı, 5 başvuru kuralı ve hastalık kayıtları değiştirilmeden kullanılıyor; içerikler kopyalanarak ikinci bir bilgi tabanı oluşturulmadı.",
      '102 hastalığın tamamı için hastalığa özel evde bakım protokolü oluşturulmadı. Kaynak sayfalarının semptom bölümünün doğrulanmış olması bakım bölümünün doğrulandığı anlamına gelmez. Aşağıdaki eksik kayıtlar tamamlandı olarak işaretlenmedi. Buradaki testler yazılım davranış testidir; klinik doğruluk, kişisel tedavi veya klinisyen onayı değildir.',
      '', '## Kapsam sayıları', '',
      '| Durum | Hastalık kaydı |', '|---|---:|']
    titles={'new_conditional_or_symptom_care':'Yeni koşullu veya belirtiye bağlı bakım/kaçınma ilişkisi',
            'existing_nhs_care':'Mevcut NHS hastalık kaydında bakım bilgisi',
            'referral_only':'Başvuru bilgisi var; hastalığa özel evde bakım eklenmedi',
            'no_verified_disease_specific_care':'Hastalığa özel bakım bu aşamada doğrulanmadı'}
    for status,count in counts.items():lines.append(f'| {titles[status]} | {count} |')
    lines.extend(['', 'Belirtiye bağlı ortak öneriler, hastalığa özel kapsam sayısını artırmak için kullanılmadı. Örneğin baş dönmesi için güvenli davranış bilgisi bulunması, bütün nörolojik hastalıkların bakımının doğrulandığı anlamına gelmez.',
      '', '## Seçim ve güvenlik', '',
      '- Tavsiyeler her belirti/takip yanıtında birikmiş gözlemlerden yeniden seçilir; sıralamanın değişmesi gerekmez. Yeni olumlu belirtinin bakım önerisi, eski önerilerin uzunluk sınırında kaybolmaz.',
      '- Evet, hayır ve emin değilim ayrı tutulur. Bildirilmeyen belirtiler negatif sayılmaz. Olumsuz veya belirsiz bir belirti bakım kuralını etkinleştiremez; belirsiz engelleyici durumlar da ilgili öneriyi durdurur.',
      '- Genel belirti bakımına öncelik verilir. Adaya bağlı bel/sırt veya diş bakımı, ayrıca bildirilen ilgili belirti ve uygun koşullar gerektirir; aday ismi tek başına öneri üretmez. Hastalığa özgü içerik gerektiğinde koşulludur.',
      '- Acil veya güvenlik netleştirme durumlarında normal bakım/kaçınma/başvuru listeleri boş bırakılır; mevcut acil akış önceliklidir. İlaç mesajları mevcut ayrı akışında kalır; ilaç veya doz üretilmez.',
      '- Yutma güçlüğü/belirsizliği ve sıvı kısıtlamasında ağızdan sıvı/gıda önerileri durur. Gözde ağrı veya görme/ışık hassasiyeti belirsizliği sıradan göz bakımını engeller. Yeni başvuru bilgileri bu konuları ayrıca açıklar.',
      '- Kaynaklı uygun bakım yoksa eksiklik açıkça söylenir; rastgele ortak tavsiye ile alan doldurulmaz.',
      '- API mevcut alanlarını korur; `recommendations` ve `sections` ek alanları vardır. Düz metin yanıt tam kalır, arayüz önerileri aynı metni tekrarlamadan ayrı bölümlerde gösterir. CSS, HTML şablonu, renk ve yerleşim tasarımı değişmedi.',
      '', '## Kaynak incelemesi ve eklenmeyen içerikler', '',
      'Yeni kaynakların bakım/kaçınma ve yardım alma bölümleri açılarak incelendi; kontrol tarihi 2026-10-19 her kaynakta saklanır. Her etkin öneri kaynağını ve tarihini taşır. Mevcut NHS kurallarında özgün kontrol tarihi korunur.',
      'Ayrıca NHS burkulma, atopik egzama ve kabızlık sayfaları incelendi. Yaralanma süresi, yaş ve tanı bağlamını varsayan otomatik talimatlar eklenmedi; egzama için reçeteli tedavi veya ürün seçimi yapılmadı. Prostat için sıvı azaltma, mesane eğitimi ve tanıya bağlı müdahaleler otomatik önerilmedi; yalnız başvuru bilgisi eklendi. Gastrit için tanıyı varsayan tedavi üretilmedi. Kaynaklı hastalık açıklamaları ve mevcut NHS bakım kuralları korunuyor.',
      '', '| Kaynak | Kontrol | İncelenen bölümler |', '|---|---|---|'])
    for ref in data['sources'].values():lines.append(f"| [{ref['title']}]({ref['url']}) | {ref['checked_on']} | {', '.join(ref['sections'])} |")
    lines.extend(['', '## Eklenen öneriler', '', '| Kimlik | Tür | Öneri | Kaynak |', '|---|---|---|---|'])
    for rule in data['rules']:
        ref=data['sources'][rule['source']]
        lines.append(f"| {rule['id']} | {rule['category']} | {rule['text']} | [{ref['title']}]({ref['url']}) |")
    lines.extend(['', '## Aşama testleri', '', '| Aşama | Test | Başarısız / hata | Kayıt |','|---|---:|---:|---|'])
    for path in sorted((HERE/'migration_reports/expansion_102').glob('advice_stage*.json')):
        stage=json.loads(path.read_text(encoding='utf-8'))
        lines.append(f"| {stage['stage']} | {stage['tests']} | {stage['failures']} / {stage['errors']} | [JSON](migration_reports/expansion_102/{path.name}) |")
    lines.extend(['', 'İlk koşuda “başım dönmüyor” olumsuz çekiminin eksikliği bulundu; açık eşleştirme eklenip aynı test yeniden çalıştırıldı. İlk başarısız kayıt silinmedi. Aşama günlüklerindeki `verified: 102` alanı eski belirti bilgi tabanını ifade eder; 102 hastalık için bakım doğrulaması anlamına gelmez.', '',
      f"Son tam doğrulama: **{validation['unit_tests']} test; {validation['failures']} başarısız, {validation['errors']} hata**. Yerel gerçek HTTP: {validation['http']['scenarios']} senaryo / {validation['http']['user_turns']} tur. [Tam doğrulama](migration_reports/validation_102.json).",
      f"İstenen sekiz senaryonun çok turlu örnekleri: **{len(conversations)} senaryo / {sum(len(r['turns']) for r in conversations)} tur**. [Yanıtlar ve gözlemler](migration_reports/advice_conversations.json).",
      'DOM oluşturma regresyonu, önerinin iki kez gösterilmemesini, ayrı kaynak bağlantılarını ve acil çağrı bağlantısını denetler. Bu, gerçek tarayıcıda görsel ekran karşılaştırması değildir.',
      '', '## 102 kaydın bakım envanteri', '', '| Hastalık | Durum | Yeni ilişkili kurallar |','|---|---|---|'])
    for entry in inventory:lines.append(f"| {entry['display_name']} (`{entry['disease']}`) | {titles[entry['status']]} | {', '.join(entry['rule_ids']) or '—'} |")
    lines.extend(['', '## Hastalığa özel bakım eklenmeyen kayıtlar', '',
      'Aşağıdaki liste; yalnız başvuru bilgisi olanları ve bakım kaynağı bu aşamada doğrulanmayanları içerir. Bu kayıtların kaynaklı belirti bilgisi korunmuştur. İlgili belirtiler ayrıca biliniyorsa ortak belirti önerileri uygulanabilir; bu, bu hastalığa özel bakım sayılmaz.', ''])
    for entry in inventory:
        if entry['status'] in ('referral_only','no_verified_disease_specific_care'):
            lines.append('- '+entry['display_name']+' (`'+entry['disease']+'`): '+titles[entry['status']]+'. '+entry['note'])
    lines.extend(['', '## Değiştirilen ve eklenen dosyalar', '',
      '- Yeni: `health_recommendations.py`, `health_recommendations.json`, `health_recommendations_coverage.json`, `reviewed_advice_batches.py`.',
      '- Sohbet: `conversation.py`; küçük olumsuz çekim düzeltmesi: `turkish_nlp.py`.',
      '- Sunum: yalnız `static/app.js`; mevcut CSS ve şablon değişmedi.',
      '- Testler: `test_health_recommendations.py`, `test_recommendation_render.py`.',
      '- Bütünlük: `asset_integrity.py`, `test_medicines.py`, `validate_migration_102.py`, `migration_reports/recommendation_ui_changes.json`; eski manifestler değiştirilmeden önceki göz düzeltmesi ile yeni onaylı sunum değişikliğinin özet zinciri kontrol edilir.',
      '- Rapor: `build_recommendation_report.py`, `HEALTH_RECOMMENDATIONS_REPORT.md`, aşama ve sohbet kayıtları; README bağlantısı.',
      '', '## Korunanlar', '',
      'Logistic Regression yeniden eğitilmedi. 102 hastalık kataloğu, model dosyaları, veri setleri, NHS içerikleri, ilaç akışı ve eski arşivlere yazılmadı. Türkçe algılamanın yalnız açık “başım dönmüyor” olumsuz çekimi tamamlandı. Akıllı soru seçimi ve sohbet belleği korunuyor.',
      'Başlangıçta alınan özetler, NHS dosyaları/102 katalog/güvenlik kuralları ve CSS için otomatik testte kontrol ediliyor. Mevcut model/veri/arşiv bütünlük denetimi 79 dosyayı doğruluyor; statik JS değişikliği önceki manifestlere bağlı ayrı kayıtta açıklanıyor.',
      '', '## Çalıştırma', '', '```powershell', 'python -B health_web/validate_migration_102.py',
      'python -B health_web/build_recommendation_report.py', 'python -B health_web/app.py', '```', '',
      'Uygulama: http://127.0.0.1:5000. Çalışan Flask sürecini yeniden başlatın; tarayıcıda Ctrl+F5 kullanın.'])
    (HERE/'HEALTH_RECOMMENDATIONS_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(dict(new_rules=len(data['rules']),new_sources=len(data['sources']),inventory=counts,tests=validation['unit_tests'],scenarios=len(conversations)),ensure_ascii=False))

if __name__=='__main__':main()
