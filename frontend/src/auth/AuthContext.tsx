import { createContext,useContext,useEffect,useState,type ReactNode } from 'react'
import { api,authTokens,type User } from '../services/api'
type AuthValue={user:User|null;loading:boolean;signIn:(username:string,password:string)=>Promise<User>;signUp:(data:{username:string;email:string;password:string;first_name:string;last_name:string;phone:string})=>Promise<User>;signOut:()=>Promise<void>}
const Context=createContext<AuthValue|null>(null)
export function AuthProvider({children}:{children:ReactNode}){const [user,setUser]=useState<User|null>(null);const [loading,setLoading]=useState(true)
 useEffect(()=>{let active=true;if(!authTokens.access()){setLoading(false);return}api.get<User>('/auth/profile').then(v=>{if(active)setUser(v)}).catch(()=>authTokens.clear()).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[])
 async function signIn(username:string,password:string){const result=await api.login(username,password);authTokens.save(result.access,result.refresh);try{const profile=await api.get<User>('/auth/profile');setUser(profile);return profile}catch(e){authTokens.clear();throw e}}
 async function signUp(data:{username:string;email:string;password:string;first_name:string;last_name:string;phone:string}){const result=await api.post<{user:User;access:string;refresh:string}>('/auth/register',data);authTokens.save(result.access,result.refresh);setUser(result.user);return result.user}
 async function signOut(){try{const refresh=authTokens.refresh();if(refresh)await api.post('/auth/logout',{refresh})}catch{}finally{authTokens.clear();setUser(null)}}
 return <Context.Provider value={{user,loading,signIn,signUp,signOut}}>{children}</Context.Provider>}
export function useAuth(){const value=useContext(Context);if(!value)throw new Error('AuthProvider is missing');return value}
