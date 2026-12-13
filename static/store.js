const CART_KEY = "market_edit_cart";
let cart = JSON.parse(localStorage.getItem(CART_KEY) || "[]");
const money = n => "₦" + Number(n).toLocaleString("en-NG", {maximumFractionDigits:0});
function persist(){localStorage.setItem(CART_KEY,JSON.stringify(cart));renderCart();}
function addToCart(p){const item=cart.find(x=>x.id===p.id);if(item)item.qty++;else cart.push({...p,qty:1});persist();toggleCart(true);}
function changeQty(id,delta){const item=cart.find(x=>x.id===id);if(item)item.qty+=delta;cart=cart.filter(x=>x.qty>0);persist();}
function removeItem(id){cart=cart.filter(x=>x.id!==id);persist();}
function renderCart(){
 const count=cart.reduce((s,x)=>s+x.qty,0), total=cart.reduce((s,x)=>s+x.price*x.qty,0);
 document.getElementById("cart-count").textContent=count;document.getElementById("cart-total").textContent=money(total);
 document.getElementById("cart-items").innerHTML=cart.length?cart.map(x=>`<div class="cart-item"><div><b>${escapeHtml(x.name)}</b><small>${money(x.price)} each</small><div class="qty"><button onclick="changeQty(${x.id},-1)">−</button><span>${x.qty}</span><button onclick="changeQty(${x.id},1)">＋</button></div></div><strong>${money(x.price*x.qty)}</strong><button class="remove" onclick="removeItem(${x.id})">×</button></div>`).join(""):'<p class="cart-empty">Your bag is empty. Add something you love.</p>';
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function toggleCart(force){const panel=document.getElementById("cart-panel"),scrim=document.getElementById("scrim");const open=force===true||!panel.classList.contains("open");panel.classList.toggle("open",open);scrim.classList.toggle("show",open);}
function checkoutWhatsApp(){
 if(!cart.length){alert("Your bag is empty.");return;}
 const total=cart.reduce((s,x)=>s+x.price*x.qty,0);
 const lines=cart.map(x=>`• ${x.name} × ${x.qty} — ${money(x.price*x.qty)}`);
 const message=`Hello! I'd like to place an order:\n\n${lines.join("\n")}\n\nSubtotal: ${money(total)}\n\nPlease confirm availability and delivery details.`;
 window.open(`https://wa.me/${window.WHATSAPP_NUMBER}?text=${encodeURIComponent(message)}`,"_blank","noopener");
}
renderCart();
