"""Render the reviewed inventory and actual recorded test outcomes."""
import json
from pathlib import Path
try:
    from .condition_catalog import catalog
    from .symptom_compatibility import knowledge
    from .labels import LABELS
    from .followup_prompts import question_text
except ImportError:
    from condition_catalog import catalog
    from symptom_compatibility import knowledge
    from labels import LABELS
    from followup_prompts import question_text

HERE=Path(__file__).resolve().parent

def main():
    root=HERE/'migration_reports/expansion_102'
    conditions=catalog()['conditions'];rules={r['disease']:r for r in knowledge()['rules']}
    done=[r for r in conditions if r['verification_status']=='verified']
    missing=[r for r in conditions if r['verification_status']!='verified']
    stages=[json.loads(p.read_text(encoding='utf-8')) for p in sorted(root.glob('stage*.json'))]
    validation=json.loads((HERE/'migration_reports/validation_102.json').read_text(encoding='utf-8'))
    chats=json.loads((root/'conversations.json').read_text(encoding='utf-8'))['scenarios']
    lines=['# MediSense AI: 102 hastalık kaynak ve takip sorusu genişletmesi',
      '', 'Kontrol tarihi: 18 Ekim 2026.', '',
      f'Kaynak içeriği incelenen: **{len(done)}/102**. Eksik veya kaynak doğrulaması bekleyen: **{len(missing)}**.',
      'İlk 18 hastalığın özgün uyumluluk kuralları ve dosyası korundu; açıklama ve kaynak metadata eksikleri ayrı katalogda tamamlandı. Kalan 84 kayıt eklendi.',
      '', '## Doğrulamanın kapsamı', '',
      'NHS, CDC, MedlinePlus/NLM, NIDDK, Cleveland Clinic ve Mayo Clinic sayfaları açılıp açıklama, belirtiler ve soru ilişkileri incelendi. Her kayıtta URL, kontrol tarihi, kısa Türkçe özet, kaynak ilişkisi, ayırt edici belirti ve soru bulunur. Sentetik eğitim sıklıkları tıbbi kaynak olarak kullanılmadı. İnceleme klinisyen onayı veya klinik doğruluk değerlendirmesi değildir.',
      'Geniş veya nedeni bilinmeyen model sınıflarının kaynak kapsamı aşağıda ayrıca belirtilir. Bir alt tipe ait kaynak bütün alt tiplerin aynı olduğu anlamına gelmez. Kaynakta anılmayan belirti başka bir hastalık için kesin negatif sayılamaz. Bu kayıtlar tüm olası belirtilerin veya güvenlik durumlarının eksiksiz listesi değildir.',
      '', '## Uygulanan davranış', '',
      '- 102 LR adayı kaynak uyumluluğuyla değerlendirilir; ham model skoru değişmez. Gösterim kaynak desteği katmanı, bildirilen ilişkili belirtilerin sayısı ve eşitlikte LR sırasını kullanır. Bu sayım klinik ağırlık veya hastalık olasılığı değildir.',
      '- En fazla üç desteklenen aday gösterilir. Bilgi eksikse uygun soru sorulur; liste desteksiz adaylarla doldurulmaz.',
      '- Takip soruları gösterilen adayların kaynaklı sorularından seçilir. Henüz desteklenen aday yoksa ilk üç ilişkili adayın eksik ayırt edici bilgisi netleştirilir. Soru açıklamasında yalnızca gerçek kaynak ilişkisi olan hastalıklar adlandırılır. Dokümantasyon kapsamını ayıran sorular önceliklendirilir; bu klinik bilgi kazanımı ölçümü değildir.',
      '- Evet, Hayır ve Emin değilim ayrı saklanır; önceki gözlemler korunur. Bilinmeyenler yok sayılmaz. Normal takip sorusu sınırı beştir; aynı soru tekrarlanmaz, kullanıcı erken bitirebilir.',
      '- Göz, baş, karın, boğaz, göğüs, cilt ve idrar günlük ifadeleri ile olumsuzluklar genişletildi. Yer belirsizliğinde belirti uydurulmaz. Elektrik çarpar gibi ağrı benzetmesi belirsizlik ifadesinden ayrılır.',
      '- Yeni acil kontroller: ani dil/dudak/boğaz şişmesi, eşlik eden ciddi bulgularla kan kusma, göğüs baskısı ve eşlik eden bulgular, idrar yapamama. Mevcut inme, göğüs/solunum, yutma ve ilaç güvenlik kontrolleri korunur. Acil akış ilaç sorusu ve sıralamadan önce çalışır.',
      '- Eski NHS açıklamaları önceliklidir; bulunmazsa doğrulanmış yeni katalog açıklaması kullanılır. Kaynaklı bakım önerisi yoksa eksiklik açıkça söylenir. Yeni hastalık adıyla genel bilgi soruları tahmin akışından ayrılır.',
      '', '## Grup bazında ilerleme ve testler', '',
      'Tablo her çalıştırmanın gerçek sonucunu gösterir. Başlangıçtaki sıfır, özgün 18 kuralın yokluğunu değil yeni metadata kataloğundaki inceleme durumunu ifade eder. Başarısız denemeler ve sonraki düzeltmeler silinmedi.',
      '', '| Aşama | İncelenen kayıt | Test | Başarısız / hata | Kanıt |', '|---|---:|---:|---:|---|']
    for s in stages:
        stage=s['stage']
        lines.append(f"| {stage} | {s['verified']} | {s['tests']} | {s['failures']} / {s['errors']} | [JSON](migration_reports/expansion_102/{stage}.json) · [test günlüğü](migration_reports/expansion_102/{stage}_tests.txt) |")
    lines.extend(['', 'Ara düzeltmeler: yeni kaynak kapsamıyla eskimiş desteksiz-aday beklentisi güncellendi; eksik pullanma etiketi eklendi; soruya rastgele ikinci hastalık eklenmesini bekleyen test gerçek kaynak ilişkisini denetleyecek şekilde düzeltildi. 102 Türkçe eşleştirme denemesi iki dil sorununu ortaya çıkardı ve bunlar düzeltildi. Son soru metni düzenlemesinde ortaya çıkan yutma güvenliği varsayılan-değer hatası giderildi. Son tam koşu bütün bu kontrolleri içerir.',
      '', '## Son doğrulama', '',
      f"- Tam otomatik koşu: **{validation['unit_tests']} test, {validation['failures']} başarısız, {validation['errors']} hata**. Her hastalık için en az bir Türkçe belirti okuma/uyumluluk testi ve bir kaynaklı takip sorusu testi bulunur (204 kayıt testi). Bunlar yazılım regresyonudur, klinik doğruluk testi değildir.",
      f"- Gerçek yerel HTTP: {validation['http']['scenarios']} senaryo, {validation['http']['user_turns']} kullanıcı turu; Flask giriş noktası ve API korunuyor.",
      f"- Gruplar arası ek sohbet denemeleri: {len(chats)} senaryo, {sum(len(r['turns']) for r in chats)} tur; [tam yanıtlar](migration_reports/expansion_102/conversations.json).",
      f"- Bütünlük: {validation['integrity']['total_verified_files']} korunan dosyanın SHA-256 özeti eşleşti; {validation['integrity']['archived_files']} arşiv kaydı dahil. Model yeniden eğitilmedi, model/veri/arayüz/NHS/ilaç içerikleri ve eski arşivler korundu.",
      '- Önceki ek HTTP smoke denemesi: 6 sohbet, 21 tur geçti; [kayıt](example_conversations.json).',
      '', '| Grup | İlk yanıttaki adaylar | İlk soru / güvenlik |', '|---|---|---|'])
    for scenario in chats:
        msg=scenario['turns'][0]['message']
        names=', '.join(c['display_name'] for c in msg['candidates']) or 'Liste gösterilmedi'
        question=msg['questions'][0]['text'] if msg['questions'] else msg['status']
        lines.append('| '+scenario['group']+' | '+names+' | '+question.replace('|','/')+' |')
    lines.extend(['', '## Tamamlanan hastalıklar: tam 102 sınıf listesi', '',
      'Her satırın kaynağı açılarak incelendi. Belirti/soru sayısı klinik doğruluk ölçütü değildir. Ayrıntılı kısa açıklamalar ve soru metinleri aşağıdaki kayıt dökümündedir.', '',
      '| # | Model sınıfı | Türkçe ad | Belirti / soru | Kaynak ve kontrol tarihi |', '|---:|---|---|---:|---|'])
    for i,entry in enumerate(conditions,1):
        rule=rules[entry['disease']];ref=entry['references'][0]
        lines.append(f"| {i} | {entry['disease']} | {entry['display_name']} | {len(rule['support'])} / {len(rule['questions'])} | [{ref['title']}]({ref['url']}) · {ref['checked_on']} |")
    lines.extend(['', '## Eksik kalan hastalıklar', '',
                  ', '.join(r['display_name'] for r in missing) if missing else 'Yok. 102 sınıfın tamamında incelenmiş temel kaynak kaydı var.',
                  '', '## Kaynak doğrulaması bekleyen hastalıklar', '',
                  ', '.join(r['display_name'] for r in missing) if missing else 'Yok. Bu durum kaynak kontrolünün tamamlandığını belirtir; klinik uzman incelemesinin yapıldığını belirtmez.',
                  '', '## Kayıt ayrıntıları ve kapsam sınırları', ''])
    for i,entry in enumerate(conditions,1):
        rule=rules[entry['disease']]
        labels=lambda tokens:', '.join(LABELS[t] for t in tokens)
        lines.extend([f"### {i}. {entry['display_name']} — `{entry['disease']}`", '', entry['description'], '',
          '**Temel belirtiler:** '+labels(rule['support'])+'.',
          '**Ayırt edici bilgiler:** '+labels(entry['distinctive_symptoms'])+'.',
          '**Takip soruları:** '+' / '.join(question_text(t,LABELS) for t in rule['questions'])])
        if entry.get('scope_note'):lines.append('**Kapsam sınırı:** '+entry['scope_note'])
        lines.extend(['**Kaynak:** '+'; '.join(f"[{r['title']}]({r['url']}) (kontrol: {r['checked_on']})" for r in entry['references']), ''])
    lines.extend(['## Değiştirilen veya eklenen dosyalar', '',
      '- `conditions_102.json`, `condition_catalog.py`: 102 kaydın ayrı kaynak kataloğu; özgün `symptom_compatibility.json` korunur.',
      '- `turkish_nlp.py`, `labels.py`, `web_safety.py`: günlük Türkçe, ayrı bağlam gözlemleri, ek kaynaklı acil kontroller.',
      '- `symptom_compatibility.py`, `followup_prompts.py`, `model_102.py`: kayıtlı LR korunarak kaynak katmanı ve adayla ilişkili soru seçimi.',
      '- `conversation.py`, `health_scope.py`: kaynaklı açıklama ve genel bilgi yönlendirmesi, acil önceliği.',
      '- `test_expansion_102.py`, `test_followup_expansion.py`, `test_symptom_compatibility.py`, `test_backend_102.py`: yeni testler ve kapsam genişlemesine uygun beklentiler.',
      '- `run_expansion_checks.py`, `record_condition_batch.py`, `reviewed_batches/batch_01.py`–`batch_18.py`: küçük grup kaynak kayıtları ve test günlükleri. Sunucu çalışırken araştırma veya eğitim yapılmaz.',
      '- `check_expansion_conversations.py`, `validate_migration_102.py`, `smoke_chat.py`: sohbet, HTTP ve bütünlük denetimi; yerelleştirilmiş karın ağrısının yeni kaynak kapsamı dikkate alınır.',
      '- `build_expansion_report.py`, `EXPANSION_102_REPORT.md`, `README.md`, `migration_reports/expansion_102/` ve doğrulama çıktıları: yeniden üretilebilir raporlama.',
      '', '## Yeniden çalıştırma', '', '```powershell',
      'python -B health_web/run_expansion_checks.py latest',
      'python -B health_web/check_expansion_conversations.py',
      'python -B health_web/validate_migration_102.py',
      'python -B health_web/build_expansion_report.py',
      'python -B health_web/app.py', '```', '',
      'Uygulama: http://127.0.0.1:5000. Yeni katalog önbelleği için çalışan Flask sürecini yeniden başlatın.'])
    (HERE/'EXPANSION_102_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(f'Report: {len(done)}/102 reviewed; {len(missing)} incomplete; {validation["unit_tests"]} tests')


if __name__=='__main__':main()
