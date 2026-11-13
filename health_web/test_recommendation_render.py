"""DOM construction regression with Node; not a browser visual/layout test."""
from pathlib import Path
import shutil
import subprocess
import unittest


class RecommendationRenderTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'),'Node unavailable for DOM construction test')
    def test_advice_sections_are_separate_and_not_duplicated(self):
        script=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
function element(tag){return {tag,children:[],className:'',textContent:'',append(...items){this.children.push(...items)},setAttribute(){},addEventListener(){}}}
const nodes={};
const document={createElement:element,querySelector:q=>nodes[q]||(nodes[q]=element('div')),querySelectorAll:()=>[],addEventListener(){}};
const context=vm.createContext({document,fetch:()=>new Promise(()=>{}),console});
vm.runInContext(fs.readFileSync('static/app.js','utf8'),context);
const block='Size Onerilerim\nOnly once';
context.sample={role:'assistant',text:'Candidates\n\n'+block+'\n\nQuestion?',status:'possible_conditions',
  recommendations:{},sections:[{title:'Advice',text:'Only once',block}],
  questions:[{text:'Question?',reason:'Separate source explanation'}],sources:[{title:'Source one',url:'https://www.nhs.uk/one',checked_on:'2026-10-19'},
  {title:'Duplicate',url:'https://www.nhs.uk/one/#care',checked_on:'2026-10-19'},
  {title:'Source two',url:'https://www.nhs.uk/two',checked_on:'2026-10-19'}]};
vm.runInContext('renderMessage(sample)',context);
const body=nodes['#messages'].children[0].children.find(n=>n.className==='message-body');
const text=body.children.find(n=>n.className==='message-text').textContent;
assert(!text.includes('Only once'));assert(!text.includes('Question?'));
const cards=body.children.filter(n=>n.className==='candidate recommendation');
assert.strictEqual(cards.length,1);assert.strictEqual(cards[0].children[1].textContent,'Only once');
const sources=body.children.find(n=>n.className.includes('source-links'));
const list=sources.children.find(n=>n.tag==='ol');
assert.strictEqual(list.children.length,2);
assert(list.children.every(n=>n.tag==='li'&&n.children[0].tag==='a'));
assert.strictEqual(list.children[0].children[0].textContent,'Source one');
assert(body.children.some(n=>n.className==='followup-question'));
assert(body.children.some(n=>n.tag==='details'&&n.children[1].textContent==='Separate source explanation'));
context.sample={role:'assistant',status:'emergency',text:'112',recommendations:{},sections:[],sources:[],questions:[]};
vm.runInContext('renderMessage(sample)',context);
const emergency=nodes['#messages'].children[1].children.find(n=>n.className==='message-body');
assert(!emergency.children.some(n=>n.className==='candidate recommendation'));
assert(emergency.children.some(n=>n.className==='emergency-call'&&n.href==='tel:112'));
context.sample={role:'assistant',status:'possible_conditions',text:'Question?',questions:[{text:'Question?',reason:'   '}],sources:[]};
vm.runInContext('renderMessage(sample)',context);
const emptyReason=nodes['#messages'].children[2].children.find(n=>n.className==='message-body');
assert(!emptyReason.children.some(n=>n.tag==='details'));
console.log('PASS advice DOM, separate sources and emergency call');
'''
        result=subprocess.run([shutil.which('node'),'-e',script],cwd=Path(__file__).resolve().parent,
                              capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=='__main__':unittest.main()
