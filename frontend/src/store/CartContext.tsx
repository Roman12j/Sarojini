import { createContext,useCallback,useContext,useEffect,useState,type ReactNode } from 'react'
import { api } from '../services/api'
export type CartRow={id:number;variant_id:number;product:string;size:string;color:string;quantity:number;unit_price:string;discount_percent:number;line_total:string;stock:number;image:string|null}
type Cart={items:CartRow[];subtotal:string;cart_token?:string|null}
type CartValue={items:CartRow[];subtotal:string;count:number;refresh:()=>Promise<void>;add:(variant:number,quantity?:number)=>Promise<void>;quantity:(item:number,quantity:number)=>Promise<void>;remove:(item:number)=>Promise<void>}
const Context=createContext<CartValue|null>(null)
export function CartProvider({children}:{children:ReactNode}){const [cart,setCart]=useState<Cart>({items:[],subtotal:'0.00'})
 const refresh=useCallback(async()=>{try{const value=await api.get<Cart>('/cart');if(value.cart_token)localStorage.setItem('tc.cart',value.cart_token);setCart(value)}catch{setCart({items:[],subtotal:'0.00'})}},[])
 useEffect(()=>{void refresh()},[refresh])
 const add=useCallback(async(variant:number,quantity=1)=>{const value=await api.post<Cart>('/cart',{variant_id:variant,quantity});if(value.cart_token)localStorage.setItem('tc.cart',value.cart_token);setCart(value)},[])
 const quantity=useCallback(async(item:number,value:number)=>{setCart(await api.patch<Cart>('/cart',{item_id:item,quantity:value}))},[])
 const remove=useCallback(async(item:number)=>{setCart(await api.delete<Cart>(`/cart?item_id=${item}`))},[])
 const count=cart.items.reduce((n,row)=>n+row.quantity,0)
 return <Context.Provider value={{items:cart.items,subtotal:cart.subtotal,count,refresh,add,quantity,remove}}>{children}</Context.Provider>
}
export function useCart(){const value=useContext(Context);if(!value)throw new Error('CartProvider is missing');return value}
