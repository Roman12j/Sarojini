import { NavLink } from 'react-router-dom'
import { X, LayoutDashboard, Package, Layers3, Tags , ShoppingBag, Users, Megaphone, Store, MessageSquareText, Boxes, Sparkles, Truck } from 'lucide-react'
const nav=[
  {label:'Overview',to:'/admin',icon:LayoutDashboard,end:true},
  {label:'Products',to:'/admin/products',icon:Package},
  {label:'Categories',to:'/admin/categories',icon:Tags},
  {label:'Inventory & pricing',to:'/admin/inventory',icon:Boxes},
  {label:'Collections',to:'/admin/collections',icon:Layers3},
  {label:'Sales & offers',to:'/admin/offers',icon:Tags},
  {label:'Orders',to:'/admin/orders',icon:ShoppingBag},
  {label:'Customers',to:'/admin/customers',icon:Users},
  {label:'Banners',to:'/admin/banners',icon:Megaphone},
  {label:'Store details',to:'/admin/store',icon:Store},
  {label:'Shipping rules',to:'/admin/shipping',icon:Truck},
  {label:'Messages',to:'/admin/messages',icon:MessageSquareText},
]
export function Sidebar({mobileOpen,onClose}:{mobileOpen:boolean;onClose:()=>void}){
  return <>
    {mobileOpen&&<button aria-label="Close navigation" className="fixed inset-0 z-40 bg-black/45 lg:hidden" onClick={onClose}/>}
    <aside className={`fixed inset-y-0 left-0 z-50 flex w-[260px] flex-col bg-[#29241f] px-4 pb-5 pt-6 text-white transition-transform lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 ${mobileOpen?'translate-x-0':'-translate-x-full'}`}>
      <div className="mb-9 flex items-center justify-between px-2"><div className="flex items-center gap-3"><div className="grid h-10 w-10 place-items-center rounded-full border border-[#b89b72] font-display text-2xl text-[#ddc49c]">S</div><div><div className="font-display text-xl leading-5">Sarojini</div><div className="mt-1 text-[9px] uppercase tracking-[.22em] text-white/40">Store dashboard</div></div></div><button className="text-white/55 lg:hidden" onClick={onClose} aria-label="Close menu"><X size={20}/></button></div>
      <div className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[.18em] text-white/35">Manage store</div>
      <nav className="flex-1 space-y-1 overflow-y-auto">{nav.map(item=><NavLink key={item.to} to={item.to} end={item.end} onClick={onClose} className={({isActive})=>`sidebar-link ${isActive?'active':''}`}><item.icon size={17} strokeWidth={1.8}/><span>{item.label}</span>{item.label==='Orders'&&<span className="ml-auto rounded-full bg-white/10 px-2 py-0.5 text-[10px]">View</span>}</NavLink>)}</nav>
      <div className="mt-5 rounded-xl border border-white/10 bg-white/[.04] p-3"><div className="flex items-center gap-2 text-xs font-medium text-[#dfc69e]"><Sparkles size={14}/> Your shop, at a glance</div><p className="mt-2 text-[11px] leading-5 text-white/45">Keep your products and announcements up to date from one place.</p></div>
      <div className="mt-4 border-t border-white/10 pt-4 text-center text-[10px] text-white/35">Sarojini · Bikaner</div>
    </aside>
  </>
}


