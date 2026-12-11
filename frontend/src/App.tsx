import { BrowserRouter,Navigate,Route,Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import { AdminFrame,AdminLogin,RequireAdmin } from './auth/AdminAuth'
import { DashboardPage } from './admin/DashboardPage'
import { ProductsPage } from './admin/ProductsPage'
import { CategoriesPage } from './admin/CategoriesPage'
import { InventoryPage } from './admin/InventoryPage'
import { CollectionsPage } from './admin/CollectionsPage'
import { OffersPage } from './admin/OffersPage'
import { OrdersPage,CustomersPage } from './admin/OrdersCustomersPages'
import { BannersPage,MessagesPage,StoreSettingsPage } from './admin/StorePages'
import { ShippingPage } from './admin/ShippingPage'
import { CartProvider } from './store/CartContext'
import { PublicLayout } from './store/PublicLayout'
import { HomePage } from './store/HomePage'
import { ShopPage } from './store/ShopPage'
import { ProductPage } from './store/ProductPage'
import { CartPage } from './store/CartPage'
import { CheckoutPage } from './store/CheckoutPage'
import { OrderPage } from './store/OrderPage'
import { AboutPage,ContactPage,PrivacyPage,ReturnPolicyPage } from './store/StaticPages'
import { AccountPage } from './store/AccountPage'
import { CustomerLoginPage,PasswordResetPage,RegisterPage } from './store/AuthPages'

export default function App(){return <AuthProvider><CartProvider><BrowserRouter><Routes>
 <Route path="/admin/login" element={<AdminLogin/>}/>
 <Route element={<RequireAdmin/>}><Route path="/admin" element={<AdminFrame/>}><Route index element={<DashboardPage/>}/><Route path="products" element={<ProductsPage/>}/><Route path="categories" element={<CategoriesPage/>}/><Route path="inventory" element={<InventoryPage/>}/><Route path="collections" element={<CollectionsPage/>}/><Route path="offers" element={<OffersPage/>}/><Route path="orders" element={<OrdersPage/>}/><Route path="customers" element={<CustomersPage/>}/><Route path="banners" element={<BannersPage/>}/><Route path="store" element={<StoreSettingsPage/>}/><Route path="shipping" element={<ShippingPage/>}/><Route path="messages" element={<MessagesPage/>}/></Route></Route>
 <Route path="/" element={<PublicLayout/>}><Route index element={<HomePage/>}/><Route path="shop" element={<ShopPage/>}/><Route path="product/:slug" element={<ProductPage/>}/><Route path="cart" element={<CartPage/>}/><Route path="checkout" element={<CheckoutPage/>}/><Route path="order/:id" element={<OrderPage/>}/><Route path="account" element={<AccountPage/>}/><Route path="account/login" element={<CustomerLoginPage/>}/><Route path="account/register" element={<RegisterPage/>}/><Route path="password-reset" element={<PasswordResetPage/>}/><Route path="about" element={<AboutPage/>}/><Route path="contact" element={<ContactPage/>}/><Route path="returns" element={<ReturnPolicyPage/>}/><Route path="privacy" element={<PrivacyPage/>}/></Route>
 <Route path="*" element={<Navigate to="/" replace/>}/>
</Routes></BrowserRouter></CartProvider></AuthProvider>}

