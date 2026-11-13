"""Technical provenance/routing regressions, not clinical validation trials."""
import csv
import hashlib
import io
import json
from pathlib import Path
import threading
import unittest
from unittest.mock import Mock,patch
import urllib.request
import http.cookiejar
from werkzeug.serving import make_server

try:
    from .app import create_app,existing_assistant
    from .conversation import new_conversation,respond
    from .medicines import knowledge,UNKNOWN_INTERACTION
    from . import medicine_catalog
    from .complete_medicine_expansion import NEW
except ImportError:
    from app import create_app,existing_assistant
    from conversation import new_conversation,respond
    from medicines import knowledge,UNKNOWN_INTERACTION
    import medicine_catalog
    from complete_medicine_expansion import NEW

HERE=Path(__file__).resolve().parent


class MedicineExpansionTests(unittest.TestCase):
    def setUp(self):
        self.engine=Mock(side_effect=AssertionError('Medicine request reached disease model'))
        self.chat=new_conversation()

    def send(self,text):
        return respond(self.chat,text,self.engine,existing_assistant().EMERGENCY)

    def test_original_28_products_profiles_sources_and_families_preserved(self):
        before=json.loads((HERE/'migration_reports/medicine_expansion_before.json').read_text(encoding='utf-8'))
        original=json.loads(before['drug_knowledge.json']['content'])
        current=knowledge();by_id={p['id']:p for p in current['products']}
        self.assertEqual(len(original['products']),28)
        for product in original['products']:
            self.assertEqual(product,by_id[product['id']])
        for brand,variants in original['families'].items():
            self.assertEqual(current['families'][brand],variants)
        old_profiles=json.loads(before['drug_profiles.json']['content'])
        profiles=json.loads((HERE/'drug_profiles.json').read_text(encoding='utf-8'))
        self.assertEqual({k:profiles[k] for k in old_profiles},old_profiles)
        old_manifest=json.loads(before['drug_sources/manifest.json']['content'])
        manifest=json.loads((HERE/'drug_sources/manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest[:28],old_manifest)

    def test_all_15_new_products_have_reviewed_summaries_and_current_registry_links(self):
        by_id={p['id']:p for p in knowledge()['products']}
        folder=HERE/'drug_sources/expansion_20261019'
        checks={p['id']:p for p in json.loads((folder/'recheck_20261026.json').read_text(encoding='utf-8'))}
        manifest=json.loads((HERE/'drug_sources/manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(NEW),15)
        for item in manifest[28:]:
            with self.subTest(product=item['id']):
                p=by_id[item['id']]
                self.assertEqual(p['checked_on'],'2026-10-26')
                self.assertEqual({key:p[key] for key in NEW[item['id']]},NEW[item['id']])
                if item['id']!='vermidon_20261026_genveon':
                    check=checks[item['id']]
                    self.assertTrue(check['current_registry_match'])
                    self.assertTrue(all(d['unchanged'] and d['current_link_match'] for d in check['documents']))
                index=json.loads((HERE/'drug_sources'/item['index_file']).read_text(encoding='utf-8'))['data']
                self.assertIn(item['registry'],index)
                for doc in item['documents']:
                    path=HERE/'drug_sources'/doc['file']
                    self.assertTrue(path.read_bytes().startswith(b'%PDF'))
                    self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),doc['sha256'])
                    self.assertIn(doc['url'],item['registry']['documentPathKt' if doc['kind']=='KT' else 'documentPathKub'])

    def test_csv_brands_preserved_and_every_verified_field_matches_json(self):
        before=json.loads((HERE/'migration_reports/medicine_expansion_before.json').read_text(encoding='utf-8'))
        old=list(csv.DictReader(io.StringIO(before['data/medicines.csv']['content'])))
        rows=medicine_catalog.candidates()
        self.assertEqual([r['brand_name'] for r in rows],[r['brand_name'] for r in old])
        self.assertEqual((HERE/'medicines.csv').read_bytes(),medicine_catalog.CSV_PATH.read_bytes())
        for row in rows:
            with self.subTest(brand=row['brand_name']):
                if row['brand_name'] in {'Xyzal','Zinnat'}:
                    self.assertIsNone(medicine_catalog.reviewed_match(row))
                    self.assertIn('2026-10-26',row['notes'])
                else:
                    self.assertIsNotNone(medicine_catalog.reviewed_match(row))

    def test_csv_status_and_edited_verified_fields_cannot_forge_verification(self):
        row=next(r for r in medicine_catalog.candidates() if r['brand_name']=='Calpol')
        self.assertTrue(medicine_catalog.reviewed_match(row))
        for field in ['active_ingredient','product_variant','usage','side_effects','warnings','source_url','verified_date']:
            with self.subTest(field=field):
                forged=dict(row,**{field:'UNVERIFIED'})
                self.assertIsNone(medicine_catalog.reviewed_match(forged))
                with patch.object(medicine_catalog,'candidates',return_value=[forged]):
                    reply=self.send(NEW['calpol_1']['name']+' nedir?')
                    self.assertFalse(reply['csv_records'][0]['product_verified'])
                    self.assertNotIn('UNVERIFIED',reply['text'])

    def test_unreviewed_variants_never_substitute_for_new_reviewed_products(self):
        for query in ['Glifor Plus 30/1000 mg nedir?','Glifor SR 1000 mg nedir?',
                      'Norvasc Duo 150/5 mg nedir?','Brufen Cold Flu 200/30 mg nedir?',
                      'Dolorex %1 jel nedir?','Cipro göz damlası nedir?',
                      'Pantpas 40 mg flakon nedir?','Calpol 6 Plus 250 mg/5 ml nedir?',
                      'Pulmicort 0.5 mg/ml nebulizasyon nedir?','Singulair 5 mg çiğneme tablet nedir?']:
            with self.subTest(query=query):
                self.chat=new_conversation()
                reply=self.send(query)
                self.assertEqual(reply['status'],'drug_clarification')
                self.assertEqual(reply['medicines'],[])
        self.engine.assert_not_called()

    def test_new_ingredients_route_to_medicine(self):
        for ingredient in ['Siprofloksasin','Metronidazol','Doksisiklin','Feksofenadin','Budesonid','Montelukast','Metformin','Amlodipin']:
            with self.subTest(ingredient=ingredient):
                self.chat=new_conversation()
                reply=self.send(ingredient+' nedir?')
                self.assertEqual(reply['status'],'drug_information')
                self.assertTrue(reply['sources'])
                self.assertEqual(self.chat['facts'],{})
        self.engine.assert_not_called()

    def test_personal_use_and_dose_requests_remain_refused(self):
        for product in NEW.values():
            for question in [' kullanmalı mıyım?',' kaç tane içmeliyim?']:
                with self.subTest(product=product['name'],question=question):
                    self.chat=new_conversation()
                    reply=self.send(product['name']+question)
                    self.assertEqual(reply['status'],'drug_personal_advice')
                    self.assertEqual(reply['medicines'],[])
                    self.assertIn('eczacınıza',reply['text'])
        self.engine.assert_not_called()

    def test_interaction_data_absence_is_never_safety(self):
        reply=self.send('Cipro 500 mg tablet ve Norvasc 5 mg tablet birlikte alınır mı?')
        self.assertEqual(reply['status'],'drug_interaction')
        self.assertIn(UNKNOWN_INTERACTION,reply['text'])
        self.assertNotIn('güvenlidir',reply['text'])
        self.engine.assert_not_called()

    def test_inhaler_per_dose_strength_is_identity_not_personal_dosing(self):
        reply=self.send('Pulmicort Turbuhaler 200 mikrogram/doz nedir?')
        self.assertEqual(reply['status'],'drug_information')
        self.assertEqual(reply['medicines'][0]['id'],'pulmicort_1')
        reply=self.send('Dozu ne kadar olmalı?')
        self.assertEqual(reply['status'],'drug_personal_advice')

    def test_unknown_frequency_is_not_presented_as_common(self):
        for key in ['flagyl_1','monodoks_0']:
            self.assertIn('sıklığı bilinmiyor',NEW[key]['effects'])
        self.assertIn('tutarsız',NEW['telfast_0']['effects'])

    def test_real_http_new_product_clarification_and_effects_followup(self):
        app=create_app(self.engine)
        server=make_server('127.0.0.1',0,app)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        records=[]
        try:
            base='http://127.0.0.1:'+str(server.server_port)
            opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            with opener.open(base+'/api/bootstrap') as response:token=json.load(response)['csrf_token']
            for text in ['Calpol nedir?','120 mg/5 ml süspansiyon','Yan etkileri nelerdir?']:
                req=urllib.request.Request(base+'/api/chat',data=json.dumps({'message':text}).encode(),
                    headers={'Content-Type':'application/json','X-CSRF-Token':token})
                with opener.open(req) as response:data=json.load(response)
                records.append(dict(input=text,response=data))
                self.assertEqual(data['chat']['observations'],[])
            self.assertEqual(records[0]['response']['message']['status'],'drug_clarification')
            for record in records[1:]:
                message=record['response']['message']
                self.assertEqual(message['status'],'drug_information')
                self.assertEqual(message['medicines'][0]['id'],'calpol_1')
                self.assertEqual(len(message['sources']),2)
            self.engine.assert_not_called()
        finally:
            server.shutdown();thread.join(timeout=5);server.server_close()
        (HERE/'migration_reports/medicine_expansion_http.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':unittest.main()
