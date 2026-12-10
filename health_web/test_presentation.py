"""Merged test module (no test removed or changed).

- test_question_counter.py: Question identity and remote-rival selection regressions.
- test_response_compaction.py: Display limits and preservation of warning text; no diagnostic expectations.
- test_advice_visibility.py: UI rendering policy without changing backend recommendation/source records.
- test_compact_followups.py: Presentation regressions; source inclusion is not diagnostic confidence.
"""
from copy import deepcopy
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch
from health_web.conversation import new_conversation, respond
from health_web.mapping_102 import CLARIFICATIONS
from health_web.model_102 import suggest
from health_web.response_presentation import useful_questions
from health_web.response_presentation import advice_sections
from health_web.response_presentation import advice_policy
try:
    from .app import create_app
    from .response_presentation import supported_leader
except ImportError:
    from app import create_app
    from response_presentation import supported_leader


# ----- test_question_counter.py -----

class QuestionCounterTests(unittest.TestCase):
    def test_repeated_location_prompt_keeps_counter_and_question(self):
        chat = new_conversation()
        chat['facts'] = {'abdominal_pain': 'var'}
        chat['followup_count'] = 1
        question = dict(id=None, text=CLARIFICATIONS['abdominal_pain'],
                        context_key='abdominal_pain_location')
        chat['messages'].append(dict(role='assistant', questions=[question]))
        raw = dict(status='possible_conditions', candidates=[], questions=[])
        with patch('health_web.conversation.useful_questions', return_value=[
                dict(symptom='lower_abdominal_pain', text='Alt karın ağrısı var mı?')]):
            for _ in range(2):
                message = respond(chat, 'Karnım ağrıyor', lambda *a, **k: raw)
                self.assertEqual(message['questions'], [question])
                self.assertEqual(chat['followup_count'], 1)

    def test_pending_symptom_cannot_be_replaced_by_mapping_question(self):
        chat = new_conversation()
        chat['facts'] = {'sore_throat': 'var'}
        chat['pending'] = 'cough'
        chat['asked'] = ['cough']
        chat['followup_count'] = 1
        question = dict(id='cough', text='Öksürüyor musunuz?')
        chat['messages'].append(dict(role='assistant', questions=[question]))
        raw = dict(status='possible_conditions', candidates=[], questions=[],
                   mapping_clarifications=[CLARIFICATIONS['runny_nose']])
        with patch('health_web.conversation.useful_questions', return_value=[
                dict(symptom='cough', text=question['text'])]):
            message = respond(chat, 'Boğazım ağrıyor', lambda *a, **k: raw)
        self.assertEqual(message['questions'], [question])
        self.assertEqual(chat['followup_count'], 1)
        self.assertEqual(chat['pending'], 'cough')

    def test_gi_remote_questions_do_not_expand_explained_shortlist(self):
        positive = ['abdominal_pain', 'diarrhoea', 'nausea', 'vomiting']
        self.assertEqual(useful_questions(suggest(positive), positive, [], []), [])
        respiratory = ['sore_throat', 'nausea', 'cough', 'blocked_nose']
        self.assertIn('regurgitation', [q['symptom'] for q in useful_questions(
            suggest(respiratory), respiratory, [], [])])


# ----- test_response_compaction.py -----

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
        # 2026-12-09 (user decision): one bullet per recommendation, never merged into three lines.
        self.assertEqual(len(doctor['text'].splitlines()),5)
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


# ----- test_advice_visibility.py -----

class AdviceVisibilityTests(unittest.TestCase):
    def test_interim_keeps_backend_records_but_defers_routine_advice(self):
        chat=new_conversation()
        message=respond(chat,'Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.',suggest)
        self.assertTrue(message['recommendations']['care'])
        self.assertTrue(message['sources'])
        self.assertNotIn('Size Önerilerim',message['presentation']['visible_advice_sections'])
        final=respond(chat,'bitir',suggest)
        self.assertTrue(final['assessment_complete'])
        self.assertTrue(final['sections'])
        self.assertTrue(final['sources'])

    def test_new_important_advice_and_emergency_content_are_visible(self):
        message=dict(sections=[dict(title='Size Önerilerim',text='Araç kullanmayın.'),
                              dict(title='Ne Zaman Doktora Başvurmalısınız?',text='Yeni koşulda doktora başvurun.')],
                     recommendations=dict(doctor=[dict(id='new',text='Yeni koşulda doktora başvurun.')]))
        original=deepcopy(message['recommendations'])
        advice_policy(message,dict(doctor=[]))
        self.assertIn('Size Önerilerim',message['presentation']['visible_advice_sections'])
        self.assertIn('Ne Zaman Doktora Başvurmalısınız?',message['presentation']['visible_advice_sections'])
        self.assertEqual(message['recommendations'],original)

    @unittest.skipUnless(shutil.which('node'),'Node unavailable for rendering test')
    def test_real_render_function_hides_sources_defers_advice_and_keeps_112(self):
        script=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
function element(tag){return {tag,children:[],className:'',textContent:'',append(...items){this.children.push(...items)},setAttribute(){},addEventListener(){}}}
const nodes={};
const document={createElement:element,createElementNS:(_,tag)=>element(tag),querySelector:q=>nodes[q]||(nodes[q]=element('div'))};
const context=vm.createContext({document,console});
const code=fs.readFileSync(process.argv[1],'utf8');
vm.runInContext(code.slice(0,code.indexOf('function updateQuestionButtons()')),context);
const section={title:'Size Önerilerim',text:'Dinlenin.',block:'Size Önerilerim\nDinlenin.'};
const message={role:'assistant',status:'possible_conditions',text:section.block,sections:[section],sources:[{title:'Backend source',url:'https://www.nhs.uk/conditions/flu/'}]};
function body(m){context.sample=m;vm.runInContext('renderMessage(sample)',context);return nodes['#messages'].children.at(-1).children.find(n=>n.className==='message-body');}
let b=body(message);
assert(!b.children.some(n=>n.className.includes('source-links')));
assert(!b.children.some(n=>n.className.includes('recommendation-')));
assert(!b.children.find(n=>n.className==='message-text').textContent.includes('Dinlenin.'));
b=body({...message,assessment_complete:true});
assert(b.children.some(n=>n.className.includes('recommendation-')));
assert.strictEqual(message.sources[0].url,'https://www.nhs.uk/conditions/flu/');
b=body({...message,status:'emergency',text:'Hemen 112’yi arayın',sections:[]});
assert(b.children.some(n=>n.className==='emergency-call'&&n.href==='tel:112'));
assert(b.children.some(n=>n.className==='message-text'&&n.textContent.includes('112')));
b=body({...message,sections:[{title:'Acil Durum Belirtileri',text:'112’yi arayın.',block:'Emergency'}]});
assert(b.children.some(n=>n.className.includes('recommendation-')));
b=body({...message,status:'emergency',sections:[{title:'Güvenlik',text:'Yanınızda biri kalsın.',block:'Safety'}]});
assert(b.children.some(n=>n.className.includes('recommendation-')));
console.log('PASS');
'''
        result=subprocess.run([shutil.which('node'),'-e',script,str(Path(__file__).parent/'static/app.js')],
                              capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)


# ----- test_compact_followups.py -----

class CompactFollowupTests(unittest.TestCase):
    def setUp(self):
        self.client=create_app().test_client();self.csrf=self.client.get('/api/bootstrap').json['csrf_token']

    def send(self,text):
        r=self.client.post('/api/chat',json={'message':text},headers={'X-CSRF-Token':self.csrf})
        self.assertEqual(r.status_code,200,r.json)
        return r.json

    def test_initial_and_five_followup_turns_keep_full_assessment_but_compact_text(self):
        response=self.send('Boğazım ağrıyor, ateşim var, kendimi çok halsiz hissediyorum.')
        self.assertEqual(len(response['message']['candidates']),3)
        self.assertIn('Olası Hastalıklar',response['message']['text'])
        for c in response['message']['candidates']:self.assertIn(c['explanation'],response['message']['text'])
        answered=[]
        for answer in ['Evet','Emin değilim','Hayır','Emin değilim','Hayır']:
            q=response['chat']['active_question']
            if q:answered.append(q)
            response=self.send(answer)
            msg=response['message'];facts={f['id']:f['value'] for f in response['chat']['observations']}
            self.assertIn(msg['presentation']['mode'],('followup','final'))
            self.assertNotIn('Olası Hastalıklar',msg['text'])
            for c in msg['candidates']:self.assertNotIn(c['explanation'],msg['text'])
            self.assertTrue(all(facts[k]=='var' for k in ('sore_throat','fever','fatigue')))
            raw=suggest([k for k,v in facts.items() if v=='var'],[k for k,v in facts.items() if v=='yok'],[k for k,v in facts.items() if v=='bilmiyorum'])
            self.assertEqual([c['disease'] for c in msg['candidates']],[c['disease'] for c in raw['candidates']])
            self.assertEqual(msg['presentation']['lead_condition'],(supported_leader(raw['candidate_audit']) or {}).get('disease'))
            self.assertNotIn('model_score',str(msg));self.assertFalse(msg['clinical_probability'])
            for question in msg['questions']:self.assertNotIn(question['id'],facts)
        self.assertEqual(len(set(answered)),len(answered))
        self.assertLessEqual(response['chat']['followup_count'],5)

    def test_equal_source_evidence_does_not_force_single_disease(self):
        self.send('Gözlerim kızarıyor ve kaşınıyor.')
        result=self.send('Evet, gözlerim sulanıyor.')['message']
        self.assertIsNone(result['presentation']['lead_condition'])
        self.assertIn('birkaç farklı durumla',result['text'])

    def test_score_gap_is_never_a_reason_to_choose_and_leader_can_change(self):
        a=dict(disease='a',compatibility='supported',matched_symptoms=['x','y'],model_score=0.99)
        b=dict(disease='b',compatibility='supported',matched_symptoms=['x','z'],model_score=0.001)
        self.assertIsNone(supported_leader([a,b]))
        a=dict(a,matched_symptoms=['x','y','z'])
        self.assertEqual(supported_leader([a,b])['disease'],'a')
        b=dict(b,matched_symptoms=['x','y','z','w'])
        self.assertEqual(supported_leader([b,a])['disease'],'b')
        self.assertIsNone(supported_leader([a,dict(b,compatibility='not_covered')]))

    def test_unchanged_advice_is_short_and_new_risk_preempts_compact_mode(self):
        self.send('Boğazım ağrıyor, ateşim var, halsizim.')
        second=self.send('Emin değilim')['message']
        self.assertTrue(second['recommendations']['care'])
        self.assertNotIn('Size Önerilerim',second['text'])
        self.assertNotIn('değişmeyen',second['text'])
        urgent=self.send('Göğsüm ağrıyor, nefesim daralıyor.')['message']
        self.assertEqual(urgent['status'],'emergency');self.assertEqual(urgent['candidates'],[])
        self.assertIn('112',urgent['text']);self.assertFalse(urgent['recommendations']['care'])


if __name__=='__main__':unittest.main()
