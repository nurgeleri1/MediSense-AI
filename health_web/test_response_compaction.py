"""Display limits and preservation of warning text; no diagnostic expectations."""
from copy import deepcopy
import unittest

from health_web.response_presentation import advice_sections


class ResponseCompactionTests(unittest.TestCase):
    def test_care_is_unique_limited_and_original_records_unchanged(self):
        recommendations=dict(care=[{'text':f'Bakım maddesi {i}.'} for i in range(6)] +
                             [{'text':'Bakım maddesi 0.'}],avoid=[],doctor=[],warnings=[])
        original=deepcopy(recommendations)
        sections=advice_sections(recommendations)
        care=next(s for s in sections if s['title']=='Size Önerilerim')
        self.assertLessEqual(len(care['text'].splitlines()),4)
        self.assertEqual(care['text'].count('Bakım maddesi 0.'),1)
        self.assertEqual(recommendations,original)

    def test_all_distinct_doctor_conditions_and_urgent_warnings_survive(self):
        doctors=[f'Koşul {i} varsa değerlendirme alın.' for i in range(5)]
        warnings=['Ciddi belirti varsa 112’yi arayın.','Yeni kritik bulguda beklemeyin.']
        recommendations=dict(care=[],avoid=[],doctor=[{'text':t} for t in doctors],
                             warnings=[{'text':t} for t in warnings])
        sections=advice_sections(recommendations)
        doctor=next(s for s in sections if s['title']=='Ne Zaman Doktora Başvurmalısınız?')
        alarm=next(s for s in sections if s['title']=='Acil Durum Belirtileri')
        self.assertLessEqual(len(doctor['text'].splitlines()),3)
        for text in doctors:self.assertIn(text,doctor['text'])
        for text in warnings:self.assertIn(text,alarm['text'])

    def test_avoidance_and_critical_care_are_kept_despite_limit(self):
        recommendations=dict(care=[{'text':f'Bakım maddesi {i}.'} for i in range(6)]+
                             [{'text':'Kritik belirti varsa hemen yardım alın.'}],
                             avoid=[{'text':f'Kaçınılacak davranış {i}.'} for i in range(5)],
                             doctor=[],warnings=[])
        care=advice_sections(recommendations)[0]['text']
        self.assertLessEqual(len(care.splitlines()),4)
        self.assertIn('hemen yardım alın',care)
        for i in range(5):self.assertIn(f'Kaçınılacak davranış {i}.',care)


if __name__=='__main__':unittest.main()
