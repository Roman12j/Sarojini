import { useState, type FormEvent } from 'react'
import { ArrowRight, Eye, EyeOff, ShieldCheck } from 'lucide-react'
import { Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from './AuthContext'
import { Sidebar } from '../admin/Sidebar'
import { AdminTopbar } from '../admin/AdminTopbar'

export function RequireAdmin(){
  const {user,loading}=useAuth();const location=useLocation()
  if(loading)return <div className="grid min-h-screen place-items-center text-sm text-stone-500">Preparing your workspace…</div>
  if(!user?.is_admin)return <Navigate to="/admin/login" replace state={{from:location.pathname}} />
  return <Outlet />
}
export function AdminLogin(){
  const {user,signIn,signOut}=useAuth();const navigate=useNavigate();const location=useLocation()
  const [username,setUsername]=useState('');const [password,setPassword]=useState('');const [show,setShow]=useState(false);const [error,setError]=useState('');const [busy,setBusy]=useState(false)
  if(user?.is_admin)return <Navigate to="/admin" replace />
  async function submit(event:FormEvent){event.preventDefault();setBusy(true);setError('');try{const signedIn=await signIn(username,password);if(!signedIn.is_admin){await signOut();throw new Error('This account does not have owner access.')};navigate((location.state as {from?:string}|null)?.from||'/admin',{replace:true})}catch(e){setError(e instanceof Error?e.message:'Unable to sign in.')}finally{setBusy(false)}}
  return <main className="grid min-h-screen bg-[#f7f3eb] lg:grid-cols-[1.05fr_.95fr]">
    <section className="relative hidden overflow-hidden bg-[#29241f] p-12 text-white lg:flex lg:flex-col lg:justify-between">
      <div className="absolute -right-32 top-24 h-[34rem] w-[34rem] rounded-full border border-white/10"/><div className="absolute -right-16 top-40 h-[26rem] w-[26rem] rounded-full border border-[#b89b72]/30"/>
      <div className="relative flex items-center gap-3"><div className="grid h-11 w-11 place-items-center rounded-full border border-[#b89b72] font-display text-2xl text-[#ddc49c]">S</div><div><div className="font-display text-2xl">Sarojini</div><div className="text-[10px] uppercase tracking-[.24em] text-white/45">Owner workspace</div></div></div>
      <div className="relative max-w-lg pb-12"><p className="mb-5 text-xs uppercase tracking-[.25em] text-[#c4a878]">Thoughtful style, every day</p><h1 className="font-display text-6xl leading-[.98]">A closer look at<br/><span className="italic text-[#d9c29e]">your store.</span></h1><p className="mt-6 max-w-sm text-sm leading-7 text-white/55">Products, orders and the details that bring your collection together.</p></div>
      <div className="relative flex items-center justify-between border-t border-white/10 pt-5 text-xs text-white/45"><span>Bheruji Gali · Bikaner</span><span>Secure owner access</span></div>
    </section>
    <section className="flex items-center justify-center px-5 py-12 sm:px-10">
      <form onSubmit={submit} className="w-full max-w-md">
        <div className="mb-8 lg:hidden"><div className="font-display text-3xl">Sarojini</div><p className="mt-1 text-sm text-stone-500">Owner workspace</p></div>
        <div className="mb-8"><div className="mb-5 grid h-12 w-12 place-items-center rounded-2xl bg-[#eee5d5] text-[#876840]"><ShieldCheck size={22}/></div><h2 className="font-display text-4xl text-[#2b2623]">Welcome back</h2><p className="mt-2 text-sm text-stone-500">Sign in to manage your store.</p></div>
        {error&&<div role="alert" className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}
        <label className="admin-label" htmlFor="username">Username or email</label><input id="username" autoComplete="username" className="admin-input mb-5" value={username} onChange={e=>setUsername(e.target.value)} required/>
        <label className="admin-label" htmlFor="password">Password</label><div className="relative"><input id="password" autoComplete="current-password" type={show?'text':'password'} className="admin-input pr-12" value={password} onChange={e=>setPassword(e.target.value)} required/><button type="button" aria-label={show?'Hide password':'Show password'} onClick={()=>setShow(!show)} className="absolute right-3 top-1/2 -translate-y-1/2 text-stone-400">{show?<EyeOff size={18}/>:<Eye size={18}/>}</button></div>
        <button disabled={busy} className="admin-button admin-button-gold mt-7 w-full">{busy?'Signing in…':<>Sign in securely <ArrowRight size={16}/></>}</button>
        <p className="mt-5 text-center text-xs leading-5 text-stone-400">Access is limited to accounts with the store admin role.</p>
      </form>
    </section>
  </main>
}
export function AdminFrame(){
  const {user,signOut}=useAuth();const [menuOpen,setMenuOpen]=useState(false)
  return <div className="admin-shell lg:flex">
    <Sidebar mobileOpen={menuOpen} onClose={()=>setMenuOpen(false)}/>
    <div className="min-w-0 flex-1"><AdminTopbar user={user} onMenu={()=>setMenuOpen(true)} onSignOut={signOut}/><main className="mx-auto max-w-[1440px] px-4 pb-12 pt-6 sm:px-7 lg:px-10 lg:pt-9"><Outlet/></main></div>
  </div>
}

