import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Check } from 'lucide-react'
import { api, type Page } from '../services/api'
import { Empty, Feedback, Field, Heading, Input, Loading, rows } from './ui'

type Rule = { id:number; flat_fee:string; free_shipping_above:string|null; is_active:boolean; updated_at:string }

export function ShippingPage(){
  const [rules,setRules]=useState<Rule[]>([]);const [busy,setBusy]=useState(true);const [saving,setSaving]=useState(false);const [error,setError]=useState('');const [success,setSuccess]=useState('')
  const load=useCallback(()=>{setBusy(true);api.get<Rule[]|Page<Rule>>('/admin/shipping-rules/').then(v=>setRules(rows(v))).catch(e=>setError(e.message)).finally(()=>setBusy(false))},[])
  useEffect(()=>{load()},[load])
  async function save(e:FormEvent<HTMLFormElement>){e.preventDefault();setSaving(true);setError('');setSuccess('');const f=new FormData(e.currentTarget);const data={flat_fee:String(f.get('flat_fee')||'0'),free_shipping_above:String(f.get('free_shipping_above')||'')||null,is_active:true};try{if(rules[0])await api.patch(`/admin/shipping-rules/${rules[0].id}/`,data);else await api.post('/admin/shipping-rules/',data);setSuccess('Shipping rules saved.');load()}catch(x){setError(x instanceof Error?x.message:'Could not save shipping rules.')}finally{setSaving(false)}}
  const current=rules[0]
  return <><Heading eyebrow="Checkout settings" title="Shipping rules" description="Choose a flat delivery fee and the order amount that unlocks free shipping."/><Feedback error={error} success={success}/>{busy?<Loading/>:!current&&rules.length===0?<div className="admin-card mb-5"><Empty label="Set a delivery fee and optional free-shipping threshold."/></div>:null}<form onSubmit={save} className="admin-card max-w-3xl space-y-5 p-5 sm:p-7"><div className="rounded-xl bg-[#f8f3e8] p-4 text-sm leading-6 text-stone-700">Customers see the shipping fee in their checkout total. Orders at or above the threshold receive free shipping.</div><div className="grid gap-5 sm:grid-cols-2"><Field label="Flat shipping fee (₹)"><Input name="flat_fee" type="number" min="0" step="0.01" defaultValue={current?.flat_fee||'0.00'} required/></Field><Field label="Free shipping above (₹, optional)"><Input name="free_shipping_above" type="number" min="0" step="0.01" defaultValue={current?.free_shipping_above||''} placeholder="Leave blank to turn off"/></Field></div><button disabled={saving} className="admin-button admin-button-gold"><Check size={16}/>{saving?'Saving…':'Save shipping rules'}</button></form></>
}
