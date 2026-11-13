"""UI rendering policy without changing backend recommendation/source records."""
from copy import deepcopy
from pathlib import Path
import shutil
import subprocess
import unittest
from health_web.response_presentation import advice_policy
from health_web.conversation import new_conversation,respond
from health_web.model_102 import suggest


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


if __name__=='__main__':unittest.main()
