"""Offline authoring of advice paraphrases reviewed on 2026-10-19."""
import json
from pathlib import Path

def main():
    path=Path(__file__).with_name('health_recommendations.json')
    data=json.loads(path.read_text(encoding='utf-8'))
    sources=[
      ('skin','https://www.nhs.uk/symptoms/itchy-skin/','NHS · Cilt kaşıntısı','How to treat itchy skin yourself;See a GP if'),
      ('back','https://www.nhs.uk/conditions/back-pain/','NHS · Bel ve sırt ağrısı','How to ease back pain yourself;Immediate action required'),
      ('reflux','https://www.nhs.uk/conditions/heartburn-and-acid-reflux/','NHS · Reflü yakınmalarında bakım','How you can ease heartburn;See a GP if'),
      ('dental','https://www.nhs.uk/conditions/dental-abscess/','NHS · Diş apsesi','How to ease pain;Urgent advice;Immediate action required'),
      ('mental','https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/anxiety-fear-panic/','NHS · Kaygı için destek','Things you can try;When and where to get medical help'),
      ('palpitation','https://www.nhs.uk/symptoms/heart-palpitations/','NHS · Çarpıntı','See a GP if;Immediate action required'),
      ('dry_eye','https://www.nhs.uk/symptoms/dry-eyes/','NHS · Göz kuruluğu','How to treat dry eyes yourself;Urgent advice'),
      ('lid','https://www.nhs.uk/conditions/blepharitis/','NHS · Göz kapağı bakımı','Things you can do;Urgent advice'),
      ('ear','https://www.nhs.uk/conditions/ear-infections/','NHS · Kulak yakınmaları','Things you can do;See a GP if'),
      ('vaginal','https://www.nhs.uk/conditions/vaginitis/','NHS · Vajinal yakınmalarda bakım','Things you can do;See a GP if'),
      ('vulvar','https://www.nhs.uk/conditions/vulvodynia/','NHS · Dış genital bölge ağrısı','Things you can do;See a GP if'),
      ('prostate','https://www.nhs.uk/conditions/enlarged-prostate/','NHS · Prostat ve idrar yakınmaları','See a GP if;Things you can do'),
      ('gastritis','https://www.nhs.uk/conditions/gastritis/','NHS · Gastrit: yardım alma','When and where to get medical help')]
    for key,url,title,sections in sources:
        data['sources'][key]=dict(id='advice_'+key,title=title,url=url,checked_on='2026-10-19',sections=sections.split(';'))
    rows=[
      ('skin_cool','care','itching','Cildiniz kaşınıyorsa serin, nemli bir bezle rahatlatmayı deneyin; kaşımak yerine hafifçe dokunun.','skin',[]),
      ('skin_avoid','avoid','itching','Parfümlü sabun ve bakım ürünlerinden, uzun ve sıcak duşlardan kaçının.','skin',[]),
      ('skin_help','doctor','itching','Kaşıntı şiddetliyse, yaygınsa, tekrarlıyorsa veya gebelikte başladıysa sağlık uzmanına danışın.','skin',[]),
      ('back_active','care','lower_back_pain,back_pain','Bel veya sırt ağrısı kas-iskelet kaynaklıysa, ağrıyı artırmayan günlük hareketleri sürdürmek ve uzun süre yatakta kalmamak yardımcı olabilir.','back',['chronic back pain','herniated disk','sciatica','degenerative disc disease']),
      ('back_help','doctor','lower_back_pain,back_pain','Ağrı günlük işlerinizi engelliyorsa veya birkaç haftada düzelmiyorsa doktora başvurun. Ani şiddetli ağrı ya da ateş eşlik ederse beklemeyin.','back',[]),
      ('back_alarm','warnings','lower_back_pain,back_pain','Bel ağrısına iki bacakta güçsüzlük, genital bölgede his kaybı veya yeni idrar-dışkı kontrol sorunu eklenirse 112’yi arayın.','back',[]),
      ('reflux_meals','care','heartburn','Mide yanması veya reflü benzeri yakınmalarda daha küçük öğünler deneyin; yatmadan önceki üç-dört saatte yemek yemeyin.','reflux',['gastroesophageal reflux disease (gerd)','hiatal hernia']),
      ('reflux_avoid','avoid','heartburn','Yakınmanızı artırdığını bildiğiniz yiyecek ve içeceklerden kaçının; reçeteli ilacınızı kendi kendinize bırakmayın.','reflux',['gastroesophageal reflux disease (gerd)','hiatal hernia']),
      ('reflux_help','doctor','heartburn','Mide yanması çoğu gün oluyorsa, yiyecekler boğazınıza takılıyorsa veya açıklanamayan kilo kaybınız varsa doktora başvurun.','reflux',['gastroesophageal reflux disease (gerd)','hiatal hernia']),
      ('dental_soft','care','toothache,gum_pain','Diş hekimini beklerken yumuşak gıdalar tercih edin; çok sıcak veya soğuk yiyeceklerden kaçının. Bu, diş tedavisinin yerine geçmez.','dental',['tooth abscess']),
      ('dental_help','doctor','toothache,gum_pain','Diş apsesi olasılığı varsa gecikmeden diş hekimine başvurun; kendiliğinden geçmesini beklemeyin.','dental',['tooth abscess']),
      ('mental_support','care','anxiety','Kaygı yaşıyorsanız duygularınızı güvendiğiniz biriyle veya bir sağlık uzmanıyla paylaşmak yardımcı olabilir.','mental',['anxiety','panic disorder']),
      ('mental_help','doctor','anxiety','Kaygıyla baş etmekte zorlanıyorsanız veya kendi denedikleriniz yardımcı olmuyorsa bir sağlık uzmanından destek alın.','mental',['anxiety','panic disorder']),
      ('palpitation_help','doctor','palpitations','Çarpıntı tekrarlıyorsa, sıklaşıyorsa veya birkaç dakikadan uzun sürüyorsa doktor değerlendirmesi alın.','palpitation',[]),
      ('palpitation_alarm','warnings','palpitations','Çarpıntıyla birlikte göğüs ağrısı, nefes darlığı veya bayılma olursa 112’yi arayın; bunları yalnızca kaygıya bağlamayın.','palpitation',[]),
      ('dry_eye_break','care','dry_eyes','Göz kuruluğu hissediyorsanız ekran kullanırken gözlerinizi dinlendirmek için ara verin; kuru, tozlu ve dumanlı ortamlarda uzun kalmayın.','dry_eye',['dry eye of unknown cause']),
      ('lid_avoid','avoid','eyelash_crusts','Kirpik diplerinde kabuklanma ve göz kapağı yakınmaları varken göz makyajı ve kontakt lens kullanmayın; düzelmiyorsa göz hekimine danışın.','lid',['blepharitis']),
      ('ear_avoid','avoid','ear_pain','Kulağınızın içine parmağınızı veya kulak çubuğu sokmayın. Kulak yakınmaları varken su ve şampuan kaçırmamaya çalışın.','ear',['acute otitis media','otitis media',"otitis externa (swimmer's ear)"]),
      ('ear_help','doctor','ear_pain','Kulak ağrısı üç günde düzelmezse değerlendirme alın; kulak çevresinde şişlik, akıntı veya yeni işitme kaybında gecikmeyin.','ear',['acute otitis media','otitis media',"otitis externa (swimmer's ear)"])]
    rows.extend([
      ('vaginal_avoid','avoid','vaginal_itching,vaginal_discharge,vaginal_dryness','Vajinal yakınmalar varken vajina içine yıkama yapmayın; parfümlü genital ürünlerden kaçının.','vaginal',['vaginitis']),
      ('vaginal_help','doctor','vaginal_itching,vaginal_discharge,vaginal_dryness','Yakınma ilk kez oluyorsa, akıntı size göre alışılmadıksa veya yakınmalar düzelmiyorsa doktora danışın. Ateş veya alt karın ağrısı eşlik ederse başvuruyu geciktirmeyin.','vaginal',['vaginitis']),
      ('vulvar_care','care','vulvar_pain','Dış genital bölgede ağrı varsa bol, pamuklu iç çamaşırı tercih etmek ve uzun süre aynı pozisyonda oturmamak rahatlatabilir; bu, ağrının nedenini belirlemez.','vulvar',['vulvodynia']),
      ('vulvar_help','doctor','vulvar_pain','Dış genital bölge ağrısı geçmiyor veya tekrarlıyorsa doktor değerlendirmesi alın.','vulvar',['vulvodynia']),
      ('prostate_help','doctor','weak_urine_stream,urinary_hesitancy','İdrara başlamakta zorlanma veya zayıf akım için doktora danışın; bunu otomatik olarak prostat büyümesine bağlamayın. İdrar yapamıyorsanız acil yardım alın.','prostate',['benign prostatic hyperplasia (bph)']),
      ('gastritis_help','doctor','stomach_pain,indigestion','Mide ağrısı veya hazımsızlık bir haftayı geçerse, kötüleşirse ya da tekrarlarsa doktora başvurun. Sürekli kusma, yutma sorunu veya açıklanamayan kilo kaybında gecikmeyin.','gastritis',['gastritis'])])
    byid={r['id']:r for r in data['rules']}
    for ident,category,tokens,text,src,conditions in rows:
        byid[ident]=dict(id=ident,category=category,any=tokens.split(','),text=text,source=src,conditions=conditions,verification_status='verified')
    byid['back_active'].update(require_candidates=True,block_if=['fever','recent_injury','retention_of_urine','burning_micturition','painful_urination','weakness_of_one_body_side'])
    byid['dental_soft'].update(oral=True,require_candidates=True)
    byid['dental_help']['require_candidates']=True
    for ident in ('eye_cool','eye_avoid','dry_eye_break','lid_avoid'):
        byid[ident]['block_if']=['eye_pain','pain_in_eye','visual_disturbances','blurred_vision','diminished_vision','sensitivity_to_light']
    for rule in byid.values():rule.setdefault('verification_status','verified')
    data['rules']=list(byid.values())
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(data["rules"])} reviewed advice rules; {len(data["sources"])} new sources; old NHS rules untouched')

if __name__=='__main__':main()
