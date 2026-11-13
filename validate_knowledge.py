"""Offline structural audit; never performs clinical verification or edits inputs.

Run: python validate_knowledge.py
Only final CSV, name mapping and quality report under data/processed are written.
"""
from pathlib import Path
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data' / 'processed'
FIELDS = ['disease', 'description', 'symptoms', 'distinguishing_features',
          'emergency_warning', 'precautions', 'source_url', 'category',
          'review_status', 'data_origin']


def disease(value):
    value = ' '.join(value.split())
    if value.casefold() in ('dimorphic hemmorhoids(piles)', 'dimorphic hemorrhoids(piles)'):
        return 'Dimorphic hemorrhoids(piles)'
    return value


def key(value):
    return disease(value).casefold()


def symptom(value):
    return re.sub('_+', '_', re.sub(r'\s+', '_', value.strip().lower().replace('-', '_'))).strip('_')


def dump(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    paths = ['data/dataset.csv', 'data/processed/cleaned_dataset.csv',
             'data/cleaned_dataset.csv', 'data/symptom_Description.csv',
             'data/symptom_precaution.csv', 'data/Symptom-severity.csv',
             'data/disease_knowledge_candidates_v5.csv',
             'data/processed/disease_knowledge_merged.csv']
    tables, hashes, lines, mappings = {}, {}, [], []

    def say(title, value):
        lines.extend(['', title, json.dumps(value, ensure_ascii=False, indent=2)])

    for name in paths:
        path = ROOT / name
        if not path.is_file():
            raise FileNotFoundError(f'Eksik girdi; veri üretilmedi: {path}')
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
            if not reader.fieldnames or any(None in r or any(v is None for v in r.values()) for r in rows):
                raise ValueError(f'Bozuk CSV şeması: {name}')
        tables[name] = rows
        say(name, {'satır': len(rows), 'sütunlar': list(rows[0]) if rows else [],
                   'boş_hücreler': {c: sum(not r[c].strip() for r in rows) for c in rows[0]}})
        for index, row in enumerate(rows, 2):
            col = 'Disease' if 'Disease' in row else 'disease' if 'disease' in row else None
            if col and row[col] != disease(row[col]):
                mappings.append({'source_file': name, 'csv_line': index,
                                 'original_name': row[col], 'canonical_name': disease(row[col])})

    desc = tables[paths[3]]
    prec = tables[paths[4]]
    candidates = tables[paths[6]]
    merged = tables[paths[7]]
    problems = []

    def index_rows(rows, col, label):
        counts = Counter(key(r[col]) for r in rows)
        duplicates = {k: n for k, n in counts.items() if n > 1}
        say(label + ' normalize edilmiş tekrarlar', duplicates)
        if duplicates or '' in counts:
            problems.append(label + ': boş veya tekrarlı hastalık adı')
        return {key(r[col]): r for r in rows}

    di = index_rows(desc, 'Disease', 'Açıklamalar')
    pi = index_rows(prec, 'Disease', 'Önlemler')
    ni = index_rows(candidates, 'disease', 'Yeni 39')
    mi = index_rows(merged, 'disease', 'Birleşik')
    if set(di) & set(ni):
        problems.append('Eski ve yeni hastalık listeleri çakışıyor')
    expected = []
    for row in desc:
        p = pi.get(key(row['Disease']), {})
        expected.append(dict(zip(FIELDS, [disease(row['Disease']), row['Description'].strip(),
            '', '', '', ' | '.join(p.get(f'Precaution_{i}', '').strip() for i in range(1, 5)
                                  if p.get(f'Precaution_{i}', '').strip()),
            '', '', 'legacy_unverified', 'legacy_41'])))
    for row in candidates:
        item = {c: row.get(c, '').strip() for c in FIELDS}
        item.update(disease=disease(row['disease']), data_origin='candidate_39')
        expected.append(item)
    differences = []
    for row in expected:
        actual = mi.get(key(row['disease']))
        if actual is None:
            differences.append({'disease': row['disease'], 'missing': True})
        else:
            for field in FIELDS:
                a = disease(actual[field]) if field == 'disease' else actual[field].strip()
                if a != row[field]:
                    differences.append({'disease': row['disease'], 'field': field,
                                        'source_expected': row[field], 'merged_actual': a})
    extra = sorted(set(mi) - (set(di) | set(ni)))
    say('Kaynaklardan yeniden kurulan kayıtlarla birleşik dosyanın alan bazında farkları', differences)
    say('Birleşik dosyada fazladan hastalıklar', extra)
    say('Eski açıklama / önlem ad eşleşmesi', {'eksik_önlem': sorted(set(di)-set(pi)),
                                              'fazla_önlem': sorted(set(pi)-set(di))})
    if differences or extra or set(di) != set(pi):
        problems.append('Kaynak/birleşik alan veya kayıt uyuşmazlığı')
    if (len(di), len(ni), len(mi), len(expected)) != (41, 39, 80, 80):
        problems.append('41 + 39 = 80 koşulu sağlanmıyor')

    training_maps, variants = {}, defaultdict(set)
    for name in paths[:3]:
        signatures, per_disease, ordered = defaultdict(set), defaultdict(set), Counter()
        missing_labels, empty_symptoms, repeated_cells = [], [], []
        for number, row in enumerate(tables[name], 2):
            values = [v for c, v in row.items() if c.startswith('Symptom_') and v.strip()]
            normalized = [symptom(v) for v in values]
            sig = tuple(sorted(set(normalized)))
            dk = key(row['Disease'])
            if not dk:
                missing_labels.append(number)
            if not sig:
                empty_symptoms.append(number)
            if len(normalized) != len(sig):
                repeated_cells.append(number)
            signatures[sig].add(dk)
            per_disease[dk].add(sig)
            ordered[(dk, tuple(symptom(row[c]) for c in row if c.startswith('Symptom_')))] += 1
            for raw in values:
                variants[symptom(raw)].add(raw)
        conflicts = [{'symptoms': s, 'diseases': sorted(ds)} for s, ds in signatures.items() if len(ds) > 1]
        training_maps[name] = per_disease
        say(name + ' eğitim kalite kontrolü', {
            'hastalık_sayısı': len(per_disease), 'benzersiz_belirti': len(set().union(*map(set, signatures))),
            'aynı_sıralı_satır_tekrarı': sum(n-1 for n in ordered.values()),
            'hastalık_ve_sırasız_belirti_kümesi_tekrarı': len(tables[name])-sum(map(len, per_disease.values())),
            'farklı_hastalıklarda_aynı_belirti_kümeleri': conflicts,
            'boş_etiket_satırları': missing_labels, 'belirtisiz_satırlar': empty_symptoms,
            'satır_içi_tekrarlı_belirtiler': repeated_cells,
            'bilgi_tabanında_eksik': sorted(set(per_disease)-set(di)),
            'eğitimde_olmayan_eski_hastalık': sorted(set(di)-set(per_disease))})
    base = training_maps[paths[0]]
    for name in paths[1:3]:
        other = training_maps[name]
        say(name + ' ham eğitimle hastalık/belirti kümesi farkı', {
            d: {'eksik_kümeler': sorted(base.get(d, set())-other.get(d, set())),
                'fazla_kümeler': sorted(other.get(d, set())-base.get(d, set()))}
            for d in sorted(set(base)|set(other)) if base.get(d) != other.get(d)})
    vocab = set().union(*(set(s) for sigs in base.values() for s in sigs))
    weights = defaultdict(list)
    for row in tables[paths[5]]:
        weights[symptom(row['Symptom'])].append(row['weight'])
        variants[symptom(row['Symptom'])].add(row['Symptom'])
    say('Belirti biçim varyantları (yalnız boşluk/tire/alt çizgi normalizasyonu)',
        {s: sorted(v) for s, v in sorted(variants.items()) if len(v)>1 or next(iter(v)) != s})
    say('Şiddet dosyası eşleşmesi', {'ağırlığı_olmayan_eğitim_belirtileri': sorted(vocab-set(weights)),
        'eğitimde_olmayan_ağırlıklar': sorted(set(weights)-vocab),
        'tekrarlı_ağırlıklar': {s: v for s, v in weights.items() if len(v)>1},
        'sayısal_olmayan_ağırlıklar': {s: v for s,v in weights.items() if any(not x.isdigit() for x in v)}})
    new_vocab = {symptom(s) for r in candidates for s in r['symptoms'].split('|') if s.strip()}
    say('Yeni bilgi tabanı belirtilerinin model sözlüğüyle eşleşmesi', {
        'ortak': sorted(new_vocab & vocab), 'modelin_tanımadığı': sorted(new_vocab-vocab)})
    all_vocab = vocab | new_vocab | set(weights)
    say('Yakın yazımlı belirti adayları (otomatik düzeltilmedi; eşanlamlılık kanıtı değildir)',
        [(a,b) for a in sorted(all_vocab) for b in sorted(all_vocab) if a<b
         and SequenceMatcher(None,a,b).ratio() >= .84])
    say('Anlamsal inceleme gerektiren sözlük örnekleri (otomatik birleştirilmedi)',
        ['fever / high_fever', 'shortness_of_breath / breathlessness',
         'blurred_vision / blurred_and_distorted_vision', 'pallor / pale_skin',
         'loss_of_smell / reduced_smell', 'muscle_ache / muscle_pain'])
    say('Eski 41 hastalığın eğitim belirtileri (yalnız eğitim kaynağı; klinik doğrulama değildir)',
        {d: sorted(set().union(*map(set, sigs))) for d,sigs in sorted(base.items())})
    say('Hastalık adı eşleştirmeleri', mappings)
    say('Boş alanlar: hastalık bazında tam liste', {
        field: [r['disease'] for r in expected if not r[field]] for field in FIELDS})
    say('Kaynak URL biçimi (erişilebilirlik / içerik doğrulanmadı)', {
        'boş': [r['disease'] for r in expected if not r['source_url']],
        'bozuk_biçim': [r['disease'] for r in expected if r['source_url'] and
                        (urlparse(r['source_url']).scheme not in ('http','https') or not urlparse(r['source_url']).netloc)]})
    say('İnceleme durumları', dict(Counter(r['review_status'] for r in expected)))
    say('Model dosyası envanteri', [str(p.relative_to(ROOT)) for p in ROOT.rglob('*')
        if p.is_file() and p.suffix.lower() in ('.pkl', '.joblib', '.onnx', '.pt', '.h5')])
    summary = ['VERİ BİRLEŞTİRME VE KALİTE RAPORU',
        f'Eski: {len(di)}; yeni: {len(ni)}; birleşik: {len(mi)}; kaynak alan farkı: {len(differences)}.',
        'Final kaynaklardan yeniden kurulur; yalnız ad ve dış boşluklar standartlaştırılır.',
        'Klinik bilgi, URL veya eksik belirti eklenmez. Orijinal dosyalar değiştirilmez.',
        'İsim anahtarı: boşlukları teke indir + casefold + açık hemoroid yazım eşleştirmesi.',
        'Belirti normalizasyonu yalnız karşılaştırmada uygulanır; eğitim CSV’lerine yazılmaz.',
        'Her tablo için boş hücre sayıları, kayıt farkları ve tam hastalık listeleri aşağıdadır.']
    lines[:0] = summary
    lines.extend(['', 'YORUM VE SINIRLAR',
        'Bu çalışma çevrimdışı yapısal tutarlılık kontrolüdür; tıbbi doğrulama yapılmadı.',
        'source_checked_needs_clinical_review kaynak dosyanın iddiasıdır; bu denetimin onayı değildir.',
        'Açıklama ve belirtilerin doğru satıra taşındığı alan bazında karşılaştırıldı. Klinik doğruluk bundan çıkarılamaz.',
        'Eski 41 kaydın symptoms alanı boş korundu. Eğitim belirtileri bilgi tabanına aktarılmadı.',
        'Boş Symptom_N hücreleri değişken uzunluklu belirti listelerinin sonundaki dolgu olabilir; eksik klinik bilgi diye doldurulmadı.',
        'Panic attack / Panic disorder ilişkili kavramlardır; otomatik eşanlamlı sayılıp silinmedi. Hastalık, semptom ve sendrom türlerinin ontoloji incelemesi gerekir.',
        'Legacy önlemler klinik inceleme gerektirir; örneğin Drug Reaction: stop taking drug ve Heart attack: take asprin kayıtları otomatik onaylanmadı veya değiştirilmedi.',
        'merge_knowledge.py gerçekte data/processed altında; ROOT=parent nedeniyle data/processed/data arar. Çalıştırılmadı/değiştirilmedi.',
        'prepare_data.py ad normalizasyonu yalnız boşlukları düzenler; hemoroid yazım farkını çözmez. Eğitim kodları değiştirilmedi.',
        'model_train.py ve model_test.py data/cleaned_dataset.csv kullanır; processed sürümü doğrudan kullanılmaz.',
        f'Mevcut eğitim girdisi {len(training_maps[paths[2]])} hastalık sınıfı içerir; 39 yeni hastalık eğitim sınıfı değildir.',
        'Eğitilmiş model dosyası/çalışan servis bu kontrolle doğrulanmadı; 41 sınıf eğitim kapsamıdır, ölçülmüş tanı başarısı değildir.',
        'Web öncesi: klinik uzman incelemesi, kaynak/içerik ve acil uyarı kontrolü, belirti sözlüğü eşleştirmelerinin onayı, eğitim yolu seçimi ve bağımsız model değerlendirmesi gerekir.',
        'Bilgi tabanının 80 kaydı modelin 80 hastalık tahmin edebildiği anlamına gelmez.',
        'Model desteği olmayan kayıtlar arayüzde bilgilendirme olarak ayrılmalı; review_status klinik onay gibi sunulmamalı.'])
    say('Kritik yapısal hatalar', problems)
    say('Girdi SHA-256 (orijinallerin korunması)', hashes)
    for name, digest in hashes.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise RuntimeError('Denetim sırasında girdi değişti: '+name)
    OUT.mkdir(parents=True, exist_ok=True)
    if not problems:
        dump(OUT/'disease_knowledge_final.csv', expected, FIELDS)
    else:
        lines.append('Kritik hata nedeniyle final CSV üretilmedi; varsa önceki final geçerli sayılmamalı.')
    dump(OUT/'disease_name_mapping.csv', mappings,
         ['source_file','csv_line','original_name','canonical_name'])
    (OUT/'final_quality_report.txt').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(json.dumps({'legacy': len(di), 'candidate': len(ni), 'merged': len(mi),
                      'field_differences': len(differences), 'critical_errors': problems,
                      'final_written': not problems}, ensure_ascii=False))
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
