"""Apply manually reviewed summaries; never derive medical claims from CSV/indexes.

The immutable before snapshot protects the original 28 products. Downloading and
this utility are separate from reading/reviewing the saved KT/KUB documents.
"""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
SOURCES=HERE/'drug_sources'
EXPANSION=SOURCES/'expansion_20261019'
DATE='2026-10-26'
VERIFIED='URUN_KT_KUB_DOGRULANDI'


def profile(name,brand,form,ingredients,purpose,effects,warnings):
    return dict(name=name,brand=brand,form=form,ingredients=ingredients,
                purpose=purpose,effects=effects,warnings=warnings)


# Editorial summaries of the exact, locally saved official documents, reviewed
# on DATE. Strengths identify a product; they are not administration schedules.
NEW={
 'calpol_1':profile('Calpol 120 mg/5 ml süspansiyon','Calpol','süspansiyon',
    [['parasetamol','Parasetamol','120 mg/5 ml']],
    'Çocuklarda hafif ve orta şiddette ağrı ve ateş belirtilerini gidermek için kullanılan parasetamol içerir.',
    'Yaygın bildirilen etkiler arasında baş ağrısı, baş dönmesi, uyku hali, bulantı, kusma, ishal ve karın ağrısı bulunur.',
    'Başka parasetamol içeren ürünlerle birleştirilmesi karaciğer hasarına yol açabilir. Şiddetli karaciğer veya böbrek yetmezliğinde kullanılmaz. Çocuğun yaşına ve kilosuna uygun ürün seçimini ve kullanımını doktor veya eczacı değerlendirmelidir.'),
 'vermidon_20261026_genveon':profile('Vermidon 500 mg/30 mg tablet','Vermidon','tablet',
    [['parasetamol','Parasetamol','500 mg/tablet'],['kafein','Kafein','30 mg/tablet']],
    'Hafif ve orta şiddette baş ağrısı, migren ağrısı, adet ağrısı ve kas-iskelet ağrısı gibi ağrılar ile ateşi gidermek için kullanılır. Bu kayıt Genveon üretim yerinin KT/KÜB belgelerine dayanır.',
    'Yaygın olarak baş ağrısı, baş dönmesi, uyku hali, bulantı, kusma, hazımsızlık, karın ağrısı ve kabızlık bildirilmiştir. Çarpıntı ve uykusuzluğun sıklığı bilinmiyor.',
    'Başka parasetamol içeren ürünlerle birlikte kullanım karaciğer hasarı riski taşır. Şiddetli karaciğer veya böbrek yetmezliği, hipertansiyon ve kalp ritim bozukluğunda kullanılmaz. Antidepresanlar, sakinleştiriciler ve diğer ilaçlarla ilgili kısıtlamalar için doktor veya eczacı değerlendirmesi gerekir.'),
 'dolorex_0':profile('Dolorex 50 mg kaplı tablet','Dolorex','kaplı tablet',
    [['diklofenak','Diklofenak potasyum','50 mg/tablet']],
    'Steroid olmayan iltihap giderici bir ağrı kesicidir. Kas-iskelet ağrıları, ameliyat veya travma sonrası ağrı, diş ağrısı, adet ağrısı ve belirli iltihaplı eklem hastalıklarında kullanılır.',
    'Yaygın olarak baş ağrısı, baş dönmesi, bulantı, kusma, ishal, hazımsızlık, karın ağrısı, gaz ve döküntü bildirilmiştir.',
    'Ülser ve mide-bağırsak kanaması ile kalp-damar olayları riski vardır. Aktif veya tekrarlayan ülser, belirli kalp-damar hastalıkları ve gebeliğin son döneminde kullanılmaz. Başka NSAİİ ağrı kesicilerle birleştirilmeden önce sağlık uzmanına danışılmalıdır.'),
 'brufen_1':profile('Brufen 400 mg film tablet','Brufen','film tablet',
    [['ibuprofen','İbuprofen','400 mg/tablet']],
    'Steroid olmayan iltihap giderici bir ağrı kesicidir. Hafif-orta şiddette ağrı, adet ağrısı, akut kas-iskelet ağrıları ve belirli iltihaplı eklem hastalıklarında kullanılır.',
    'Yaygın olarak baş ağrısı, baş dönmesi, mide ağrısı, hazımsızlık, ishal, bulantı, kusma, gaz, kabızlık, döküntü ve yorgunluk bildirilmiştir.',
    'Mide-bağırsak kanaması, ülser ve kalp-damar olayları gibi ciddi riskleri vardır. Ülser veya kanama öyküsü, ciddi böbrek, karaciğer veya kalp yetmezliği ve NSAİİ alerjisinde uygun olmayabilir. Kanlı kusma veya siyah dışkıda acil tıbbi değerlendirme gerekir.'),
 'klamoks_2':profile('Klamoks 500 mg/125 mg film tablet','Klamoks','film tablet',
    [['amoksisilin','Amoksisilin','500 mg/tablet'],['klavulanik_asit','Klavulanik asit','125 mg/tablet']],
    'Duyarlı bakterilerin neden olduğu belirli sinüs, orta kulak, solunum yolu, idrar yolu, deri ve diş enfeksiyonlarında kullanılan bir antibiyotiktir. Soğuk algınlığı gibi viral enfeksiyonları tedavi etmez.',
    'Erişkinlerde ishal çok yaygın; bulantı, kusma ve ağız veya genital bölgede mantar enfeksiyonu yaygın bildirilmiştir.',
    'Penisilin alerjisinde ve daha önce amoksisilin/klavulanik aside bağlı sarılık veya karaciğer bozukluğu geliştiyse kullanılmaz. Nefes darlığı ve yüz-boğaz şişmesinde acil yardım, şiddetli veya kanlı ishalde hızlı tıbbi değerlendirme gerekir. Antibiyotik seçimi hekim tarafından yapılır.'),
 'amoklavin_2':profile('Amoklavin 875 mg/125 mg film tablet','Amoklavin','film tablet',
    [['amoksisilin','Amoksisilin','875 mg/tablet'],['klavulanik_asit','Klavulanik asit','125 mg/tablet']],
    'Duyarlı bakterilerin neden olduğu belirli solunum yolu, idrar yolu, deri, diş ve diğer bakteriyel enfeksiyonlarda kullanılan bir antibiyotiktir. Viral soğuk algınlığını tedavi etmez.',
    'Erişkinlerde ishal çok yaygın; bulantı, kusma ve ağız veya genital bölgede mantar enfeksiyonu yaygın bildirilmiştir.',
    'Penisilin alerjisinde ve daha önce amoksisilin/klavulanik aside bağlı sarılık veya karaciğer bozukluğu geliştiyse kullanılmaz. Ciddi alerjik belirtilerde acil yardım, şiddetli veya kanlı ishalde tıbbi değerlendirme gerekir. Farklı güçteki antibiyotik ürünleri birbirinin yerine varsayılmamalıdır.'),
 'cipro_6':profile('Cipro 500 mg film kaplı tablet','Cipro','film kaplı tablet',
    [['siprofloksasin','Siprofloksasin','500 mg/tablet']],
    'Florokinolon grubu bir antibiyotiktir; duyarlı bakterilerin neden olduğu belirli enfeksiyonlarda kullanılır. Ciddi yan etki riskleri nedeniyle bazı enfeksiyonlarda ancak alternatifler uygun değilse hekim tarafından değerlendirilir. Viral enfeksiyonlara etkili değildir.',
    'Yaygın olarak bulantı ve ishal bildirilmiştir. Çocuklarda eklem ağrısı ve eklemlerde iltihaplanma da yaygın bildirilen etkiler arasındadır.',
    'Tendon iltihabı veya yırtılması, sinir hasarı ve merkezi sinir sistemi etkileri dahil uzun süren, engelleyici ve geri dönüşsüz olabilen ciddi yan etkiler oluşabilir. Tizanidin ile birlikte kullanılmaz. Kinolon alerjisinde kullanılmaz; tendon ağrısı, uyuşma veya yeni sinir sistemi belirtilerinde derhal sağlık uzmanına başvurulmalıdır.'),
 'flagyl_1':profile('Flagyl 500 mg film kaplı tablet','Flagyl','film kaplı tablet',
    [['metronidazol','Metronidazol','500 mg/tablet']],
    'Belirli parazitlerin ve oksijensiz ortamda çoğalan duyarlı bakterilerin neden olduğu enfeksiyonlarda kullanılır. Amip, giardia, trikomonas ve belirli anaerobik bakteriyel enfeksiyonlar kullanım alanları arasındadır.',
    'Mide ağrısı, bulantı, kusma ve ishal bildirilmiştir; bu etkilerin sıklığı bilinmiyor. Doğrulanmış yaygın yan etki sınıflaması bu özette sunulmuyor.',
    'İmidazol alerjisinde ve gebeliğin ilk üç ayında kullanılmaz. Alkol ve bazı ilaçlarla önemli etkileşimleri vardır; birlikte kullanım sağlık uzmanıyla kontrol edilmelidir. Yeni uyuşma, nöbet, ciddi döküntü veya sarılıkta hızlı tıbbi değerlendirme gerekir.'),
 'monodoks_0':profile('Monodoks 100 mg kapsül','Monodoks','kapsül',
    [['doksisiklin','Doksisiklin','100 mg/kapsül']],
    'Tetrasiklin grubu bir antibiyotiktir; duyarlı bakterilerin neden olduğu belirli solunum yolu, ürogenital sistem ve diğer enfeksiyonlarda kullanılır. Antibiyotik seçimini hekim yapar.',
    'Bulantı, kusma, ishal ve karın ağrısı bildirilmiştir; bu etkilerin sıklığı bilinmiyor. Yemek borusu iltihabı ve ülseri seyrek bildirilmiştir.',
    'Gebelikte, emzirirken ve ciddi karaciğer yetmezliğinde kullanılmaz. Çocuklarda yaşa ve endikasyona özgü önemli kısıtlamaları vardır. Güneşe hassasiyet ve yemek borusunda tahriş yapabilir. Diğer ilaçlar ve mineral içeren ürünlerle birlikte kullanım eczacı veya doktor tarafından kontrol edilmelidir.'),
 'pantpas_1':profile('Pantpas 40 mg enterik kaplı tablet','Pantpas','enterik kaplı tablet',
    [['pantoprazol','Pantoprazol','40 mg/tablet']],
    'Mide asidini azaltan proton pompası inhibitörüdür. Reflü hastalığı, mide ve onikiparmak bağırsağı ülseri ve bazı aşırı asit salgılanması durumlarında kullanılır. Helicobacter pylori tedavisinde uygun antibiyotiklerle birlikte hekim tarafından değerlendirilir.',
    'Baş ağrısı, baş dönmesi, ishal, bulantı, kusma ve karın rahatsızlığı bildirilmiştir. Bu özette sıklık sınıflaması verilmemiştir.',
    'Pantoprazol veya benzimidazol alerjisinde kullanılmaz. Ağır karaciğer hastalığında ve uzun süreli kullanımda izlem gerekir. Açıklanamayan kilo kaybı, yutma güçlüğü, kanlı kusma veya siyah dışkı gibi belirtiler ilaçla geçiştirilmemeli, tıbben değerlendirilmelidir.'),
 'telfast_0':profile('Telfast 120 mg film tablet','Telfast','film tablet',
    [['feksofenadin','Feksofenadin hidroklorür','120 mg/tablet']],
    'Mevsimsel alerjik nezlede hapşırma, burun akıntısı, burun-damak-boğaz kaşıntısı, göz sulanması ve kızarıklığı gibi belirtilerin giderilmesinde kullanılan antihistaminiktir.',
    'Baş ağrısı, uyuşukluk, baş dönmesi ve bulantı bildirilmiştir. Kaynak belgedeki sıklık etiketleri ve yüzdeleri tutarsız olduğundan bu özette yaygınlık sınıfı verilmemiştir.',
    'Bileşenlerine alerjide kullanılmaz. Yüz veya boğazda şişme ve nefes darlığı gibi ciddi alerjik belirtilerde acil tıbbi yardım gerekir. Alüminyum veya magnezyum içeren antasitler ve diğer ilaçlarla birlikte kullanım eczacı veya doktorla kontrol edilmelidir.'),
 'pulmicort_1':profile('Pulmicort Turbuhaler 200 mikrogram/doz inhalasyon tozu','Pulmicort','inhalasyon için toz',
    [['budesonid','Budesonid','200 mikrogram/doz']],
    'Astımın düzenli kontrolünde solunum yollarındaki iltihabı azaltmak için kullanılan inhale kortikosteroiddir. Akut astım atağını hızla gidermek için kullanılan kurtarıcı ilaç değildir.',
    'Ağız-boğazda mantar enfeksiyonu, öksürük, ses boğuklaşması ve boğaz tahrişi yaygın bildirilmiştir. KOAH hastalarında zatürre de yaygın bildirilmiştir.',
    'Kullanımdan sonra ağzın suyla çalkalanması ağızda mantar riskini azaltabilir. Tüberküloz ve solunum yolu enfeksiyonlarında özel değerlendirme gerekir. Nefes almanın kötüleşmesi veya rahatlatıcı inhalere daha sık ihtiyaç olması hızlı tıbbi değerlendirme gerektirir. Doz değişimini doktor değerlendirmelidir.'),
 'singulair_2':profile('Singulair 10 mg film kaplı tablet','Singulair','film kaplı tablet',
    [['montelukast','Montelukast','10 mg/tablet']],
    'Bu ürün 15 yaş ve üzerindekilerde persistan astımın kontrolünde ve mevsimsel veya yıl boyu süren alerjik nezle belirtilerinin giderilmesinde kullanılır. Akut astım atağını tedavi etmek için kullanılmaz.',
    'Klinik çalışmalarda baş ağrısı ve karın ağrısı yaygın bildirilmiştir.',
    'Diğer astım ilaçlarının yerine kendiliğinden geçirilmemelidir. Davranış ve ruh hali değişiklikleri, depresyon ve intihar eğilimi dahil nöropsikiyatrik etkiler bildirilmiştir; bu tür değişikliklerde doktorla derhal iletişime geçilmelidir. Astımın kötüleşmesi tıbbi değerlendirme gerektirir.'),
 'glifor_4':profile('Glifor 1000 mg film tablet','Glifor','film tablet',
    [['metformin','Metformin hidroklorür','1000 mg/tablet']],
    'Diyet ve egzersizin tek başına yeterli olmadığı tip 2 diyabette kan şekeri kontrolü için kullanılır. Bu kayıt yalnız metformin içeren standart film tablete aittir; Plus veya SR ürünleri kapsamaz.',
    'Bulantı, kusma, ishal, karın ağrısı ve iştah kaybı çok yaygın bildirilmiştir. Tat bozukluğu, baş dönmesi ve baş ağrısı yaygın bildirilen etkiler arasındadır.',
    'Şiddetli böbrek yetmezliği, metabolik asidoz ve belirli ciddi akut hastalıklarda kullanılmaz. Çok seyrek fakat ciddi laktik asidoz riski vardır. Susuz kalma, ciddi enfeksiyon, kontrastlı inceleme ve ameliyat öncesinde sağlık uzmanı değerlendirmesi gerekir. Alkol riski artırabilir.'),
 'norvasc_4':profile('Norvasc 5 mg tablet','Norvasc','tablet',
    [['amlodipin','Amlodipin','5 mg/tablet']],
    'Yüksek tansiyon ve belirli anjina türlerinin tedavisinde kullanılan kalsiyum kanal blokeridir. Bu kayıt yalnız amlodipin içeren ürüne aittir; Norvasc Duo farklı içeriklidir.',
    'Yaygın olarak uyku hali, baş dönmesi, baş ağrısı, çarpıntı, yüzde kızarma, bulantı, karın ağrısı ve ayak bileği şişmesi bildirilmiştir.',
    'Şiddetli tansiyon düşüklüğü, şok ve belirli ciddi kalp hastalıklarında kullanılmaz. Hipertansif kriz veya yeni başlayan göğüs ağrısı için kendi kendine kullanılacak bir acil tedavi değildir. Diğer tansiyon ilaçları ve kalp hastalıkları doktor tarafından değerlendirilmelidir.'),
}


def main():
    before=json.loads((HERE/'migration_reports/medicine_expansion_before.json').read_text(encoding='utf-8'))
    old_profiles=json.loads(before['drug_profiles.json']['content'])
    old_manifest=json.loads(before['drug_sources/manifest.json']['content'])
    original=json.loads(before['drug_knowledge.json']['content'])
    checks={r['id']:r for r in json.loads((EXPANSION/'recheck_20261026.json').read_text(encoding='utf-8'))}
    accepted=[]
    for item in json.loads((EXPANSION/'manifest.json').read_text(encoding='utf-8')):
        if item['id'] not in NEW:continue
        check=checks[item['id']]
        assert check['current_registry_match'] and all(d.get('unchanged') and d.get('current_link_match') for d in check['documents'])
        item['checked_on']=DATE
        item['index_file']='expansion_20261019/refresh_20261026/'+item['id'].split('_')[0].upper()+'.json'
        accepted.append(item)
    accepted.append(json.loads((EXPANSION/'vermidon_current_manifest.json').read_text(encoding='utf-8')))
    assert set(NEW)=={item['id'] for item in accepted}
    for item in accepted:
        for doc in item['documents']:
            assert hashlib.sha256((SOURCES/doc['file']).read_bytes()).hexdigest()==doc['sha256']
    (HERE/'drug_profiles.json').write_text(json.dumps(dict(old_profiles,**NEW),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (SOURCES/'manifest.json').write_text(json.dumps(old_manifest+accepted,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    try:
        from .build_drug_knowledge import build
    except ImportError:
        from build_drug_knowledge import build
    build()
    current=json.loads((HERE/'drug_knowledge.json').read_text(encoding='utf-8'))
    by_id={p['id']:p for p in current['products']}
    assert all(by_id[p['id']]==p for p in original['products'])
    assert all(current['families'][brand]==variants for brand,variants in original['families'].items())
    rows=list(csv.DictReader(io.StringIO(before['data/medicines.csv']['content'])))
    for row in rows:
        product=next((p for p in current['products'] if p['brand'].casefold()==row['brand_name'].casefold()),None)
        if product:
            row.update(product_variant=product['name'],
                active_ingredient=', '.join(name+' '+strength for _,name,strength in product['ingredients']),
                usage=product['purpose'],side_effects=product['effects'],warnings=product['warnings'],
                source_url=next(s['url'] for s in product['sources'] if s['id'].endswith('_kt')),
                verified_date=product['checked_on'],verification_status=VERIFIED,
                notes='Yalnız belirtilen ürün ve form doğrulanmıştır; aynı markanın diğer varyantlarını kapsamaz. Klinik bilgiler ayrıca drug_knowledge.json ile kontrol edilir.')
        else:
            reason=('Güncel resmî KT/KÜB dizininde bu marka için ürün bulunamadı.' if row['brand_name']=='Xyzal' else
                    'Dizinde yalnız enjeksiyon formları bulundu. İncelenen 250 mg IM/IV KÜB yan etki bölümünde sefuroksim aksetile atıf bulunduğundan ürün-form tutarlılığı doğrulanamadı.')
            row['notes']=DATE+': '+reason+' Taslak bilgiler klinik yanıtlarda kullanılmaz.'
    for path in [HERE/'data/medicines.csv',HERE/'medicines.csv']:
        with path.open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    try:
        from .medicine_catalog import candidates,audit
    except ImportError:
        from medicine_catalog import candidates,audit
    candidates.cache_clear()
    (HERE/'medicine_catalog_audit.json').write_text(json.dumps(audit(),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    changes={}
    for relative in ['drug_knowledge.json','data/medicines.csv']:
        content=(HERE/relative).read_bytes()
        changes['health_web/'+relative]=dict(before_sha256=before[relative]['sha256'],
            sha256=hashlib.sha256(content).hexdigest(),bytes=len(content))
    (HERE/'migration_reports/medicine_data_changes.json').write_text(json.dumps(changes,indent=2)+'\n',encoding='utf-8')
    print('Preserved:',len(original['products']),'added:',len(NEW),'total:',len(current['products']))


def report():
    data=json.loads((HERE/'drug_knowledge.json').read_text(encoding='utf-8'))
    validation=json.loads((HERE/'migration_reports/validation_102.json').read_text(encoding='utf-8'))
    manifest=json.loads((SOURCES/'manifest.json').read_text(encoding='utf-8'))
    lines=[
        '# MediSense AI — ilaç bilgi sistemi tamamlama raporu',
        '', 'Kontrol tarihi: **26 Ekim 2026**.', '',
        'İncelenen 17 eksik markanın **15’i için birer kesin ürün varyantı doğrulandı**. '
        'Xyzal ve Zinnat taslak bırakıldı. Mevcut 28 ürünün tüm alanları, kaynakları, '
        'kontrol tarihleri ve marka-varyant listeleri aynen korundu. '
        'Sonuç: **43 ürün, 39 marka ailesi**. CSV’deki 35 marka korunuyor; '
        '**33 satır belirli bir doğrulanmış ürünle eşleşiyor, 2 satır taslak**. '
        'Bir markanın tek ürününün doğrulanması diğer dozlarını, formlarını veya bileşimlerini doğrulamaz.',
        '', '## Kaynak incelemesi', '',
        '[Resmî TİTCK KT/KÜB dizini](https://www.titck.gov.tr/kubkt) sorgulandı. '
        '17 markanın güncel dizin yanıtları yerelde saklandı. Eklenen 15 ürünün '
        '30 resmî PDF belgesi ürün kimliği, bileşim, form, endikasyon, uyarı ve '
        'istenmeyen etkiler açısından incelendi. Dosya SHA-256 değerleri, belge onay '
        'tarihleri ve kaynak URL’leri manifestte kayıtlıdır. Onay tarihi ile bu '
        'çalışmadaki kontrol tarihi birbirinden ayrıdır. Eski 28 ürün için yeni '
        'inceleme yapılmış gibi tarih değiştirilmedi.', '',
        '14 ürünün önceki indirmeleri güncel dizin bağlantıları ve yeniden indirilen '
        'belgelerin hash değerleriyle karşılaştırıldı. Vermidon’un 21/10/2026 tarihli '
        'yeni belgeleri ayrıca indirildi ve incelendi; eski belgeler güncel sayılmadı.', '',
        '| Eklenen kesin ürün | Etken madde ve ürün gücü | Kontrol | Resmî belgeler |',
        '| --- | --- | --- | --- |',
    ]
    by_id={p['id']:p for p in data['products']}
    for item in manifest[28:]:
        p=by_id[item['id']]
        composition='; '.join(name+' '+strength for _,name,strength in p['ingredients'])
        links=' · '.join('['+d['kind']+']('+d['url'].replace(' ','%20')+')' for d in item['documents'])
        lines.append('| '+p['name']+' | '+composition+' | '+p['checked_on']+' | '+links+' |')
    lines += [
        '', '## Taslak kalanlar ve sınırlamalar', '',
        '- **Xyzal:** Resmî dizinin bu marka sorgusu sıfır kayıt döndürdü. '
        'Bu, ürünün bulunmadığı veya ruhsat durumuna ilişkin bir hüküm değildir; '
        'bu çalışmada resmî ürün belgesi doğrulanamadı. CSV’deki taslak klinik '
        'metinler kullanıcı yanıtlarında kullanılmaz.',
        '- **Zinnat:** Dizin yalnız 250 mg IM/IV ve 1,5 g IV enjeksiyon formlarını '
        'döndürdü. İncelenen 250 mg IM/IV belgesinin bileşimi sefuroksim sodyum '
        'iken 4.8 bölümünde sefuroksim aksetile atıf var. Bu ürün-form tutarlılığı '
        'çözülemediği için kayıt doğrulanmış bilgi tabanına alınmadı. Oral ürün '
        'bilgisi enjeksiyon ürününden türetilmedi.',
        '- **Telfast:** Yan etkiler belgede kayıtlı. Ancak sıklık etiketleri ve '
        'yüzdeler tutarsız olduğundan yaygınlık sınıfı sunulmadı.',
        '- **Flagyl ve Monodoks:** Kaynakta sıklığı bilinmeyen sindirim sistemi '
        'etkileri “yaygın” olarak yeniden etiketlenmedi.',
        '- **Pantpas:** Doğrulanan yan etkiler sunulur; bu özet sıklık sınıfı '
        'iddiası içermez.',
        '- Diğer güçler/formlar ve kombinasyon ürünleri yalnız kimlik veya '
        'açıklama isteme amacıyla dizinde bulunabilir; klinik olarak doğrulanmış '
        'ürünün yerine kullanılmaz. Eksik etkileşim kaydı güvenli kullanım anlamına gelmez.',
        '', '## Uygulama değişiklikleri', '',
        '- CSV ile JSON tam ürün adı, etken madde/güç, kullanım alanı, yan etki, '
        'uyarı, kaynak ve kontrol tarihi üzerinden eşleştirildi. İki CSV kopyası '
        'eşitlendi. CSV’nin kendi doğrulama etiketi tek başına güvenilir kabul edilmez.',
        '- Cipro aramasındaki Cipronatin gibi farklı markalar Cipro ailesine '
        'alınmadı. Kısa dizin adında formu eksik olan kayıt, yalnız kendi '
        'incelenmiş ürün belgesiyle tamamlandı.',
        '- Yeni etken madde adları ilaç akışına eklendi. İnhaler etiketindeki '
        '“200 mikrogram/doz” bir ürün gücü olarak işlenir; kişisel doz sorusu '
        'sayılmaz. “Dozu ne kadar olmalı?” gibi sorular reddedilmeye devam eder.',
        '- İlaç soruları hastalık modelini çalıştırmaz. Kişisel reçete, başlama, '
        'bırakma veya doz planı üretilmez. Etkileşim tabanı kapsamlı hale '
        'getirilmiş gibi gösterilmez; mevcut 6 kural korunur.',
        '', '## Değiştirilen ve eklenen dosyalar', '',
        '- `health_web/data/medicines.csv`, `health_web/medicines.csv`: 35 marka '
        'korunarak doğrulanmış kesin ürünlerle senkronizasyon.',
        '- `health_web/drug_profiles.json`, `health_web/drug_knowledge.json`, '
        '`health_web/drug_sources/manifest.json`: 15 ürün ve belge kökeni eklendi.',
        '- `health_web/medicine_catalog.py`, `health_web/medicine_catalog_audit.json`: '
        'CSV–ürün tutarlılığı ve doğrulama durumu.',
        '- `health_web/medicines.py`, `health_web/build_drug_knowledge.py`: '
        'yeni etken maddeler, ürün birimi ve kesin marka/form eşleştirmesi.',
        '- `health_web/expand_medicine_sources.py`, '
        '`health_web/complete_medicine_expansion.py`: çalıştırıldığında kaynak '
        'indiren veya gözden geçirilmiş özetleri uygulayan bakım araçları; '
        'Flask isteklerinde çalıştırılmaz.',
        '- `health_web/test_medicine_expansion.py`, `health_web/test_medicines.py`, '
        '`health_web/test_medicine_csv_flow.py`: yeni kapsam ve güvenlik testleri.',
        '- `health_web/validate_migration_102.py`: yalnız izin verilen iki ilaç '
        'veri dosyasının değişikliğini ayrı izleyen bütünlük kontrolü.',
        '- `health_web/drug_sources/expansion_20261019/`: ham dizin sonuçları, '
        'PDF/metin kopyaları ve 26 Ekim yeniden kontrol kanıtları. Bu klasörde '
        'indirilmiş olması bir belgenin doğrulandığı anlamına gelmez; klinik '
        'kapsamı ana manifest ve `drug_knowledge.json` belirler.',
        '- `health_web/migration_reports/medicine_expansion_before.json`, '
        '`medicine_data_changes.json`, `medicine_expansion_http.json`: önceki '
        '28 kaydın karşılaştırma tabanı, açık değişiklik listesi ve HTTP kanıtı. '
        'Mevcut doğrulama çıktıları da yenilendi.',
        '', '## Test sonuçları', '',
        '1. İlaç odaklı kontroller: **59 test başarılı** (48 mevcut/güncellenen + '
        '11 yeni test). Ürün döngülerinde 43 ürünün tamamı kontrol edildi.',
        f"2. Tam proje doğrulaması: **{validation['unit_tests']} test; "
        f"{validation['failures']} hata, {validation['errors']} çalıştırma hatası**.",
        '3. Yeni gerçek Flask HTTP senaryosu: aynı çerez/CSRF oturumunda '
        '“Calpol nedir?” → “120 mg/5 ml süspansiyon” → “Yan etkileri nelerdir?”; '
        'üç yanıt da HTTP 200, formdan sonra doğru ürün ve iki resmî kaynak, '
        'hastalık modeli çağrısı sıfır.',
        f"4. Mevcut gerçek HTTP doğrulaması: **{validation['http']['scenarios']} "
        f"senaryo, {validation['http']['user_turns']} kullanıcı turu**; ayrıca gerçek "
        'Chrome form/fetch/oturum testi başarılı.',
        f"5. Bütünlük kontrolü: **{validation['integrity']['total_verified_files']} "
        'korunan/arşivlenmiş dosya doğrulandı**. Yalnız bu görevde izin verilen '
        'iki ilaç veri dosyası ayrı değişiklik kaydıyla kontrol edildi; önceki '
        'arayüz değişikliklerinin kayıt zinciri korundu.',
        '6. Orijinal 28 ürünün tüm JSON alanları, profilleri, belge manifestleri '
        've marka-varyant listeleri bire bir karşılaştırıldı. Logistic Regression '
        'modeli, eğitim veri setleri, 102 hastalık bilgisi, NHS/güvenlik akışı, '
        'Flask API sözleşmesi, arayüz ve eski arşivler değiştirilmedi.',
        '', 'Testler yazılım yönlendirmesini, veri tutarlılığını ve belge '
        'kökenini doğrular; klinik etkinlik veya hasta özelinde uygunluk testi değildir.', '',
        'Çalıştırma: `python -B health_web/validate_migration_102.py`. '
        'Ayrıntılar: `migration_reports/test_results_102.txt`, '
        '`validation_102.json`, `medicine_expansion_http.json` ve '
        '`followup_browser.json`. Açık Flask süreci varsa yeni bilgi tabanının '
        'önbelleğe yüklenmesi için yeniden başlatılmalıdır.', '',
    ]
    (HERE/'MEDICINE_EXPANSION_REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    print('Report: health_web/MEDICINE_EXPANSION_REPORT.md')


if __name__=='__main__':
    if '--report' in sys.argv:report()
    else:main()
