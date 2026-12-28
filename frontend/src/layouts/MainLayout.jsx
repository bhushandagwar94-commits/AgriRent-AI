import { Outlet } from 'react-router-dom'
import Navbar from '../components/Navbar'
import MobileBottomNav from '../components/MobileBottomNav'
import PwaStatusBar from '../components/PwaStatusBar'
import FarmerAssistantWidget from '../components/FarmerAssistantWidget'

export default function MainLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-[#F5F3E9]">
      <PwaStatusBar />
      <Navbar />
      <main className="flex-1 pb-16 md:pb-0">
        <Outlet />
      </main>
      <MobileBottomNav />
      <FarmerAssistantWidget />
    </div>
  )
}
