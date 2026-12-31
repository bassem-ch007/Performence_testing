const $ = selector => document.querySelector(selector);
const dialog = $('dialog'), panel = $('#body');
const price = n => Number(n).toFixed(3).replace('.', ',') + ' DT';
const catalog = new Map();
let customer, searchToken = 0;
const designs = {
  'Halo 01': ['#efbc9b', '<path d="M45 106V83a55 55 0 01110 0v23" fill="none" stroke="#232e32" stroke-width="16"/><rect x="35" y="87" width="34" height="60" rx="15"/><rect x="131" y="87" width="34" height="60" rx="15"/><path d="M61 98v38m78-38v38" stroke="#657275" stroke-width="6"/>'],
  'Arc Mini': ['#d4dfcc','<rect x="54" y="16" width="92" height="146" rx="46"/><path d="M100 16v66M54 82h92" stroke="#101817" stroke-width="2"/><rect x="95" y="36" width="10" height="28" rx="5" fill="#dcf592"/>'],
  'Studio 75': ['#ded9ef','<rect x="6" y="43" width="188" height="94" rx="9"/>'+Array.from({length:40},(_,i)=>'<rect x="'+(13+i%10*17.6)+'" y="'+(51+Math.floor(i/10)*20)+'" width="15" height="16" rx="3" fill="'+(i%13?'#eeeae3':'#f17648')+'"/>').join('')],
  'Pulse S': ['#e5d5bb','<rect x="47" y="13" width="106" height="154" rx="23"/><circle cx="100" cy="58" r="27" fill="#101918"/><circle cx="100" cy="122" r="33" fill="#101918"/><circle cx="100" cy="122" r="17" fill="#4f5f60"/>'],
  'Frame 27': ['#bddee1','<path d="M93 112h14v32h31v7H62v-7h31Z"/><rect x="7" y="31" width="186" height="101" rx="6"/><path fill="#a4bcf3" d="M14 38h172v86H14z"/><path fill="#294d44" d="M14 124Q90 30 186 107v17Z"/>'],
  Orbit: ['#e8c5c6','<rect x="72" width="56" height="180" rx="16"/><rect x="53" y="40" width="94" height="100" rx="26" stroke="#6a7372" stroke-width="5"/><circle cx="100" cy="90" r="32" fill="none" stroke="#dcf592" stroke-width="5"/><path d="M100 66v24l18 9" stroke="white" stroke-width="5"/>']
};
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function art(p) {
  const node = el('div', null, 'art');
  const [color, drawing] = Object.hasOwn(designs,p.name) ? designs[p.name] : ['#e6e5de','<path d="M40 60l60-30 60 30v65l-60 30-60-30Z"/>'];
  node.style.background = color;
  // Only static artwork enters the SVG. All API text uses textContent.
  node.innerHTML = '<svg aria-hidden="true" viewBox="0 0 200 180"><defs><linearGradient id="ink" x2="1" y2="1"><stop stop-color="#536262"/><stop offset="1" stop-color="#11191d"/></linearGradient></defs><g transform="rotate(-12 100 90)" fill="url(#ink)">'+drawing+'</g></svg>';
  return node;
}
async function api(path, method='GET', body) {
  const headers = {};
  if (body) headers['Content-Type']='application/json';
  if (/^(orders|carts)/.test(path)) {
    if (!customer) throw Error('Compte de démonstration absent. Lancez bash lab/run seed.');
    headers['X-User-ID']=String(customer);
  }
  const res = await fetch('/api/v1/'+path,{method,headers,body:JSON.stringify(body),cache:'no-store'});
  if (!res.ok) throw Error(path+' · HTTP '+res.status);
  const data = await res.text();
  return data ? JSON.parse(data) : null;
}
function action(button, task) {
  button.onclick = async () => {
    button.disabled=true;
    $('#error').textContent=$('#notice').textContent='';
    try { await task(); }
    catch(e) { $(dialog.open?'#error':'#notice').textContent=e.message; }
    finally { button.disabled=false; }
  };
  return button;
}
function show(...nodes) {
  panel.replaceChildren(...nodes);
  if (!dialog.open) dialog.showModal();
}
async function search() {
  const token=++searchToken, term=$('input').value.trim();
  const list=await api('products'+(term?'/search?keyword='+encodeURIComponent(term):''));
  if (token!==searchToken) return;
  const grid=$('#grid');
  grid.replaceChildren();
  if (!list.length) grid.textContent='Aucun produit trouvé.';
  for (const p of list) {
    catalog.set(p.id,p);
    const card=el('button',null,'card'), row=el('div',null,'row');
    row.append(el('h3',p.name),el('span',price(p.price)));
    card.append(art(p),el('small',p.category || 'Accessoires'),row);
    grid.append(action(card,async()=>{
      const item=await api('products/'+p.id);
      show(art(item),el('h2',item.name),el('p',item.description),el('div',price(item.price)),
        action(el('button','Ajouter au panier'),async()=>{
          await api('carts','POST',{productId:item.id,quantity:1});
          await cart();
        }));
    }));
  }
}
async function cart(open=true) {
  const items=await api('carts');
  $('#count').textContent=items.reduce((n,i)=>n+i.quantity,0);
  if (!open) return;
  show(el('h2','Mon panier'));
  if (!items.length) return panel.append(el('p','Votre panier est vide.'));
  let total=0;
  for (const i of items) {
    const p=catalog.get(i.productId) || await api('products/'+i.productId);
    total+=p.price*i.quantity;
    const row=el('div',null,'row');
    row.append(el('span',p.name+' × '+i.quantity),el('span',price(p.price*i.quantity)),
      action(el('button','Retirer'),async()=>{await api('carts/items/'+i.productId,'DELETE'); await cart();}));
    panel.append(row);
  }
  panel.append(el('h3','Total · '+price(total)),action(el('button','Confirmer la commande'),async()=>{
    const order=await api('orders','POST');
    $('#count').textContent='0';
    show(el('h2','Commande confirmée'),el('p','N° '+order.id),action(el('button','Continuer mes achats'),()=>dialog.close()));
  }));
}
$('#close').onclick=()=>dialog.close();
action($('#cart'),()=>cart());
function report(e){ $('#notice').textContent=e.message; }
$('form').onsubmit=e=>{e.preventDefault(); $('#notice').textContent=''; search().catch(report);};
$('input').onsearch=()=>{if (!$('input').value) search().catch(report);};
search().catch(report);
api('users').then(users=>{
  customer=users.find(u=>u.email==='demo@atelier.test')?.id;
  return cart(false);
}).catch(report);
