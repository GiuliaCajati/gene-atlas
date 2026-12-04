(() => {
'use strict';
const record=JSON.parse(document.getElementById('atlas-data').textContent);
const byId=id=>document.getElementById(id);
const tissues=record.bodyMap.tissues;
function link(label,url){const a=document.createElement('a');a.textContent=label;a.href=url;a.target='_blank';a.rel='noopener';return a;}
const picker=byId('organ-select');
const organNodes=[...document.querySelectorAll('.map-svg [data-tissue]')];
picker.replaceChildren();
for(const tissue of tissues){const opt=document.createElement('option');opt.value=tissue.key;opt.textContent=tissue.label;picker.append(opt);}
function selectTissue(key){
 const tissue=tissues.find(t=>t.key===key);if(!tissue)return;
 picker.value=key;
 for(const node of organNodes){
   const active=node.dataset.tissue===key;node.dataset.active=String(active);
   if(node.getAttribute('role')==='button')node.setAttribute('aria-pressed',String(active));
 }
 const isNerve=tissue.key==='vagus';
 const hasReading=tissue.value!=null;
 byId('rna-value').textContent=hasReading ? (isNerve ? Number(tissue.value.toPrecision(4)).toString() : tissue.value.toFixed(1)) : 'No data';
 byId('rna-unit').textContent=hasReading ? tissue.unit : '';
 byId('rna-unit').title=isNerve ? 'Transcripts per million' : 'Normalized transcripts per million';
 byId('rna-site').textContent=(isNerve ? 'Median GAD1 RNA' : 'GAD1 RNA')+' · '+tissue.sample;
 byId('rna-method-note').textContent=isNerve ? tissue.methodNote : 'nTPM means normalized transcripts per million. A higher number means GAD1 accounted for a larger share of an organ’s measured RNA.';
 byId('rna-copy').textContent=tissue.plain;
 byId('g6-from-gene').href='#tissue/'+tissue.key;
 const refs=[link(isNerve ? 'Vagus nerve data ↗' : 'Human Protein Atlas ↗',tissue.url)];
 if(tissue.extraSource)refs.push(link(tissue.extraSource.name+' ↗',tissue.extraSource.url));
 byId('rna-source').replaceChildren(...refs);
}
for(const node of organNodes){
 const tissue=tissues.find(t=>t.key===node.dataset.tissue);if(!tissue)continue;
 node.addEventListener('click',()=>selectTissue(tissue.key));
 node.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();selectTissue(tissue.key);}});
}
picker.addEventListener('change',()=>selectTissue(picker.value));selectTissue('brain');
for(const key of ['ncbi','biochemistry','hearing','inhibition','rnaMethod','cervicalVagus','study2015','brainAtlas','clingen','caseSeries','dbsnp','frequencyClinVar','regulationStudy','sampleAreas']){const src=record.sources[key];if(src)byId('refs').append(link(src.name,src.url));}
byId('export').addEventListener('click',()=>{
 const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));
 const a=document.createElement('a');a.href=url;a.download='GAD1-atlas-record.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
})();
