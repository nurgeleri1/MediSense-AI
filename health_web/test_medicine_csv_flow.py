"""Regressions for the requested data/medicines.csv and brand follow-ups."""
import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
try:
    from .app import create_app, existing_assistant
    from .conversation import new_conversation, respond
    from . import medicine_catalog
except ImportError:
    from app import create_app, existing_assistant
    from conversation import new_conversation, respond
    import medicine_catalog


class CsvMedicineFlowTests(unittest.TestCase):
    def setUp(self):
        self.chat=new_conversation()
        self.engine=Mock(side_effect=AssertionError('Drug request reached disease model'))

    def send(self,text):
        return respond(self.chat,text,self.engine,existing_assistant().EMERGENCY)

    def test_uses_requested_real_csv_path(self):
        self.assertEqual(medicine_catalog.CSV_PATH,
                         Path(__file__).resolve().parent/'data'/'medicines.csv')
        self.assertEqual(len(medicine_catalog.find_brand('PAROL')),1)
        self.assertEqual(medicine_catalog.find_brand('OlmayanMarka'),[])

    def test_requested_brand_examples_are_drug_requests_and_have_csv_provenance(self):
        for text,brand in [('Parol ne işe yarar?','Parol'),
                           ("Majezik'in yan etkileri nelerdir?",'Majezik'),
                           ('Augmentin antibiyotik mi?','Augmentin'),
                           ('Arveles hakkında bilgi verir misin?','Arveles')]:
            with self.subTest(text=text):
                self.chat=new_conversation()
                answer=self.send(text)
                expected='drug_information' if brand in ('Arveles','Augmentin') else 'drug_clarification'
                self.assertEqual(answer['status'],expected)
                self.assertIn(brand,answer['text'])
                self.assertNotIn('CSV kaydı taslak',answer['text'])
                self.assertEqual(answer['csv_records'][0]['brand'],brand)
                self.assertTrue(answer['csv_records'][0]['product_verified'])
                self.assertEqual(answer['candidates'],[])
                self.assertEqual(self.chat['facts'],{})
        self.engine.assert_not_called()

    def test_brand_then_effects_keeps_unresolved_brand_without_guessing_form(self):
        self.send('Parol nedir?')
        answer=self.send('Yan etkileri nelerdir?')
        self.assertEqual(answer['status'],'drug_clarification')
        self.assertIn('Parol',answer['text'])
        self.assertIn('gücü ve formu',answer['text'])
        self.assertEqual(answer['medicines'],[])
        self.assertEqual(answer['csv_records'][0]['brand'],'Parol')
        self.engine.assert_not_called()

    def test_unverified_brand_then_effects_keeps_brand_and_missing_information(self):
        self.send('Xyzal nedir?')
        answer=self.send('Yan etkileri nelerdir?')
        self.assertEqual(answer['status'],'drug_unverified')
        self.assertIn('Xyzal',answer['text'])
        self.assertIn('doğrulanmadı',answer['text'])
        self.assertIn('side_effects',answer['csv_records'][0]['missing_fields'])
        self.assertEqual(answer['sources'],[])

    def test_new_brand_replaces_previous_brand_in_followup(self):
        self.send('Parol nedir?')
        self.send("Majezik'in yan etkileri neler?")
        answer=self.send('Etken maddesi nedir?')
        self.assertEqual(answer['csv_records'][0]['brand'],'Majezik')
        self.assertIn('Majezik',answer['text'])
        self.assertNotIn('Parol',answer['text'])

    def test_full_product_followup_has_verified_effects_and_sources(self):
        self.send('Parol nedir?')
        self.send('500 mg tablet')
        answer=self.send('Yan etkileri nelerdir?')
        self.assertEqual(answer['status'],'drug_information')
        self.assertEqual(answer['medicines'][0]['id'],'parol_7')
        self.assertIn('Parasetamol',answer['text'])
        self.assertIn('Yan etkiler:',answer['text'])
        self.assertTrue(answer['sources'])
        self.assertEqual(answer['csv_records'][0]['brand'],'Parol')

    def test_unknown_drug_and_missing_fields_do_not_invent_information(self):
        unknown=self.send('BilinmeyenXYZ ilacı nedir?')
        self.assertEqual(unknown['status'],'drug_unknown')
        self.assertIn('bilgi uydurmayacağım',unknown['text'])
        self.assertEqual(unknown['sources'],[])
        self.assertEqual(unknown['csv_records'],[])
        incomplete=dict(medicine_catalog.candidates()[0],brand_name='Eksikmarka',
                        product_variant='',active_ingredient='',usage='',side_effects='',
                        warnings='',source_url='',verified_date='',verification_status='VERIFIED')
        with patch.object(medicine_catalog,'candidates',return_value=[incomplete]):
            answer=self.send('Eksikmarka ilacı nedir?')
        self.assertEqual(answer['status'],'drug_unverified')
        self.assertIn('doğrulanmadı',answer['text'])
        self.assertIn('active_ingredient',answer['csv_records'][0]['missing_fields'])
        self.assertEqual(answer['medicines'],[])

    def test_dose_followup_and_personal_use_have_no_schedule(self):
        self.send('Parol nedir?')
        for text in ['Bu ilacı kullanmalı mıyım?','Kaç tane içmeliyim?']:
            with self.subTest(text=text):
                answer=self.send(text)
                self.assertEqual(answer['status'],'drug_personal_advice')
                self.assertIn('doktorunuza veya eczacınıza',answer['text'])
                self.assertEqual(answer['medicines'],[])
        self.engine.assert_not_called()

    def test_loader_handles_utf8_bom_and_quoted_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'medicines.csv'
            row=dict(medicine_catalog.candidates()[0],brand_name='TürkçeMarka',
                     notes='Metin, virgül ve "tırnak" içerir.\nBu yalnızca veridir.')
            with path.open('w',encoding='utf-8-sig',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(row))
                writer.writeheader()
                writer.writerow(row)
            medicine_catalog.candidates.cache_clear()
            try:
                with patch.object(medicine_catalog,'CSV_PATH',path):
                    self.assertEqual(medicine_catalog.find_brand('türkçemarka')[0],row)
            finally:
                medicine_catalog.candidates.cache_clear()

    def test_api_reports_csv_verification_without_mutating_symptoms(self):
        client=create_app(self.engine).test_client()
        token=client.get('/api/bootstrap').json['csrf_token']
        for text in ['Parol nedir?','Yan etkileri nelerdir?']:
            result=client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':token})
            self.assertEqual(result.status_code,200)
            self.assertEqual(result.json['message']['csv_records'][0]['brand'],'Parol')
            self.assertEqual(result.json['chat']['observations'],[])
        self.engine.assert_not_called()


if __name__=='__main__':unittest.main()
