import { Bell, Menu, Search, LogOut, UserRound } from 'lucide-react'
import { useLocation } from 'react-router-dom'
import type { User } from '../services/api'
const labels:Record<string,string>={'/admin':'Overview','/admin/products':'Products','/admin/categories':'Categories','/admin/inventory':'Inventory & pricing','/admin/collections':'Collections','/admin/offers':'Sales & offers','/admin/orders':'Orders','/admin/customers':'Customers','/admin/banners':'Banners','/admin/store':'Store details','/admin/messages':'Messages'}
export function AdminTopbar({user,onMenu,onSignOut}:{user:User|null;onMenu:()=>void;onSignOut:()=>Promise<void>}){
  const {pathname}=useLocation();const title=labels[pathname]||'Store dashboard'
  const name=[user?.first_name,user?.last_name].filter(Boolean).join(' ')||user?.username||'Owner'
  return <header className="sticky top-0 z-30 flex h-[70px] items-center justify-between border-b border-[#eee9df] bg-[#faf9f6]/95 px-4 backdrop-blur sm:px-7 lg:px-10">
    <div className="flex items-center gap-3"><button onClick={onMenu} aria-label="Open navigation" className="grid h-10 w-10 place-items-center rounded-xl border border-[#eee9df] bg-white text-stone-600 lg:hidden"><Menu size={18}/></button><div><div className="text-[10px] font-semibold uppercase tracking-[.18em] text-[#aa9e8b]">Sarojini / <span className="text-[#806444]">{title}</span></div><div className="mt-1 hidden text-xs text-stone-400 sm:block">A little more style, a little less effort.</div></div></div>
    <div className="flex items-center gap-2 sm:gap-3"><button className="hidden h-9 w-9 place-items-center rounded-full text-stone-400 hover:bg-white sm:grid" aria-label="Search"><Search size={17}/></button><button className="relative grid h-9 w-9 place-items-center rounded-full text-stone-400 hover:bg-white" aria-label="Notifications"><Bell size={17}/><span className="absolute right-[7px] top-[6px] h-1.5 w-1.5 rounded-full bg-[#b89b72]"/></button><div className="mx-1 h-8 w-px bg-[#e9e3d9]"/><div className="hidden text-right sm:block"><div className="text-xs font-semibold text-[#3b342d]">{name}</div><div className="text-[10px] text-stone-400">Store admin</div></div><div className="grid h-9 w-9 place-items-center rounded-full bg-[#e9dfce] text-[#806444]"><UserRound size={16}/></div><button onClick={()=>void onSignOut()} title="Sign out" className="grid h-9 w-9 place-items-center rounded-full text-stone-400 transition hover:bg-red-50 hover:text-red-600"><LogOut size={16}/></button></div>
  </header>
}


